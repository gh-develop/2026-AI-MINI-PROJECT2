"""DB 없는 로컬 미니 프로젝트 API. 상태는 프로세스 종료 시 사라진다."""
from __future__ import annotations

import base64
import json
import secrets
import tempfile
import time
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.agent import run_scan
from app.approval import ApprovalGate
from app.model import configured
from app.runtime import Budget, Runtime
from app.safety import MAX_BYTES, extract_zip
from app.scanners import image_available

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = {
    "owasp": ("OWASP 공개 사례 6개", "demo/inputs/owasp-java"),
    "jdbc": ("JDBC 입력 결합 예제", "evaluation/fixtures/sast/jdbc_sqli_vulnerable"),
    "jdbc-safe": ("JDBC 매개변수 바인딩 예제", "evaluation/fixtures/sast/jdbc_sqli_safe"),
    "log4j": ("Log4j 2.14.1 예제", "demo/inputs/sca"),
}


class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample: str | None = None
    zip_base64: str | None = Field(default=None, max_length=12 * 1024 * 1024)
    mode: Literal["A", "B", "C"] = "C"
    private_source: bool = True
    external_llm_consent: bool = False
    max_steps: int = Field(default=16, ge=1, le=32)
    max_llm_calls: int = Field(default=3, ge=0, le=4)
    max_tokens: int = Field(default=30000, ge=0, le=50000)
    max_seconds: float = Field(default=120, ge=1, le=180)

    @model_validator(mode="after")
    def one_source(self) -> ScanRequest:
        if bool(self.sample) == bool(self.zip_base64):
            raise ValueError("sample 또는 zip_base64 중 하나가 필요합니다")
        if self.sample is not None and self.sample not in SAMPLES:
            raise ValueError("지원하지 않는 예제입니다")
        return self


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket: str
    sha256: str
    approved: bool


app = FastAPI(title="VulnGuard AI", version="0.2.0")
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
    return {"status": "ok", "service": "VulnGuard AI", "phase": 1,
            "message": "미니 프로젝트 실행기", "scanner_ready": image_available(),
            "llm_ready": configured()}


@app.get("/api/v1/samples")
def samples() -> list[dict[str, str]]:
    return [{"id": key, "label": value[0]} for key, value in SAMPLES.items()]


def worker(scan_id: str, request: ScanRequest, runtime: Runtime) -> None:
    try:
        with tempfile.TemporaryDirectory(prefix="vulnguard-") as folder:
            if request.sample:
                source = ROOT / SAMPLES[request.sample][1]
                snapshot = json.loads((ROOT / "evaluation/fixtures/sca/advisories_snapshot.json").read_text(encoding="utf-8"))
            else:
                source = Path(folder)
                assert request.zip_base64 is not None
                data = base64.b64decode(request.zip_base64, validate=True)
                if len(data) > MAX_BYTES:
                    raise ValueError("ZIP_LIMIT")
                extract_zip(data, source)
                snapshot = None
            result = run_scan(source, runtime, mode=request.mode, snapshot=snapshot)
    except Exception:
        # 원문·파서 오류·내부 경로는 응답하지 않는다.
        result = {"status": "FAILED", "stop_reason": "INVALID_INPUT_OR_EXECUTION_ERROR",
                  "findings": [], "trace": runtime.trace, "usage": runtime.summary(),
                  "limitations": ["입력 또는 실행 환경을 확인해 주세요."]}
    with lock:
        runs[scan_id]["report"] = result
        runs[scan_id]["status"] = result["status"]


@app.post("/api/v1/scans", status_code=202)
def start_scan(request: ScanRequest) -> dict[str, str]:
    with lock:
        expired = [key for key, value in runs.items() if time.monotonic() - value["created"] > 3600]
        for key in expired:
            runs.pop(key)
        if any(value["status"] == "RUNNING" for value in runs.values()):
            raise HTTPException(409, "현재 분석이 진행 중입니다")
        if len(runs) >= 20:
            raise HTTPException(429, "보관 한도에 도달했습니다. 서버를 재시작해 주세요")
        scan_id = secrets.token_urlsafe(18)
        runtime = Runtime(Budget(request.max_steps, request.max_llm_calls,
                                 request.max_tokens, request.max_seconds),
                          cancel=Event(), private=not bool(request.sample),
                          consent=request.external_llm_consent)
        runs[scan_id] = {"status": "RUNNING", "created": time.monotonic(), "runtime": runtime}
    Thread(target=worker, args=(scan_id, request, runtime), daemon=True).start()
    return {"scan_id": scan_id, "status": "RUNNING"}


def existing(scan_id: str) -> dict[str, Any]:
    if scan_id not in runs:
        raise HTTPException(404, "분석을 찾을 수 없습니다")
    return runs[scan_id]


@app.get("/api/v1/scans")
def list_scans() -> list[dict[str, str]]:
    return [{"scan_id": key, "status": value["status"]} for key, value in runs.items()]


@app.get("/api/v1/scans/{scan_id}")
def get_scan(scan_id: str) -> dict[str, Any]:
    value = existing(scan_id)
    return {"scan_id": scan_id, "status": value["status"], "report": value.get("report")}


@app.post("/api/v1/scans/{scan_id}/cancel")
def cancel_scan(scan_id: str) -> dict[str, str]:
    value = existing(scan_id)
    if value["status"] == "RUNNING":
        value["runtime"].cancel.set()
    return {"status": "CANCEL_REQUESTED"}


@app.post("/api/v1/scans/{scan_id}/export-request")
def export_request(scan_id: str) -> dict[str, Any]:
    value = existing(scan_id)
    if "report" not in value:
        raise HTTPException(409, "분석이 완료되지 않았습니다")
    with lock:
        value["runtime"].emit("policy", tool="report.export", decision="APPROVAL_REQUIRED")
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
    if payload is None:
        return Response(status_code=204)
    return Response(payload, media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="vulnguard-report.json"'})


@app.get("/api/v1/evaluation")
def evaluation_report() -> dict[str, Any]:
    report_path = ROOT / "evaluation/reports/latest.json"
    if not report_path.is_file():
        return {"status": "NOT_READY", "reason": "평가를 실행하고 보고서를 생성해 주세요"}
    result: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
    return result


@app.exception_handler(RequestValidationError)
async def safe_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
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


# 컨테이너에서는 빌드된 UI를 API와 같은 origin에서 제공한다.
# 소스 실행 환경은 기존 Vite 개발 서버를 사용할 수 있다.
UI_DIST = ROOT / "frontend" / "dist"
if UI_DIST.is_dir():
    app.mount("/", StaticFiles(directory=UI_DIST, html=True), name="ui")
