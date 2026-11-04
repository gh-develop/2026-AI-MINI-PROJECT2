"""CI 평가: 요약 및 원문 없는 JSON을 보관. LLM 키가 없으면 B/C 미실행을 유지한다."""
import json
from pathlib import Path

from evaluation.cli import main

output = Path("evaluation/results/latest.json")
code = main(["compare", "--output", str(output)])
report = json.loads(output.read_text())
for run in report["runs"]:
    print("EVALSUMMARY|" + json.dumps({"mode": run["mode"], "counts": run["counts"],
                                      "metrics": run["metrics"]}))
# 도구를 통해 다시 읽고 원격 보고서로 보관할 수 있는 제한된 비민감 결과.
encoded = json.dumps(report, ensure_ascii=True, separators=(",", ":"))
for position in range(0, len(encoded), 3000):
    print("EVALJSON|" + encoded[position:position + 3000])
if code not in (0, 2):
    raise SystemExit(code)
assert report["runs"][0]["executed_task_count"] == 60
assert report["runs"][0]["counts"]["NOT_READY"] == 0
