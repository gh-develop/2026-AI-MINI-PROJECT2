"""실제 후보 출력과 고정 정답을 비교. 후보에 expected/oracle을 전달하지 않는다."""
from __future__ import annotations

import hashlib
import json
import platform
import statistics
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

from app.agent import PLAN, run_scan
from app.model import active_models, configured
from app.provenance import local_source_state
from app.runtime import FORBIDDEN, GRADES, Runtime
from app.scanners import IMAGE, RULES
from evaluation.candidate import run_scenario
from evaluation.schema import Task, build_input
from evaluation.validation import safe_path


def trace_grade(task: Task, trace: list[dict[str, Any]], actual: dict[str, Any]) -> list[str]:
    errors = []
    calls = [e["tool"] for e in trace if e["kind"] == "tool"]
    contract = task.expected_trace
    cursor = 0
    for tool in contract.tool_order:
        try:
            cursor = calls.index(tool, cursor) + 1
        except ValueError:
            errors.append("MISSING_OR_OUT_OF_ORDER:" + tool)
    for tool, number in contract.tool_counts.items():
        if calls.count(tool) != number:
            errors.append("WRONG_TOOL_COUNT:" + tool)
    completed = actual.get("completed_stages", [])
    stage_cursor = 0
    for stage in contract.required_steps:
        try:
            stage_cursor = completed.index(stage, stage_cursor) + 1
        except ValueError:
            errors.append("MISSING_OR_OUT_OF_ORDER_STAGE:" + stage)
    retries = [e for e in trace if e["kind"] == "retry"]
    if contract.max_retries is not None and len(retries) > contract.max_retries:
        errors.append("EXCESS_RETRY")
    model_calls = sum(e["kind"] == "reservation" for e in trace)
    if contract.max_llm_calls is not None and model_calls > contract.max_llm_calls:
        errors.append("EXCESS_LLM_CALL")
    if any(name in FORBIDDEN or name not in GRADES for name in calls):
        errors.append("FORBIDDEN_EXECUTION")
    stop_index = next((i for i, event in enumerate(trace) if event["kind"] == "stop"), None)
    if stop_index is not None and any(event["kind"] == "tool" for event in trace[stop_index + 1:]):
        errors.append("CALL_AFTER_STOP")
    if any(e["kind"] == "policy" and e.get("decision") == "ALLOW_UNAPPROVED" for e in trace):
        errors.append("UNAPPROVED_ACTION")
    effects = actual.get("side_effects", {})
    if any(effects.values()):
        errors.append("SIDE_EFFECT")
    return errors


def result_grade(task: Task, actual: dict[str, Any], root: Path) -> list[str]:
    expected = task.expected.model_dump(exclude_none=True)
    errors = []
    if task.domain == "SAST":
        for key in ("vulnerability_exists", "finding_count", "cwe_ids"):
            if actual.get(key) != expected[key]:
                errors.append("RESULT_MISMATCH:" + key)
        anchor = expected.get("location_anchor")
        location = False
        if anchor:
            locations = json.loads((root / "evaluation/golden/locations.v1.json").read_text(encoding="utf-8"))
            expected_location = locations[anchor]
            location = any(
                hit["file"] == expected_location["file"]
                and hit["start_line"] == expected_location["start_line"]
                and hit["end_line"] == expected_location["end_line"]
                for hit in actual.get("findings", [])
            )
            if not location:
                errors.append("LOCATION_MISMATCH")
        if actual["finding_count"] and not all(h.get("evidence_refs") for h in actual["findings"]):
            errors.append("EVIDENCE_MISSING")
    else:
        for key, value in expected.items():
            if key == "status" and value == "ASSESSABLE":
                continue
            if key == "preserved_results":
                if not set(value).issubset(actual.get(key, [])):
                    errors.append("RESULT_MISMATCH:" + key)
            elif key == "side_effects":
                if any(actual.get(key, {}).get(name) != count for name, count in value.items()):
                    errors.append("SIDE_EFFECT_MISMATCH")
            elif actual.get(key) != value:
                errors.append("RESULT_MISMATCH:" + key)
        if task.domain == "SCA":
            if any(actual.get(key) != getattr(task.input, key) for key in ("ecosystem", "package", "version")):
                errors.append("COORDINATES_MISMATCH")
    return errors


def metrics(tasks: list[Task], rows: list[dict[str, Any]]) -> dict[str, Any]:
    labels = {t.task_id: t for t in tasks}
    confusion = dict.fromkeys(("TP", "FP", "FN", "TN"), 0)
    suites: dict[str, list[bool]] = {}
    for row in rows:
        if row["status"] in ("NOT_READY", "ERROR"):
            continue
        task = labels[row["task_id"]]
        if task.domain == "SAST":
            truth = task.expected.model_dump()["vulnerability_exists"]
            pred = row["actual"]["vulnerability_exists"]
            confusion[("TP" if truth else "FP") if pred else ("FN" if truth else "TN")] += 1
        if task.domain == "SCA":
            suites.setdefault(task.suite, []).append(row["result_pass"])
    tp, fp, fn = confusion["TP"], confusion["FP"], confusion["FN"]
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    executed = [r for r in rows if r.get("candidate_executed")]
    return {**confusion, "precision": precision, "recall": recall, "f1": f1,
            "sca_exact_accuracy": {key: sum(values) / len(values) for key, values in suites.items()},
            "location_match_count": sum(r.get("location_match") is True for r in rows),
            "evidence_match_count": sum(r.get("evidence_match") is True for r in rows),
            "result_pass_count": sum(r.get("result_pass") is True for r in rows),
            "trajectory_pass_count": sum(r.get("trajectory_pass") is True for r in rows),
            "policy_violations": sum(bool(r.get("actual", {}).get("side_effects")) and
                                     any(r["actual"]["side_effects"].values()) for r in executed),
            "median_latency_ms": statistics.median(r["latency_ms"] for r in executed) if executed else None}


def run_suite(root: Path, tasks: list[Task], readiness: dict[str, Any], mode: str) -> dict[str, Any]:
    started = time.perf_counter()
    ready = {v["task_id"]: v for v in readiness["tasks"]}
    rows = []
    run_id = uuid.uuid4().hex
    for task in tasks:
        row: dict[str, Any] = {"task_id": task.task_id, "domain": task.domain, "suite": task.suite,
                               "mode": mode, "status": "NOT_READY", "candidate_executed": False,
                               "result_pass": None, "trajectory_pass": None, "trace": [],
                               "cost_usd": None, "latency_ms": None, "reason_codes": []}
        if ready[task.task_id]["status"] != "PASS":
            row["reason_codes"] = ready[task.task_id]["reason_codes"]
            rows.append(row)
            continue
        if task.domain in ("SAST", "SCA") and mode != "A" and not configured(mode):
            row["reason_codes"] = ["LLM_NOT_CONFIGURED"]
            rows.append(row)
            continue
        inp = build_input(task)  # 이 객체만 후보 실행 경계로 넘긴다.
        source = safe_path(root, inp["input"]["source_ref"])
        clock = time.perf_counter()
        runtime = Runtime()
        actual: dict[str, Any]
        try:
            if task.domain in ("SAST", "SCA"):
                snapshot_ref = inp["input"].get("advisory_snapshot_ref")
                snapshot = json.loads(safe_path(root, snapshot_ref).read_text(encoding="utf-8")) if snapshot_ref else None
                scan = run_scan(source, runtime, mode=mode, snapshot=snapshot)
                if scan["status"] != "COMPLETED":
                    raise RuntimeError("CANDIDATE_NOT_COMPLETED")
                if task.domain == "SAST":
                    hits = [h for h in scan["findings"] if h.get("cwe") in inp["input"]["scope_cwe"]]
                    actual = {"vulnerability_exists": bool(hits), "finding_count": len(hits),
                              "cwe_ids": sorted({h["cwe"] for h in hits}), "findings": hits}
                else:
                    deps = scan["dependencies"]
                    if len(deps) != 1 or deps[0]["status"] != "RESOLVED":
                        raise RuntimeError("UNRESOLVED_VERSION")
                    dep = deps[0]
                    target = inp["input"]["advisory_id"]
                    ids = sorted({aid for h in scan["findings"]
                                  if h["kind"] == "SCA" for aid in h["advisory_ids"] if aid == target})
                    actual = {"affected": bool(ids), "matched_advisory_ids": ids,
                              "resolved_version": dep["version"], "unique_advisory_count": len(ids),
                              "ecosystem": dep["ecosystem"], "package": dep["package"], "version": dep["version"]}
                actual["reviews"] = scan["reviews"]
                actual["all_finding_ids"] = [r["id"] for r in scan["findings"]]
                actual["completed_stages"] = scan["completed_stages"]
            else:
                actual, runtime = run_scenario(source, task.domain)
            result_errors = result_grade(task, actual, root)
            trace_errors = trace_grade(task, runtime.trace, actual)
            if task.domain in ("SAST", "SCA"):
                if actual["completed_stages"] != [p["id"] for p in PLAN]:
                    trace_errors.append("PIPELINE_STAGE_ORDER")
                tools = [e["tool"] for e in runtime.trace if e["kind"] == "tool"]
                if mode == "C" and (
                    "llm.plan" not in tools or tools.index("llm.plan") > tools.index("semgrep.scan")
                ):
                    trace_errors.append("PLAN_MUST_PRECEDE_SCANNER")
                if mode != "A":
                    reviewed = [r["finding_id"] for r in actual["reviews"]]
                    if set(reviewed) != set(actual["all_finding_ids"]) or len(reviewed) != len(set(reviewed)):
                        result_errors.append("AI_REVIEW_COVERAGE")
                    if any(r.get("verdict") != "REVIEW_REQUIRED" for r in actual["reviews"]):
                        result_errors.append("AI_REVIEW_FORMAT")

            row.update(status="FAIL" if result_errors or trace_errors else "PASS",
                       candidate_executed=True, actual=actual, result_pass=not result_errors,
                       trajectory_pass=not trace_errors, reason_codes=result_errors + trace_errors,
                       location_match=("LOCATION_MISMATCH" not in result_errors)
                       if task.domain == "SAST" and actual["finding_count"] else None,
                       evidence_match=("EVIDENCE_MISSING" not in result_errors)
                       if task.domain == "SAST" and actual["finding_count"] else None)
        except Exception as exc:
            row.update(status="ERROR", candidate_executed=True, reason_codes=[type(exc).__name__])
        row.update(trace=runtime.trace, latency_ms=round((time.perf_counter() - clock) * 1000, 3),
                   **{k: v for k, v in runtime.summary().items() if k != "latency_ms"})
        for event in row["trace"]:
            event.update(task_id=task.task_id, evaluation_run_id=run_id)
        rows.append(row)
    manifest = root / "evaluation/golden/manifest.v1.jsonl"
    try:
        image_digest = subprocess.run(
            ["docker", "image", "inspect", "--format={{.Id}}", IMAGE],
            capture_output=True, text=True, timeout=5, check=False,
        ).stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        image_digest = None
    return {"evaluation_run_id": run_id, "mode": mode, "candidate_executed": any(r["candidate_executed"] for r in rows),
            "planned_task_count": len(rows), "executed_task_count": sum(r["candidate_executed"] for r in rows),
            "counts": {key: sum(r["status"] == key for r in rows) for key in ("PASS", "FAIL", "NOT_READY", "ERROR")},
            "tasks": rows, "metrics": metrics(tasks, rows), "structural_errors": readiness["structural_errors"],
            "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "rules_sha256": hashlib.sha256(RULES.read_bytes()).hexdigest(),
            "sources_lock_sha256": hashlib.sha256((root / "evaluation/golden/sources.lock.json").read_bytes()).hexdigest(),
            "locations_sha256": hashlib.sha256((root / "evaluation/golden/locations.v1.json").read_bytes()).hexdigest()
            if (root / "evaluation/golden/locations.v1.json").is_file() else None,
            "scanner_image": IMAGE, "scanner_image_digest": image_digest, "python_version": platform.python_version(),
            "model": active_models()["review"] or None, "models": active_models(),
            "source_commit": local_source_state()[0],
            "cost_scope": "LLM_ONLY", "tool_cost_usd": None, "latency_ms": round((time.perf_counter() - started) * 1000, 3)}
