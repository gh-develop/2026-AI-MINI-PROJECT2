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

from app.agent import PIPELINE, run_scan
from app.approval import ApprovalGate
from app.finding_context import attach_source_context, source_context
from app.model import configured
from app.projects import DEFAULTS, ProjectStore
from app.runtime import Budget, Runtime
from app.safety import checked_tree, extract_zip, validate_zip
from app.scanners import image_available

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = {
    "owasp": ("OWASP 공개 사례 6개", "demo/inputs/owasp-java"),
    "jdbc": ("JDBC 입력 결합 예제", "evaluation/fixtures/sast/jdbc_sqli_vulnerable"),
    "jdbc-safe": ("JDBC 매개변수 바인딩 예제", "evaluation/fixtures/sast/jdbc_sqli_safe"),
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
    max_steps: int = Field(default=16, ge=1, le=32)
    max_llm_calls: int = Field(default=3, ge=0, le=4)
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
        if not any(not file.is_dir() and Path(file.filename).suffix.lower() in (".java", ".xml")
                   for file in files):
            raise ValueError("NO_SOURCE")
        with tempfile.TemporaryDirectory(prefix="patchlens-validate-") as folder:
            extract_zip(data, Path(folder))
    except Exception as exc:
        # 압축 해제 오류에 원본 파일 이름이나 내용이 담기지 않도록 한다.
        raise HTTPException(422, "ZIP을 확인해 주세요. 8MB·200개 파일 이하이며 Java/XML 소스가 필요합니다.") from exc
    return project_store().create(request.name, request.description,
                                  Path(request.filename).name, data)


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket: str
    sha256: str
    approved: bool


app = FastAPI(title="PatchLens", version="0.2.0")
runs: dict[str, dict[str, Any]] = {}
lock = Lock()
approvals = ApprovalGate()


@app.middleware("http")
async def local_boundary(request: Request, call_next: Any) -> Response:
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD") and origin and origin not in (
        "http://127.0.0.1:5173", "http://localhost:5173",
        "http://127.0.0.1:8000", "http://localhost:8000",
    ):
        return Response(status_code=403)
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
    return {"status": "ok", "service": "PatchLens", "phase": 1,
            "message": "미니 프로젝트 실행기", "scanner_ready": image_available(),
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
        scan_ids = [scan["scan_id"] for scan in project_store().scans(project_id)]
        try:
            project_store().delete(project_id)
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
                snapshot = json.loads((ROOT / "evaluation/fixtures/sca/advisories_snapshot.json").read_text(encoding="utf-8"))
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
        raise HTTPException(503, "AI 계획·검토를 위한 API 키와 모델 설정이 필요합니다")
    source_id = request.project_id or request.sample
    project = require_project(source_id) if source_id else None
    if (request.zip_base64 or (project and not project["is_default"])) and not request.external_llm_consent:
        raise HTTPException(403, "비공개 프로젝트 근거의 외부 AI 전송 동의가 필요합니다")
    with lock:
        if project is not None:
            project = require_project(project["id"])
        expired = [key for key, value in runs.items() if time.monotonic() - value["created"] > 3600]
        for key in expired:
            runs.pop(key)
        if any(value["status"] == "RUNNING" for value in runs.values()):
            raise HTTPException(409, "현재 분석이 진행 중입니다")
        if project is None:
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
    finding = next((row for row in report.get("findings", []) if row.get("id") == finding_id), None)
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


@app.post("/api/v1/scans/{scan_id}/export-request")
def export_request(scan_id: str) -> dict[str, Any]:
    value = existing(scan_id)
    if not value.get("report"):
        raise HTTPException(409, "분석이 완료되지 않았습니다")
    with lock:
        value["runtime"].emit("policy", tool="report.export", decision="APPROVAL_REQUIRED")
        project_store().update_report(scan_id, value["report"])
        return approvals.request(scan_id, value["report"])


@app.post("/api/v1/scans/{scan_id}/export")
def export_decision(scan_id: str, request: ApprovalRequest) -> Response:
    value = existing(scan_id)
    try:
        with lock:
            payload = approvals.decide(request.ticket, scan_id, request.sha256, request.approved)
    except ValueError:
        raise HTTPException(403, "승인 요청이 만료되었거나 일치하지 않습니다") from None
    value["runtime"].emit("approval", tool="report.export",
                          decision="APPROVED" if payload is not None else "REJECTED")
    project_store().update_report(scan_id, value["report"])
    if payload is None:
        return Response(status_code=204)
    return Response(payload, media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="patchlens-report.json"'})


@app.get("/api/v1/evaluation")
def evaluation_report() -> dict[str, Any]:
    report_path = ROOT / "evaluation/reports/latest.json"
    if not report_path.is_file():
        return {"status": "NOT_READY", "reason": "평가를 실행하고 보고서를 생성해 주세요"}
    result: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
    if result.get("pipeline") != PIPELINE:
        return {"status": "NOT_READY", "reason": "단일 에이전트 평가를 새로 실행해 주세요"}
    return result


@app.exception_handler(RequestValidationError)
async def safe_validation_error(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": "입력 형식이나 허용 범위를 확인해 주세요"})


@app.get("/api/v1/demo/baseline")
def demo_baseline() -> dict[str, Any]:
    pointer = ROOT / "demo/current.json"
    if not pointer.is_file():
        return {"status": "NOT_READY", "reason": "사전 시연 기준 실행이 아직 없습니다"}
    reference = json.loads(pointer.read_text(encoding="utf-8"))
    path = (ROOT / reference["report_path"]).resolve()
    if not path.is_relative_to((ROOT / "demo/baselines").resolve()) or not path.is_file():
        raise HTTPException(404, "기준 실행 기록을 찾을 수 없습니다")
    result: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return result


@app.api_route("/api/{_unmatched:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
def unknown_api(_unmatched: str) -> None:
    raise HTTPException(404, "API를 찾을 수 없습니다")


# 컨테이너에서는 빌드된 UI를 API와 같은 origin에서 제공한다.
# 소스 실행 환경은 기존 Vite 개발 서버를 사용할 수 있다.
UI_DIST = ROOT / "frontend" / "dist"
if UI_DIST.is_dir():
    app.mount("/", StaticFiles(directory=UI_DIST, html=True), name="ui")
