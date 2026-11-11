"""질문형 골든셋의 오프라인 생성·검증·조회·구조화 답변 비교."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from evaluation.dataset import (
    DATASET,
    build,
    candidate_input,
    grade_answer,
    jsonl,
    validate_dataset,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "validate", "list", "show", "grade"))
    parser.add_argument("--task")
    parser.add_argument("--type", dest="task_type")
    parser.add_argument("--with-answer", action="store_true", help="채점기 측 수동 검수 전용")
    parser.add_argument("--responses", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    result: Any
    if args.command == "build":
        result = build()
    elif args.command == "validate":
        result = validate_dataset()
    elif args.command == "show":
        if not args.task:
            parser.error("show에는 --task가 필요합니다")
        result = {"input": candidate_input(args.task)}
        if args.with_answer:
            result["grading_only"] = next(a for a in jsonl(DATASET / "private/answers.jsonl") if a["task_id"] == args.task)
    elif args.command == "list":
        result = [q for q in jsonl(DATASET / "public/questions.jsonl") if not args.task_type or q["task_type"] == args.task_type]
    else:
        if not args.responses:
            parser.error("grade에는 --responses JSONL이 필요합니다. 실제 응답은 local_demo의 4-2에서 생성하세요.")
        questions = jsonl(DATASET / "public/questions.jsonl")
        answers = {a["task_id"]: a for a in jsonl(DATASET / "private/answers.jsonl")}
        responses = jsonl(args.responses)
        indexed = {r["task_id"]: r for r in responses}
        if len(indexed) != len(responses) or not set(indexed).issubset(answers):
            raise ValueError("DUPLICATE_OR_UNKNOWN_RESPONSE_TASK")
        rows = [{"task_id": q["task_id"], **grade_answer(q, answers[q["task_id"]], indexed.get(q["task_id"], {}))}
                for q in questions]
        result = {"tasks": rows, "counts": {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "NOT_READY", "ERROR")},
                  "scope": "STRUCTURED_VALUE_AND_EVIDENCE_PRESENCE_ONLY", "trajectory": "NOT_EVALUATED"}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    if isinstance(result, dict):
        counts = result.get("counts", {})
        if result.get("status") == "FAIL" or counts.get("FAIL") or counts.get("ERROR"):
            return 1
        if counts.get("NOT_READY"):
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
