"""저장된 두 실제 시연 기록을 비교한다. 분석기나 LLM은 호출하지 않는다."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def compare(baseline: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    conditions = {}
    for key in ("source_commit", "models", "public_source_commit", "rules_sha256",
                "input_hashes", "applied_model_prices"):
        before, after = baseline.get(key), current.get(key)
        conditions[key] = {"baseline": before, "current": after,
                           "match": before == after if before is not None and after is not None else None}
    conditions["working_tree_clean"] = {
        "baseline": baseline.get("source_dirty"), "current": current.get("source_dirty"),
        "match": (not baseline["source_dirty"] and not current["source_dirty"])
        if baseline.get("source_dirty") is not None and current.get("source_dirty") is not None else None,
    }
    before_cases = {c["case_id"]: c for c in baseline["case_results"]}
    after_cases = {c["case_id"]: c for c in current["case_results"]}
    cases = []
    for case_id in sorted(before_cases.keys() | after_cases.keys()):
        before, after = before_cases.get(case_id), after_cases.get(case_id)
        fields = ("scope_cwe", "expected_vulnerability_exists", "predicted", "label")
        changed = before is None or after is None or any(before.get(k) != after.get(k) for k in fields)
        cases.append({"case_id": case_id, "changed": changed,
                      "baseline": before, "current": after})
    usage = {}
    for field in ("model_calls", "input_tokens", "cached_input_tokens", "output_tokens", "cost_usd"):
        before, after = baseline["usage"].get(field), current["usage"].get(field)
        usage[field] = {"baseline": before, "current": after,
                        "delta": after - before if before is not None and after is not None else None}
    paths = ("normal", "sca", "limited")
    executions = {}
    for name in paths:
        before, after = baseline[name]["report"], current[name]["report"]
        executions[name] = {
            "baseline_stop": before["stop_reason"], "current_stop": after["stop_reason"],
            "baseline_latency_ms": before["usage"]["latency_ms"],
            "current_latency_ms": after["usage"]["latency_ms"],
            "baseline_tools": [e["tool"] for e in before["trace"] if e["kind"] == "tool"],
            "current_tools": [e["tool"] for e in after["trace"] if e["kind"] == "tool"],
        }
    unknown = [k for k, v in conditions.items() if v["match"] is None]
    mismatched = [k for k, v in conditions.items() if v["match"] is False]
    return {"baseline_run_id": baseline["run_id"], "current_run_id": current["run_id"],
            "conditions": conditions, "unknown_conditions": unknown,
            "mismatched_conditions": mismatched, "same_conditions": not unknown and not mismatched,
            "case_changes": cases, "usage": usage, "executions": executions,
            "note": "같은 조건 여부를 먼저 확인한다. 반복 한 번의 지연 차이로 성능 향상을 단정하지 않는다."}


def main() -> None:
    parser = argparse.ArgumentParser(description="사전 시연 JSON과 새 시연 JSON 비교 (API 호출 없음)")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = compare(json.loads(args.baseline.read_text(encoding="utf-8")),
                     json.loads(args.current.read_text(encoding="utf-8")))
    encoded = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(encoded + "\n")
    print(encoded)


if __name__ == "__main__":
    main()
