"""CI 평가: 요약 및 원문 없는 JSON을 보관. LLM 키가 없으면 에이전트 탐지 태스크를 NOT_READY로 유지한다."""
import json
from pathlib import Path

from evaluation.cli import main

output = Path("evaluation/results/latest.json")
code = main(["run", "--output", str(output)])
report = json.loads(output.read_text())
print("EVALSUMMARY|" + json.dumps({"pipeline": report["pipeline"], "counts": report["counts"],
                                  "metrics": report["metrics"]}))
# 도구를 통해 다시 읽고 원격 보고서로 보관할 수 있는 제한된 비민감 결과.
encoded = json.dumps(report, ensure_ascii=True, separators=(",", ":"))
for position in range(0, len(encoded), 3000):
    print("EVALJSON|" + encoded[position:position + 3000])
if code not in (0, 2):
    raise SystemExit(code)
assert report["pipeline"] == "agent"
assert report["planned_task_count"] == 60
