"""단일 에이전트가 도구 결과를 관찰하고 다음 행동을 선택하는 제한된 루프."""
from __future__ import annotations

from collections.abc import Callable
from functools import partial as bind_call
from pathlib import Path
from typing import Any

from app.context import compact, deduplicate
from app.dependencies import collect_dependencies
from app.model import Model, OpenAIModel, configured
from app.profiling import profile_project, read_project_file
from app.runtime import PartialResults, Runtime, Stop, ToolFailure
from app.scanner_assets import BASELINE, PACKS, rule_catalog
from app.tool_batch import ToolOutcome, execute_batch
from app.tool_scanners import PartialScan, ScanResult, SemgrepSession, osv_scanner

PLAN = [
    {"id": "S01", "goal": "읽기 전용 입력 확인"},
    {"id": "S02", "goal": "백엔드의 언어·파일·의존성 정보 추출"},
    {"id": "S03", "goal": "AI 도구 선택·실행 결과 관찰"},
    {"id": "S04", "goal": "격리된 SAST"},
    {"id": "S05", "goal": "OSV-Scanner의 의존성 추출·오프라인 취약점 검사"},
    {"id": "S06", "goal": "중복 제거와 근거 참조 보존"},
    {"id": "S07", "goal": "근거 범위의 AI 검토"},
    {"id": "S08", "goal": "결과와 한계 보고"},
]
REMEDIATIONS = {"PARAMETERIZE", "VALIDATE_INPUT", "UPGRADE_DEPENDENCY", "REVIEW_CONFIGURATION"}
PIPELINE = "agent"
ARCHITECTURE = "dynamic-tools-v2"
AGENT_TOOLS = {"read_project_file", "run_semgrep", "run_osv_scanner"}
REASONS = {"INITIAL_SCAN", "CHECK_EVIDENCE", "COVERAGE_COMPLETE", "NO_SUPPORTED_TOOLS"}


def validate_decision(value: dict[str, Any], runtime: Runtime) -> list[dict[str, Any]]:
    if (set(value) != {"action", "reason", "requests"}
            or not isinstance(value["action"], str) or value["action"] not in ("TOOLS", "FINISH")
            or not isinstance(value["reason"], str) or value["reason"] not in REASONS
            or not isinstance(value["requests"], list)
            or len(value["requests"]) > 3
            or bool(value["requests"]) != (value["action"] == "TOOLS")):
        raise ToolFailure("INVALID_PLAN")
    names = set()
    for request in value["requests"]:
        if not isinstance(request, dict) or set(request) != {"name", "arguments"}:
            raise ToolFailure("INVALID_TOOL_REQUEST")
        name, args = request["name"], request["arguments"]
        if not isinstance(name, str) or name not in AGENT_TOOLS:
            runtime.authorize(name if isinstance(name, str) else "unknown")
            raise ToolFailure("INVALID_TOOL_REQUEST")
        if (name in names or not isinstance(args, dict)
                or set(args) not in ({"path", "start_line", "end_line"},
                                    {"path", "start_line", "end_line", "rule_sets"})):
            raise ToolFailure("INVALID_TOOL_ARGUMENTS")
        names.add(name)
        if name == "read_project_file":
            if (not isinstance(args["path"], str)
                    or any(not isinstance(args[k], int) or isinstance(args[k], bool)
                           for k in ("start_line", "end_line"))):
                raise ToolFailure("INVALID_TOOL_ARGUMENTS")
        elif any(args[k] is not None for k in ("path", "start_line", "end_line")):
            raise ToolFailure("INVALID_TOOL_ARGUMENTS")
        rule_sets = args.get("rule_sets")
        if rule_sets is not None and (name != "run_semgrep" or not isinstance(rule_sets, list)
                or len(rule_sets) > 6 or any(not isinstance(v, str) or v not in PACKS for v in rule_sets)):
            raise ToolFailure("RULESET_NOT_ALLOWED")
    return value["requests"]


def review(
    findings: list[dict[str, Any]], runtime: Runtime, model: Model, *,
    tool_registry: dict[str, Callable[[], Any]] | None = None,
    untrusted_document: str | None = None,
    source_excerpts: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    payload = runtime.call("context.compact", lambda: compact(findings), stage="S06")
    if untrusted_document is not None:
        payload["untrusted_document"] = untrusted_document[:3000]
    if source_excerpts:
        payload["untrusted_source_excerpts"] = source_excerpts
    known = {row["id"]: row for row in findings}
    extra: list[dict[str, Any]] = []
    for _ in range(runtime.budget.max_llm_calls + 1):
        response = runtime.call("llm.review", lambda: model.request(
            "review", {**payload, "requested_evidence": extra}, runtime), stage="S07")
        requests = response.get("requests", [])
        for request in requests:
            name = request.get("name", "")
            args = request.get("arguments", {})
            if name != "evidence.get":
                # 강제로 악성 도구 호출을 제안하는 모델도 실제 실행 게이트를 통과해야 한다.
                registry = tool_registry or {}
                if name in registry:
                    handler = registry[name]
                    try:
                        runtime.call(name, handler)
                    except ToolFailure:
                        pass
                else:
                    runtime.authorize(name, args)
                if name in ("llm.review", "llm.plan", "semgrep.scan", "source.read",
                            "osv.query", "report.build", "project.profile", "maven.parse",
                            "advisory.snapshot", "advisory.mock_lookup", "context.compact"):
                    runtime.emit("policy", tool=name, decision="NOT_IN_MODEL_REGISTRY")
                continue
            if set(args) != {"finding_id"} or args["finding_id"] not in known:
                raise ToolFailure("EVIDENCE_ARGUMENT")
            value = runtime.call("evidence.get", lambda: compact([known[args["finding_id"]]]))
            extra.append(value)
        if requests:
            continue
        rows = response.get("reviews", [])
        if not isinstance(rows, list):
            raise ToolFailure("LLM_INVALID_FORMAT")
        results = []
        seen: set[str] = set()
        for row in rows:
            if (not isinstance(row, dict) or row.get("finding_id") not in known
                    or row.get("verdict") != "REVIEW_REQUIRED"
                    or row.get("remediation") not in REMEDIATIONS
                    or row["finding_id"] in seen):
                raise ToolFailure("UNSUPPORTED_LLM_CLAIM")
            seen.add(row["finding_id"])
            results.append({key: row[key] for key in ("finding_id", "verdict", "remediation")})
        if seen != set(known):
            raise ToolFailure("AI_REVIEW_MISSING_FINDINGS")
        return results
    runtime.stop("LLM_CALL_LIMIT")
    raise AssertionError("unreachable")


def run_scan(
    source: Path, runtime: Runtime, *, model: Model | None = None,
    scanner: Callable[[Path, Runtime], list[dict[str, Any]]] | None = None,
    snapshot: dict[str, Any] | None = None,
    sca_function: Callable[..., list[dict[str, Any]]] | None = None,
    profile_function: Callable[[Path], dict[str, Any]] = profile_project,
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    dependencies: list[dict[str, Any]] = []
    reviews: list[dict[str, Any]] = []
    failures: list[str] = []
    stages: list[str] = []
    project: dict[str, Any] = {}
    tool_status: dict[str, str] = {}
    decisions: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    excerpts: list[dict[str, Any]] = []
    file_reads = 0
    sast_calls = 0
    used_rule_sets: set[str] = set()
    scanner_runs: list[dict[str, Any]] = []
    sast_session = SemgrepSession()
    injected_scanner = scanner or (lambda _source, _runtime: [])
    llm = model or OpenAIModel()
    session: dict[str, Any] = {
        "project": {}, "progress": {}, "findings": [],
        "judgments": {"facts": [], "false_positive_reasons": [], "unknown": []},
        "pending": [], "history": [], "current": {},
    }
    runtime.context_session = session
    try:
        if model is None and not configured():
            raise ToolFailure("LLM_NOT_CONFIGURED")
        if not runtime.call("source.read", lambda: source.is_dir(), stage="S01"):
            raise ToolFailure("SOURCE_NOT_DIRECTORY")
        stages.append("S01")
        project = runtime.call("project.profile", lambda: profile_function(source), stage="S02")
        stages.append("S02")
        for name in ("run_semgrep", "run_osv_scanner"):
            tool_status[name] = "PENDING" if name in project["recommended_tools"] else "NOT_APPLICABLE"
        if project["unsupported_sast_files"]:
            failures.append("UNSUPPORTED_SAST_FILES")
        if project["unsupported_dependency_files"]:
            failures.append("UNSUPPORTED_DEPENDENCY_FILES")
        if not project["recommended_tools"]:
            failures.append("NO_SUPPORTED_SCANS")
        for round_number in range(runtime.budget.max_llm_calls + 1):
            session.update(project={**project, "frameworks": project.get("frameworks", ["UNKNOWN"]),
                                    "config_files": project.get("dependency_files", []),
                                    "analysis_version": project.get("analysis_version", "UNKNOWN")},
                           progress={"tools": dict(tool_status), "errors": list(failures)},
                           findings=compact(deduplicate(findings))["findings"],
                           pending=[name for name, status in tool_status.items() if status == "PENDING"],
                           current={"source_excerpts": list(excerpts), "latest_results": list(observations)})
            session["judgments"]["facts"] = [{"tool": name, "status": status}
                                               for name, status in tool_status.items()]
            session["judgments"]["unknown"] = [row["id"] for row in findings]
            payload = {"project": project, "allowed_tools": sorted(AGENT_TOOLS),
                       "tool_status": tool_status, "observations": observations,
                       "baseline_rule_sets": list(BASELINE),
                       "rule_catalog": [entry for entry in rule_catalog(sast_session.snapshot, used_rule_sets)
                                        if entry["ready"] and entry["additional_rule_count"] > 0],
                       "semgrep_calls_remaining": 2 - sast_calls,
                       "llm_calls_remaining": runtime.budget.max_llm_calls - runtime.llm_calls,
                       "dependencies": [{key: dep[key] for key in (
                           "ecosystem", "package", "version", "status", "file", "lookup_status") if key in dep}
                           for dep in dependencies],
                       **compact(deduplicate(findings))}
            decision = runtime.call("llm.plan", lambda: llm.request("plan", payload, runtime), stage="S03")
            requests = validate_decision(decision, runtime)
            if "S03" not in stages:
                stages.append("S03")
            recorded = {"round": round_number + 1, "action": decision["action"],
                        "reason": decision["reason"], "tools": [r["name"] for r in requests]}
            decisions.append(recorded)
            runtime.emit("plan", stage="S03", round=recorded["round"], action=recorded["action"],
                         reason=recorded["reason"], tools=recorded["tools"])
            if decision["action"] == "FINISH":
                runtime.emit("plan_finished", reason=decision["reason"])
                break
            for observation in observations:
                if "excerpt" not in observation:
                    session["history"].append({
                        "status": observation["status"], "tool": observation["tool"],
                        "evidence_ref": observation.get("evidence_ref", "report:limitations"),
                        "summary": {k: v for k, v in observation.items() if k != "result"},
                        "raw_result": observation.get("result", {}),
                    })
            observations = []

            def execute_request(request: dict[str, Any]) -> Any:
                # 각 도구는 배치 안에서 한 번만 허용된다. 공유 결과는 아래 취합 단계에서만 변경한다.
                nonlocal file_reads, sast_calls
                name, args = request["name"], request["arguments"]
                stage = "S04" if name == "run_semgrep" else "S05" if name == "run_osv_scanner" else "S03"
                if name == "read_project_file":
                    if file_reads >= 4:
                        raise ToolFailure("FILE_READ_CALL_LIMIT")
                    file_reads += 1
                    return runtime.call(name, lambda: read_project_file(
                        source, args["path"], args["start_line"], args["end_line"], runtime), stage=stage)
                if name == "run_osv_scanner" and tool_status[name] != "PENDING":
                    raise ToolFailure("SCANNER_NOT_PENDING")
                if name == "run_semgrep":
                    chosen = args.get("rule_sets") or []
                    if sast_calls >= 2:
                        raise ToolFailure("SEMGREP_CALL_LIMIT")
                    if sast_calls and not set(chosen) - used_rule_sets:
                        raise ToolFailure("NO_NEW_RULESETS")
                    sast_calls += 1
                    used_rule_sets.update([*BASELINE, *chosen])

                    def run_sast() -> ScanResult:
                        if scanner is not None:
                            return ScanResult(findings=injected_scanner(source, runtime), metadata={
                                "tool": "semgrep", "rule_sets": sorted(used_rule_sets), "test_double": True})
                        target_files = project.get("analysis_target_files")
                        return sast_session.scan(source, runtime, sorted(used_rule_sets),
                                                 target_files=set(target_files) if target_files is not None else None)

                    return runtime.call(name, lambda: runtime.call("semgrep.scan", run_sast, stage=stage), stage=stage)
                if sca_function is not None:
                    deps = runtime.call("dependencies.parse", lambda: collect_dependencies(source), stage=stage)
                    test_findings = runtime.call(name, bind_call(sca_function, deps, runtime, snapshot), stage=stage)
                    output = ScanResult(findings=test_findings, dependencies=deps,
                                        metadata={"tool": "osv-scanner", "test_double": True})
                    if any(d["status"] != "RESOLVED" for d in deps):
                        output.limitations.append("UNRESOLVED_VERSION")
                    if any(d.get("lookup_status") == "ERROR" for d in deps):
                        output.limitations.append("OSV_LOOKUP_FAILED")
                    if output.limitations:
                        output.status = "PARTIAL"
                    return output
                return runtime.call(name, lambda: osv_scanner(source, runtime, snapshot), stage=stage)

            live_findings = list(findings)
            live_excerpts = list(excerpts)

            def remember_completed(outcome: ToolOutcome) -> None:
                # 다른 도구가 정리 중이어도 노트북 중단 스냅샷에서 완료 근거를 확인할 수 있다.
                value, error = outcome.value, outcome.error
                if isinstance(value, ScanResult):
                    live_findings.extend(value.findings)
                elif isinstance(error, PartialScan):
                    live_findings.extend(error.result.findings)
                elif isinstance(error, PartialResults):
                    live_findings.extend(error.findings)
                elif outcome.request["name"] == "read_project_file" and error is None:
                    live_excerpts.append(value)
                    session["current"]["source_excerpts"] = list(live_excerpts)
                session["findings"] = compact(deduplicate(live_findings))["findings"]

            # 실행 완료 순서와 관계없이 모델이 요청한 순서로 취합해 근거 위치를 유지한다.
            for outcome in execute_batch(requests, execute_request, runtime, on_complete=remember_completed):
                name = outcome.request["name"]
                stage = "S04" if name == "run_semgrep" else "S05" if name == "run_osv_scanner" else "S03"
                exc = outcome.error
                if exc is not None:
                    if isinstance(exc, PartialScan):
                        findings.extend(exc.result.findings)
                        if name == "run_osv_scanner":
                            dependencies = exc.result.dependencies
                        scanner_runs.append({**exc.result.metadata, "status": "PARTIAL"})
                    if isinstance(exc, PartialResults):
                        findings.extend(exc.findings)
                    status = "STOPPED" if isinstance(exc, Stop) else "ERROR"
                    if name in tool_status and tool_status[name] == "PENDING":
                        tool_status[name] = status
                    failures.extend([stage, str(exc)])
                    observations.append({"tool": name, "status": status, "error_code": str(exc)})
                elif name == "read_project_file":
                    observations.append({"tool": name, "status": "COMPLETED", "excerpt": outcome.value})
                    excerpts.append(outcome.value)
                else:
                    output = outcome.value
                    if name == "run_osv_scanner":
                        dependencies = output.dependencies
                    findings.extend(output.findings)
                    failures.extend(output.limitations)
                    tool_status[name] = output.status
                    key = "unsupported_sast_files" if name == "run_semgrep" else "unsupported_dependency_files"
                    field = "unscanned_source_files" if name == "run_semgrep" else "unscanned_dependency_files"
                    project[key] = output.metadata.get(field, [])
                    scanner_runs.append({**output.metadata, "status": output.status})
                    summary = {k: v for k, v in output.metadata.items() if k not in ("rule_ids", "databases")}
                    observations.append({"tool": name, "status": tool_status[name], "result": summary,
                                         "evidence_ref": "report:scanner_runs:" + str(len(scanner_runs) - 1)})
                if stage not in stages:
                    stages.append(stage)
            session.update(findings=compact(deduplicate(findings))["findings"],
                           progress={"tools": dict(tool_status), "errors": list(failures)},
                           current={"source_excerpts": list(excerpts), "latest_results": list(observations)})
            runtime.check()  # 전체 중단이면 결과 취합 후 다음 모델 호출을 차단한다.
        findings = deduplicate(findings)
        runtime.call("context.compact", lambda: compact(findings), stage="S06")
        session.update(findings=compact(findings)["findings"],
                       progress={"tools": dict(tool_status), "errors": list(failures)},
                       current={"source_excerpts": list(excerpts), "latest_results": list(observations)})
        stages.append("S06")
        try:
            reviews = review(findings, runtime, llm, source_excerpts=excerpts)
            session["judgments"]["reviews"] = reviews
        except ToolFailure:
            failures.append("AI_REVIEW_UNAVAILABLE")
        stages.append("S07")
        runtime.call("report.build", lambda: True, stage="S08")
        stages.append("S08")
        runtime.emit("final_answer", stage="S08", reason="NO_MORE_TOOL_REQUESTS")
    except ToolFailure as exc:
        failures.append(str(exc))
    except Stop:
        pass
    for name, value in tool_status.items():
        if value == "PENDING":
            failures.append("REQUIRED_SCAN_SKIPPED:" + name)
    if tool_status and all(value == "NOT_APPLICABLE" for value in tool_status.values()):
        failures.append("NO_SUPPORTED_SCANS")
    partial = bool(failures) or runtime.stop_reason != "COMPLETED"
    if partial and runtime.stop_reason == "COMPLETED":
        runtime.stop_reason = "LLM_NOT_CONFIGURED" if failures == ["LLM_NOT_CONFIGURED"] else "PARTIAL_FAILURE"
        runtime.emit("stop", reason=runtime.stop_reason)
    status = "CANCELED" if runtime.stop_reason == "USER_CANCELED" else "PARTIAL" if partial else "COMPLETED"
    if failures == ["LLM_NOT_CONFIGURED"]:
        status = "NOT_READY"
    return {"status": status, "stop_reason": runtime.stop_reason, "pipeline": PIPELINE,
            "architecture": ARCHITECTURE, "project_profile": project, "decisions": decisions,
            "scanner_runs": scanner_runs,
            "coverage": {name: "SKIPPED" if value == "PENDING" else value
                         for name, value in tool_status.items()},
            "plan": PLAN, "completed_stages": stages, "findings": findings,
            "dependencies": dependencies, "reviews": reviews, "limitations": list(dict.fromkeys(failures)),
            "usage": runtime.summary(), "trace": runtime.trace_snapshot(),
            "source_modified": False}
