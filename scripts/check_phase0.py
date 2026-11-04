"""CI에서 NOT_READY가 성공으로 위장되지 않았는지 검사한다."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for command in ("golden-validate", "run", "compare"):
    output = root / "work" / (command + ".json")
    args = [sys.executable, "-m", "evaluation.cli", command]
    if command != "golden-validate":
        args += ["--output", str(output)]
    result = subprocess.run(args, check=False, cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=20)
    assert result.returncode == 2, (command, result.returncode, result.stderr)
    data = json.loads(result.stdout)
    runs = data.get("runs", [data])
    for run in runs:
        assert run["counts"] == {"PASS": 0, "FAIL": 0, "NOT_READY": 60, "ERROR": 0}
        if command != "golden-validate":
            assert run["candidate_executed"] is False
    print(command + ": exit=2, PASS=0, NOT_READY=60 — 예상한 Phase 0 상태")
