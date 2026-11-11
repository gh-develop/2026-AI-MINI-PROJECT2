"""로컬 프로젝트와 검사 기록을 관리하는 API."""
from __future__ import annotations

import base64
import json
import os
import secrets
import tempfile
import time
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Any, Iterator

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.agent import run_scan
from app.finding_context import attach_source_context, source_context
from app.isolated_process import OSV_IMAGE
from app.isolated_process import image_available as isolated_image_available
from app.model import OpenAIModel, configured
from app.profiling import has_project_inputs
from app.projects import DEFAULTS, ProjectStore
from app.report_documents import ReportTool, generate_report
from app.runtime import Budget, Runtime, Stop, ToolFailure
from app.safety import checked_tree, extract_zip, validate_zip
from app.scanner_assets import rule_snapshot
from app.scanners import image_available

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = {
    "owasp": ("OWASP 공개 사례 6개", "demo/inputs/owasp-java"),
    "jdbc": ("JDBC 입력 결합 예제", "demo/inputs/jdbc"),
    "jdbc-safe": ("JDBC 매개변수 바인딩 예제", "demo/inputs/jdbc-safe"),
    "log4j": ("Log4j 2.14.1 예제", "demo/inputs/sca"),
}


store_init_lock = Lock()


@lru_cache(maxsize=1)
def _project_store() -> ProjectStore:
    directory = os.environ.get("PATCHLENS_DATA_DIR") or os.environ.get("VULNGUARD_DATA_DIR") or str(ROOT / "data")
    return ProjectStore(Path(directory))


def project_store() -> ProjectStore:
    with store_init_lock:
        return _project_store()


@lru_cache(maxsize=8)
def _report_tool(store: ProjectStore) -> ReportTool:
    return ReportTool(store)


def report_tool() -> ReportTool:
    return _report_tool(project_store())


@contextmanager
def project_source(project_id: str) -> Iterator[Path]:
    store = project_store()
    project = store.project(project_id)
    if project["sample"]:
        yield (ROOT / DEFAULTS[project["sample"]]["path"]).resolve()
    else:
        with tempfile.TemporaryDirectory(prefix="patchlens-") as folder:
            source = Path(folder).resolve()
            extract_zip(store.source(project_id), source)
            yield source


class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample: str | None = None
    project_id: str | None = None
    zip_base64: str | None = Field(default=None, max_length=12 * 1024 * 1024)
    private_source: bool = True
    external_llm_consent: bool = False
    max_steps: int = Field(default=32, ge=1, le=64)
    max_llm_calls: int = Field(default=6, ge=0, le=8)
    max_tokens: int = Field(default=30000, ge=0, le=50000)
    max_seconds: float = Field(default=120, ge=1, le=180)

    @model_validator(mode="after")
    def one_source(self) -> ScanRequest:
        if sum(bool(value) for value in (self.sample, self.zip_base64, self.project_id)) != 1:
            raise ValueError("project_id, sample, zip_base64 중 하나가 필요합니다")
        if self.sample is not None and self.sample not in SAMPLES:
            raise ValueError("지원하지 않는 예제입니다")
        return self


class ProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    filename: str = Field(default="source.zip", min_length=1, max_length=200)
    zip_base64: str = Field(min_length=1, max_length=12 * 1024 * 1024)


def create_uploaded_project(request: ProjectRequest) -> dict[str, Any]:
    try:
        data = base64.b64decode(request.zip_base64, validate=True)
        files = validate_zip(data)
        if not has_project_inputs([Path(file.filename) for file in files if not file.is_dir()]):
            raise ValueError("NO_SOURCE")
        with tempfile.TemporaryDirectory(prefix="patchlens-validate-") as folder:
            extract_zip(data, Path(folder))
    except Exception as exc:
        # 압축 해제 오류에 원본 파일 이름이나 내용이 담기지 않도록 한다.
        raise HTTPException(422, "ZIP을 확인해 주세요. 8MB·200개 파일 이하의 UTF-8 텍스트 소스 또는 의존성 파일이 필요합니다. 실행 파일·시크릿 파일은 제외해 주세요.") from exc
    return project_store().create(request.name, request.description,
                                  Path(request.filename).name, data)


class ReportGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    external_llm_consent: bool = False


class ReportSaveDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sha256: str
    approved: bool


app = FastAPI(title="PatchLens", version="0.2.0")
runs: dict[str, dict[str, Any]] = {}
report_jobs: dict[str, dict[str, Any]] = {}
lock = Lock()


@app.middleware("http")
async def local_boundary(request: Request, call_next: Any) -> Response:
    origin = request.headers.get("origin")
    # Compose의 공개 포트가 달라도 실제 접속 주소와 같은 로컬 요청은 허용한다.
    # Host가 외부 도메인인 요청은 같은 출처처럼 보여도 허용하지 않는다.
    same_local_origin = (request.url.hostname in ("127.0.0.1", "localhost")
                         and origin == f"{request.url.scheme}://{request.url.netloc}")
    if request.method not in ("GET", "HEAD") and origin and origin not in (
        "http://127.0.0.1:5173", "http://localhost:5173",
        "http://127.0.0.1:8000", "http://localhost:8000",
    ) and not same_local_origin:
        return JSONResponse(status_code=403, content={
            "detail": "허용되지 않은 접속 주소의 요청입니다. 현재 앱 주소로 접속해 다시 시도해 주세요."})
    total = 0
    chunks = []
    async for chunk in request.stream():
        total += len(chunk)
        if total > 12 * 1024 * 1024 + 4096:
            return Response(status_code=413)
        chunks.append(chunk)
    request._body = b"".join(chunks)
    response: Response = await call_next(request)
    return response


@app.get("/api/v1/health")
def health() -> dict[str, Any]:
    try:
        rule_snapshot()
        rules_ready = True
    except ToolFailure:
        rules_ready = False
    semgrep_ready = image_available()
    osv_ready = isolated_image_available(OSV_IMAGE)
    return {"status": "ok", "service": "PatchLens", "phase": 1,
            "message": "미니 프로젝트 실행기", "scanner_ready": semgrep_ready and osv_ready and rules_ready,
            "semgrep_ready": semgrep_ready, "osv_ready": osv_ready, "rules_ready": rules_ready,
            "llm_ready": configured()}


@app.get("/api/v1/samples")
def samples() -> list[dict[str, str]]:
    return [{"id": key, "label": value[0]} for key, value in SAMPLES.items()]


@app.get("/api/v1/projects")
def projects() -> list[dict[str, Any]]:
    return project_store().projects()


@app.post("/api/v1/projects", status_code=201)
def create_project(request: ProjectRequest) -> dict[str, Any]:
    with lock:
        return create_uploaded_project(request)


def require_project(project_id: str) -> dict[str, Any]:
    try:
        return project_store().project(project_id)
    except KeyError as exc:
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다") from exc


@app.get("/api/v1/projects/{project_id}")
def get_project(project_id: str) -> dict[str, Any]:
    return require_project(project_id)


@app.delete("/api/v1/projects/{project_id}", status_code=204)
def delete_project(project_id: str) -> Response:
    with lock:
        require_project(project_id)
        if any(job["project_id"] == project_id and job["status"] == "RUNNING" for job in report_jobs.values()):
            raise HTTPException(409, "보고서 작성 중인 프로젝트는 삭제할 수 없습니다")
        scan_ids = [scan["scan_id"] for scan in project_store().scans(project_id)]
        try:
            report_tool().delete_project(project_id)
        except PermissionError as exc:
            raise HTTPException(403, "기본 프로젝트는 삭제할 수 없습니다") from exc
        except ValueError as exc:
            raise HTTPException(409, "검사가 진행 중인 프로젝트는 삭제할 수 없습니다") from exc
        for scan_id in scan_ids:
            runs.pop(scan_id, None)
    return Response(status_code=204)


@app.get("/api/v1/projects/{project_id}/files")
def project_files(project_id: str, path: str | None = None) -> Any:
    require_project(project_id)
    with project_source(project_id) as source:
        files = {file.relative_to(source).as_posix(): file for file in checked_tree(source)}
        if path is None:
            return [{"path": key, "size": file.stat().st_size} for key, file in files.items()]
        if path not in files:
            raise HTTPException(404, "파일을 찾을 수 없습니다")
        raw = files[path].read_bytes()
        return {"path": path, "content": raw[:100000].decode("utf-8", errors="replace"),
                "truncated": len(raw) > 100000}


def worker(scan_id: str, request: ScanRequest, runtime: Runtime) -> None:
    try:
        assert request.project_id is not None
        with project_source(request.project_id) as source:
            if project_store().project(request.project_id)["is_default"]:
                snapshot = json.loads((ROOT / "demo/inputs/sca/advisories.json").read_text(encoding="utf-8"))
            else:
                snapshot = None
            result = run_scan(source, runtime, snapshot=snapshot)
            attach_source_context(result, source)
    except Exception:
        # 원문·파서 오류·내부 경로는 응답하지 않는다.
        result = {"status": "FAILED", "stop_reason": "INVALID_INPUT_OR_EXECUTION_ERROR",
                  "findings": [], "trace": runtime.trace, "usage": runtime.summary(),
                  "limitations": ["입력 또는 실행 환경을 확인해 주세요."]}
    with lock:
        project_store().finish(scan_id, result)
        runs[scan_id]["report"] = result
        runs[scan_id]["status"] = result["status"]


@app.post("/api/v1/scans", status_code=202)
def start_scan(request: ScanRequest) -> dict[str, str]:
    if not configured():
        raise HTTPException(503, "단일 에이전트의 API 키와 모델 설정이 필요합니다")
    source_id = request.project_id or request.sample
    project = require_project(source_id) if source_id else {}
    if (request.zip_base64 or (project and not project["is_default"])) and not request.external_llm_consent:
        raise HTTPException(403, "프로젝트 정보·검사 결과·최소 소스 발췌의 외부 AI 전송 동의가 필요합니다")
    with lock:
        if project:
            project = require_project(project["id"])
        expired = [key for key, value in runs.items() if time.monotonic() - value["created"] > 3600]
        for key in expired:
            runs.pop(key)
        if any(value["status"] == "RUNNING" for value in runs.values()):
            raise HTTPException(409, "현재 분석이 진행 중입니다")
        if not project:
            project = create_uploaded_project(ProjectRequest(name="업로드 프로젝트", zip_base64=request.zip_base64 or ""))
        request = request.model_copy(update={"project_id": project["id"]})
        scan_id = secrets.token_urlsafe(18)
        runtime = Runtime(Budget(request.max_steps, request.max_llm_calls,
                                 request.max_tokens, request.max_seconds),
                          cancel=Event(), private=not project["is_default"],
                          consent=request.external_llm_consent)
        project_store().begin(scan_id, project["id"])
        runs[scan_id] = {"status": "RUNNING", "created": time.monotonic(), "runtime": runtime}
    Thread(target=worker, args=(scan_id, request, runtime), daemon=True).start()
    return {"scan_id": scan_id, "status": "RUNNING"}


def existing(scan_id: str) -> dict[str, Any]:
    if scan_id not in runs:
        try:
            saved = project_store().scan(scan_id)
        except KeyError as exc:
            raise HTTPException(404, "분석을 찾을 수 없습니다") from exc
        runtime = Runtime()
        if saved["report"]:
            runtime.trace = saved["report"]["trace"]
        return {**saved, "runtime": runtime}
    return runs[scan_id]


@app.get("/api/v1/scans")
def list_scans(project_id: str | None = None) -> list[dict[str, Any]]:
    if project_id:
        require_project(project_id)
    return project_store().scans(project_id)


@app.get("/api/v1/scans/{scan_id}")
def get_scan(scan_id: str) -> dict[str, Any]:
    try:
        return project_store().scan(scan_id)
    except KeyError as exc:
        raise HTTPException(404, "분석을 찾을 수 없습니다") from exc


@app.get("/api/v1/scans/{scan_id}/findings/{finding_id}/context")
def finding_source_context(scan_id: str, finding_id: str) -> dict[str, Any]:
    scan = get_scan(scan_id)
    report = scan.get("report") or {}
    findings = report.get("findings") or []
    finding = next((row for row in findings if row.get("id") == finding_id), None)
    if finding is None:
        raise HTTPException(404, "검사 항목을 찾을 수 없습니다")
    if "source_context" in finding:
        result: dict[str, Any] = finding["source_context"]
        return result
    # 기존 기록은 당시 소스 사본이 없으므로 현재 파일임을 명시한다.
    with project_source(scan["project_id"]) as source:
        return source_context(source, finding, origin="current_source")


@app.post("/api/v1/scans/{scan_id}/cancel")
def cancel_scan(scan_id: str) -> dict[str, str]:
    value = existing(scan_id)
    if value["status"] == "RUNNING":
        value["runtime"].cancel.set()
    return {"status": "CANCEL_REQUESTED"}


def report_failure(error: Exception) -> HTTPException:
    if isinstance(error, KeyError):
        return HTTPException(404, "프로젝트 또는 보고서를 찾을 수 없습니다")
    if isinstance(error, ToolFailure):
        return HTTPException(403, "보고서 저장 승인이 만료되었거나 내용·대상이 일치하지 않습니다")
    return HTTPException(500, "보고서 파일을 저장하거나 읽지 못했습니다. 다시 시도해 주세요.")


def report_worker(job_id: str, tool: ReportTool, project_id: str, scan_id: str, runtime: Runtime) -> None:
    try:
        result = generate_report(tool, project_id, scan_id, runtime, OpenAIModel())
        with lock:
            if runtime.cancel.is_set():
                tool.save_report(project_id, scan_id, Runtime(), approval_request_id=result["approval_request_id"],
                                 sha256=result["sha256"], approved=False)
                report_jobs[job_id].update(status="CANCELED")
            else:
                report_jobs[job_id].update(result, status="AWAITING_APPROVAL")
    except (ToolFailure, Stop) as error:
        with lock:
            report_jobs[job_id].update(status="CANCELED" if runtime.cancel.is_set() else "FAILED",
                                       stop_reason=str(error), message="보고서 초안을 완성하지 못했습니다. 다시 생성해 주세요.")
    except Exception:
        with lock:
            report_jobs[job_id].update(status="FAILED", message="보고서 생성 중 오류가 발생했습니다. 다시 시도해 주세요.")


@app.post("/api/v1/projects/{project_id}/reports/generate", status_code=202)
def start_report(project_id: str, request: ReportGenerationRequest) -> dict[str, str]:
    project = require_project(project_id)
    if not configured():
        raise HTTPException(503, "보고서를 생성할 AI 모델 설정이 필요합니다")
    if not project["is_default"] and not request.external_llm_consent:
        raise HTTPException(403, "검사 결과를 외부 AI에 보내 보고서를 작성하는 데 동의가 필요합니다")
    try:
        scan = project_store().scan(request.scan_id)
    except KeyError as error:
        raise HTTPException(404, "검사 결과를 찾을 수 없습니다") from error
    if scan["project_id"] != project_id or not scan.get("report") or scan["status"] == "RUNNING":
        raise HTTPException(409, "이 프로젝트의 완료된 검사 결과를 선택해 주세요")
    runtime = Runtime(private=not project["is_default"], consent=request.external_llm_consent)
    with lock:
        for key in [key for key, job in report_jobs.items()
                    if job["status"] != "RUNNING" and time.monotonic() - job["created"] > 3600]:
            report_jobs.pop(key)
        if any(job["project_id"] == project_id and job["status"] == "RUNNING" for job in report_jobs.values()):
            raise HTTPException(409, "보고서가 작성 중입니다. 완료 후 다시 요청해 주세요")
        job_id = secrets.token_urlsafe(18)
        report_jobs[job_id] = {"project_id": project_id, "scan_id": request.scan_id,
                               "runtime": runtime, "status": "RUNNING", "created": time.monotonic()}
    Thread(target=report_worker, args=(job_id, report_tool(), project_id, request.scan_id, runtime), daemon=True).start()
    return {"generation_id": job_id, "status": "RUNNING"}


def report_job(project_id: str, generation_id: str) -> dict[str, Any]:
    require_project(project_id)
    job = report_jobs.get(generation_id)
    if not job or job["project_id"] != project_id:
        raise HTTPException(404, "보고서 생성 요청을 찾을 수 없습니다")
    return job


@app.get("/api/v1/projects/{project_id}/report-generations/{generation_id}")
def get_report_job(project_id: str, generation_id: str) -> dict[str, Any]:
    with lock:
        return {key: value for key, value in report_job(project_id, generation_id).items()
                if key not in ("runtime", "created")}


@app.post("/api/v1/projects/{project_id}/report-generations/{generation_id}/cancel", status_code=204)
def cancel_report_job(project_id: str, generation_id: str) -> Response:
    with lock:
        job = report_job(project_id, generation_id)
        if job["status"] == "SAVED":
            raise HTTPException(409, "이미 저장된 보고서는 생성 취소로 삭제할 수 없습니다")
        job["runtime"].cancel.set()
        if job["status"] == "AWAITING_APPROVAL":
            try:
                report_tool().save_report(project_id, job["scan_id"], Runtime(),
                                          approval_request_id=job["approval_request_id"],
                                          sha256=job["sha256"], approved=False)
            except ToolFailure:
                pass  # 이미 승인·취소·만료된 초안은 다시 사용할 수 없다.
        job["status"] = "CANCELED"
    return Response(status_code=204)


@app.get("/api/v1/projects/{project_id}/report-drafts/{request_id}")
def preview_report_draft(project_id: str, request_id: str) -> dict[str, Any]:
    try:
        return report_tool().preview(project_id, request_id)
    except (KeyError, ToolFailure, OSError) as error:
        raise report_failure(error) from None


@app.post("/api/v1/projects/{project_id}/report-drafts/{request_id}/decision")
def save_report_decision(project_id: str, request_id: str, request: ReportSaveDecision) -> dict[str, Any]:
    try:
        tool = report_tool()
        preview = tool.preview(project_id, request_id)
        result = tool.save_report(project_id, preview["scan_id"], Runtime(), approval_request_id=request_id,
                                  sha256=request.sha256, approved=request.approved)
        with lock:
            for job in report_jobs.values():
                if job.get("approval_request_id") == request_id:
                    job["status"] = result["status"]
        return result
    except (KeyError, ToolFailure, OSError) as error:
        raise report_failure(error) from None


@app.get("/api/v1/projects/{project_id}/reports")
def list_project_reports(project_id: str) -> list[dict[str, Any]]:
    try:
        return report_tool().documents(project_id)
    except (KeyError, ToolFailure) as error:
        raise report_failure(error) from None


@app.get("/api/v1/projects/{project_id}/reports/{report_id}")
def get_project_report(project_id: str, report_id: str) -> dict[str, Any]:
    try:
        return report_tool().read(project_id, report_id)
    except (KeyError, ToolFailure, OSError) as error:
        raise report_failure(error) from None


@app.exception_handler(RequestValidationError)
async def safe_validation_error(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": "입력 형식이나 허용 범위를 확인해 주세요"})




@app.api_route("/api/{_unmatched:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
def unknown_api(_unmatched: str) -> None:
    raise HTTPException(404, "API를 찾을 수 없습니다")


# 컨테이너에서는 빌드된 UI를 API와 같은 origin에서 제공한다.
# 소스 실행 환경은 기존 Vite 개발 서버를 사용할 수 있다.
UI_DIST = ROOT / "frontend" / "dist"
if UI_DIST.is_dir():
    app.mount("/", StaticFiles(directory=UI_DIST, html=True), name="ui")
