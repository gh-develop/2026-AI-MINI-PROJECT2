"""Compose의 실제 UI, 내장 입력, ZIP, 승인 및 입력 정리를 검증한다. 유료 호출 없음."""
from __future__ import annotations

import base64
import io
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

BASE = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[1]


def request(path: str, body: Any = None) -> tuple[int, Any]:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={
        "Content-Type": "application/json", "Origin": BASE,
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            payload = response.read()
            if "application/json" in response.headers.get("Content-Type", ""):
                return response.status, json.loads(payload)
            return response.status, payload.decode()
    except urllib.error.HTTPError as error:
        return error.code, None


def scan(body: dict[str, Any], expected: int) -> str:
    status, value = request("/api/v1/scans", {**body, "mode": "A"})
    assert status == 202
    scan_id = value["scan_id"]
    for _ in range(240):
        _, value = request("/api/v1/scans/" + scan_id)
        if value["status"] != "RUNNING":
            break
        time.sleep(0.5)
    assert value["status"] == "COMPLETED", value
    report = value["report"]
    assert len(report["findings"]) == expected, report
    assert report["source_modified"] is False
    for finding in report["findings"]:
        assert not finding["file"].startswith("/")
        assert not finding["file"].startswith("scan-")
    return str(scan_id)


def main() -> None:
    status, health = request("/api/v1/health")
    assert status == 200 and health["scanner_ready"] and not health["llm_ready"]
    status, html = request("/")
    assert status == 200 and '<div id="root">' in html
    asset = re.search(r'src="([^"]+\.js)"', html)
    assert asset and request(asset[1])[0] == 200
    scan_id = scan({"sample": "jdbc"}, 1)
    scan({"sample": "jdbc-safe"}, 0)
    source = (ROOT / "evaluation/fixtures/sast/jdbc_sqli_vulnerable").rglob("*.java")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path in source:
            archive.writestr("nested project/" + path.name, path.read_bytes())
    scan({"zip_base64": base64.b64encode(buffer.getvalue()).decode()}, 1)
    status, pending = request(f"/api/v1/scans/{scan_id}/export-request", {})
    assert status == 200
    status, report = request(f"/api/v1/scans/{scan_id}/export", {
        "ticket": pending["ticket"], "sha256": pending["sha256"], "approved": True,
    })
    assert status == 200 and len(report["findings"]) == 1
    # 정상 종료 후 원본/ZIP 입력 복사본이 볼륨에 남지 않아야 한다.
    subprocess.run(["docker", "compose", "exec", "-T", "app", "python", "-c",
                    "from pathlib import Path; assert not list(Path('/scan-input').iterdir())"],
                   check=True, timeout=15)
    print("PASS: Compose UI/assets, health, vulnerable/safe/ZIP, export, staging cleanup")


if __name__ == "__main__":
    main()
