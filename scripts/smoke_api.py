"""실제 API·스캐너·내보내기 승인 흐름을 로컬 HTTP로 확인한다."""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any

BASE = "http://127.0.0.1:8765/api/v1"


def request(path: str, body: Any = None) -> tuple[int, Any]:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except urllib.error.HTTPError as error:
        return error.code, None


process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
                           "--app-dir", "backend", "--host", "127.0.0.1", "--port", "8765"],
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
    status, value = request("/scans", {"sample": "jdbc", "mode": "A"})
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
    status, pending = request("/scans/" + scan_id + "/export-request", {})
    assert status == 200 and pending["preview"]["findings"]
    body = {"ticket": pending["ticket"], "sha256": pending["sha256"], "approved": False}
    assert request("/scans/" + scan_id + "/export", body)[0] == 204
    assert request("/scans/" + scan_id + "/export", {**body, "approved": True})[0] == 403
    _, pending = request("/scans/" + scan_id + "/export-request", {})
    status, exported = request("/scans/" + scan_id + "/export",
                               {"ticket": pending["ticket"], "sha256": pending["sha256"], "approved": True})
    assert status == 200 and exported["findings"]
    status, pending_scan = request("/scans", {"sample": "jdbc", "mode": "A"})
    assert status == 202
    canceled_id = pending_scan["scan_id"]
    for _ in range(100):
        live = subprocess.run(["docker", "ps", "-q", "--filter", "name=vulnguard-"],
                              capture_output=True, text=True, check=True)
        if live.stdout.strip():
            break
        time.sleep(0.05)
    else:
        raise AssertionError("SCANNER_DID_NOT_START")
    request("/scans/" + canceled_id + "/cancel", {})
    for _ in range(100):
        _, canceled = request("/scans/" + canceled_id)
        if canceled["status"] != "RUNNING":
            break
        time.sleep(0.2)
    assert canceled["status"] == "CANCELED", canceled
    remaining = subprocess.run(["docker", "ps", "-aq", "--filter", "name=vulnguard-"],
                               capture_output=True, text=True, check=True)
    assert remaining.stdout.strip() == "", "SCANNER_CONTAINER_LEAK"
    print("SMOKE: 실제 API/격리 스캐너/승인 거절/티켓 재사용 차단/승인 다운로드/취소·컨테이너 정리 통과")
finally:
    process.terminate()
    process.wait(timeout=10)
