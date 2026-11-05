"""검증 전용 모델로 동일한 에이전트/API/격리 스캐너를 검사한다. 유료 호출 없음."""
from __future__ import annotations

import json
import re
import subprocess
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def main() -> None:
    with urllib.request.urlopen(BASE + "/api/v1/health", timeout=15) as response:
        health = json.load(response)
    assert health["scanner_ready"] and not health["llm_ready"]
    with urllib.request.urlopen(BASE, timeout=15) as response:
        html = response.read().decode()
    assert '<div id="root">' in html
    asset = re.search(r'src="([^"]+\.js)"', html)
    assert asset
    with urllib.request.urlopen(BASE + asset[1], timeout=15) as response:
        assert response.status == 200
    # 운영 API에는 키 없는 실행 경로가 없어야 한다.
    request = urllib.request.Request(BASE + "/api/v1/scans", data=b'{"sample":"jdbc"}',
                                     headers={"Content-Type": "application/json", "Origin": BASE})
    try:
        urllib.request.urlopen(request, timeout=15)
    except urllib.error.HTTPError as error:
        assert error.code == 503
    else:
        raise AssertionError("UNCONFIGURED_AGENT_STARTED")
    # 테스트 전용 서버에만 모델 대역을 주입한다. 운영 앱에는 설정/모드를 추가하지 않는다.
    subprocess.run(["docker", "compose", "exec", "-T", "app", "python", "scripts/smoke_api.py"],
                   check=True, timeout=240)
    subprocess.run(["docker", "compose", "exec", "-T", "app", "python", "-c",
                    "from pathlib import Path; assert not list(Path('/scan-input').iterdir())"],
                   check=True, timeout=15)
    print("PASS: Compose UI, readiness gate, single agent API/scanner/ZIP/export/cleanup (test model)")


if __name__ == "__main__":
    main()
