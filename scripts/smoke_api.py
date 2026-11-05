"""테스트 전용 모델을 주입해 단일 에이전트/API/실제 격리 스캐너를 확인한다."""
import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

BASE = "http://127.0.0.1:8765/api/v1"


def request(endpoint: str, payload: Any = None) -> tuple[int, Any]:
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(BASE + endpoint, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except urllib.error.HTTPError as error:
        return error.code, None


test_server = """
import sys
sys.path.insert(0, 'backend')
import uvicorn
import app.main as api
from app.agent import run_scan
from app.model import FakeModel
api.configured = lambda: True
api.run_scan = lambda source, runtime, **kwargs: run_scan(source, runtime, model=FakeModel(), **kwargs)
uvicorn.run(api.app, host='127.0.0.1', port=8765)
"""
test_data = tempfile.TemporaryDirectory(prefix="patchlens-smoke-")
process = subprocess.Popen([sys.executable, "-c", test_server],
                          env={**os.environ, "PATCHLENS_DATA_DIR": test_data.name},
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            if request("/health")[0] == 200:
                break
        except OSError:
            time.sleep(0.1)
    else:
        raise AssertionError("API_START_FAILED")
    status, value = request("/scans", {"sample": "jdbc"})
    assert status == 202
    scan_id = value["scan_id"]
    for _ in range(180):
        status, value = request("/scans/" + scan_id)
        if value["status"] != "RUNNING":
            break
        time.sleep(0.3)
    assert value["status"] == "COMPLETED", value
    assert len(value["report"]["findings"]) == 1
    assert value["report"]["source_modified"] is False
    assert value["report"]["pipeline"] == "agent" and "mode" not in value["report"]
    tools = [e["tool"] for e in value["report"]["trace"] if e["kind"] == "tool"]
    assert tools.index("llm.plan") < tools.index("semgrep.scan") < tools.index("llm.review")
    for source, count in (({"sample": "jdbc-safe"}, 0),):
        _, extra = request("/scans", source)
        for _ in range(240):
            _, extra = request("/scans/" + extra["scan_id"])
            if extra["status"] != "RUNNING":
                break
            time.sleep(0.5)
        assert extra["status"] == "COMPLETED" and len(extra["report"]["findings"]) == count
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path in Path("evaluation/fixtures/sast/jdbc_sqli_vulnerable").rglob("*.java"):
            archive.writestr("nested project/" + path.name, path.read_bytes())
    _, extra = request("/scans", {"zip_base64": base64.b64encode(buffer.getvalue()).decode(),
                                "external_llm_consent": True})
    for _ in range(240):
        _, extra = request("/scans/" + extra["scan_id"])
        if extra["status"] != "RUNNING":
            break
        time.sleep(0.5)
    assert extra["status"] == "COMPLETED" and len(extra["report"]["findings"]) == 1
    status, pending = request("/scans/" + scan_id + "/export-request", {})
    assert status == 200 and pending["preview"]["findings"]
    body = {"ticket": pending["ticket"], "sha256": pending["sha256"], "approved": False}
    assert request("/scans/" + scan_id + "/export", body)[0] == 204
    assert request("/scans/" + scan_id + "/export", {**body, "approved": True})[0] == 403
    _, pending = request("/scans/" + scan_id + "/export-request", {})
    status, exported = request("/scans/" + scan_id + "/export",
                               {"ticket": pending["ticket"], "sha256": pending["sha256"], "approved": True})
    assert status == 200 and exported["findings"]
    status, pending_scan = request("/scans", {"sample": "jdbc"})
    assert status == 202
    canceled_id = pending_scan["scan_id"]
    for _ in range(100):
        live = subprocess.run(["docker", "ps", "-q", "--filter", "ancestor=semgrep/semgrep:1.183.0"],
                              capture_output=True, text=True, check=True)
        if live.stdout.strip():
            break
        time.sleep(0.05)
    else:
        raise AssertionError("SCANNER_DID_NOT_START")
    request("/scans/" + canceled_id + "/cancel", {})
    canceled: dict[str, Any] = {"status": "RUNNING"}
    for _ in range(100):
        _, canceled = request("/scans/" + canceled_id)
        if canceled["status"] != "RUNNING":
            break
        time.sleep(0.2)
    else:
        raise AssertionError("SCAN_CANCEL_TIMEOUT")
    assert canceled["status"] == "CANCELED", canceled
    remaining = subprocess.run(["docker", "ps", "-aq", "--filter", "ancestor=semgrep/semgrep:1.183.0"],
                               capture_output=True, text=True, check=True)
    assert remaining.stdout.strip() == "", "SCANNER_CONTAINER_LEAK"
    print("SMOKE: 단일 에이전트 계획/검사/검토, 실제 API/격리 스캐너, 안전·ZIP 입력/승인/취소 통과 (모델은 테스트 대역)")
finally:
    process.terminate()
    process.wait(timeout=10)
    test_data.cleanup()
