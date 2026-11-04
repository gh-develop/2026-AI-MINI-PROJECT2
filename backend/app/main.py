"""Phase 0 상태 API. 소스 접수·분석·외부 API 호출은 아직 제공하지 않는다."""
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ok"] = "ok"
    service: Literal["VulnGuard AI"] = "VulnGuard AI"
    phase: Literal[0] = 0
    message: str = "기본 API가 실행 중입니다. 취약점 분석 기능은 아직 준비되지 않았습니다."
    scanner_ready: Literal[False] = False
    llm_ready: Literal[False] = False


app = FastAPI(title="VulnGuard AI", version="0.1.0")


@app.get("/api/v1/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()
