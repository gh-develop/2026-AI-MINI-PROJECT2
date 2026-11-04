"""Phase 0용 CLI. 실행기가 없으면 NOT_READY이며 점수·비용을 만들지 않는다."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from evaluation.schema import TASK_ADAPTER
from evaluation.validation import validate_manifest


def exit_code(report: dict[str, Any]) -> int:
    if report["structural_errors"] or report["counts"]["ERROR"]:
        return 1
    return 0 if report["ready_for_evaluation"] else 2


def phase_zero_run(readiness: dict[str, Any], mode: str) -> dict[str, Any]:
    tasks = []
    for check in readiness["tasks"]:
        status = "ERROR" if check["status"] == "ERROR" else "NOT_READY"
        tasks.append({
            **check, "status": status,
            "reason_codes": [*check["reason_codes"], "CANDIDATE_RUNNER_NOT_IMPLEMENTED"],
            "result_pass": None, "trajectory_pass": None, "trace": [],
            "model_calls": None, "input_tokens": None, "output_tokens": None,
            "cost_usd": None, "latency_ms": None,
        })
    return {
        "phase": 0, "mode": mode, "candidate_executed": False,
        "planned_task_count": len(tasks), "executed_task_count": 0,
        "counts": {key: sum(t["status"] == key for t in tasks)
                   for key in ("PASS", "FAIL", "NOT_READY", "ERROR")},
        "metrics": None, "tasks": tasks,
        "structural_errors": readiness["structural_errors"],
    }


def markdown(report: dict[str, Any]) -> str:
    lines = [
        "# VulnGuard AI 평가 준비 상태", "",
        "Phase 0에서는 실제 분석 실행기와 탐지 채점을 구현하지 않았습니다.",
        "NOT_READY를 통과로 세지 않으며 실행하지 않은 비용·지연·정확도는 null입니다.", "",
    ]
    for run in report.get("runs", [report]):
        lines += [
            f"## 구성 {run['mode']}", "",
            f"계획 {run['planned_task_count']}개 / 실제 실행 {run['executed_task_count']}개",
            (f"PASS {run['counts']['PASS']} / FAIL {run['counts']['FAIL']} / "
            f"NOT_READY {run['counts']['NOT_READY']} / ERROR {run['counts']['ERROR']}"), "",
            "| TASK | 상태 | 사유 |", "|---|---|---|",
        ]
        lines += [f"| {t['task_id']} | {t['status']} | {', '.join(t['reason_codes'])} |"
                  for t in run["tasks"]]
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="골든셋 준비 상태·Phase 0 실행 골격")
    parser.add_argument("command", choices=["golden-validate", "golden-list", "schema", "run", "compare", "report"])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--mode", choices=["A", "B", "C"], default="C")
    parser.add_argument("--task")
    parser.add_argument("--suite")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "schema":
        print(json.dumps(TASK_ADAPTER.json_schema(), ensure_ascii=False, indent=2))
        return 0
    tasks, readiness = validate_manifest(args.root)
    if args.command == "golden-list":
        print(json.dumps([{"task_id": t.task_id, "domain": t.domain, "suite": t.suite,
                           "review_status": t.oracle.review_status} for t in tasks], ensure_ascii=False, indent=2))
        return 1 if readiness["structural_errors"] else 0
    if args.command == "golden-validate":
        print(json.dumps(readiness, ensure_ascii=False, indent=2))
        return exit_code(readiness)
    if args.task or args.suite:
        readiness = dict(readiness)
        readiness["tasks"] = [t for t in readiness["tasks"]
                              if (not args.task or t["task_id"] == args.task)
                              and (not args.suite or t["suite"] == args.suite)]
        if not readiness["tasks"]:
            readiness["structural_errors"] = [*readiness["structural_errors"], "EMPTY_SELECTION"]
    manifest = args.root / "evaluation/golden/manifest.v1.jsonl"
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.is_file() else None
    if args.command == "compare":
        report: dict[str, Any] = {"manifest_sha256": digest,
                                 "runs": [phase_zero_run(readiness, m) for m in ("A", "B", "C")]}
    else:
        report = {**phase_zero_run(readiness, args.mode), "manifest_sha256": digest}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        args.output.with_suffix(".md").write_text(markdown(report), encoding="utf-8")
    print(markdown(report) if args.command == "report"
          else json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if readiness["structural_errors"] or any(t["status"] == "ERROR" for t in readiness["tasks"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
