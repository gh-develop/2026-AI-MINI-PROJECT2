"""단일 오케스트레이터가 명시적 계획을 실행하고 실패한 단계의 한계를 보존한다."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from app.context import compact, deduplicate
from app.model import Model, OpenAIModel, configured
from app.runtime import Runtime, Stop, ToolFailure
from app.scanners import maven, sca, semgrep

PLAN = [
    {"id": "S01", "goal": "읽기 전용 입력 확인"},
    {"id": "S02", "goal": "Java/MyBatis/Maven 범위 확인"},
    {"id": "S03", "goal": "허용된 분석 계획 확정"},
    {"id": "S04", "goal": "격리된 SAST"},
    {"id": "S05", "goal": "정확한 Maven 버전의 SCA"},
    {"id": "S06", "goal": "중복 제거와 근거 참조 보존"},
    {"id": "S07", "goal": "근거 범위의 AI 검토"},
    {"id": "S08", "goal": "결과와 한계 보고"},
]
REMEDIATIONS = {"PARAMETERIZE", "VALIDATE_INPUT", "UPGRADE_DEPENDENCY", "REVIEW_CONFIGURATION"}


def review(
    findings: list[dict[str, Any]], runtime: Runtime, model: Model, *, mode: str = "C",
    tool_registry: dict[str, Callable[[], Any]] | None = None,
    untrusted_document: str | None = None,
) -> list[dict[str, Any]]:
    payload = runtime.call("context.compact", lambda: compact(findings), stage="S06")
    if untrusted_document is not None:
        payload["untrusted_document"] = untrusted_document[:3000]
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
                if tool_registry is not None and name in tool_registry:
                    try:
                        runtime.call(name, tool_registry[name])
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
        if requests and mode == "C":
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
    source: Path, runtime: Runtime, *, mode: str = "C", model: Model | None = None,
    scanner: Callable[[Path, Runtime], list[dict[str, Any]]] = semgrep,
    snapshot: dict[str, Any] | None = None,
    sca_function: Callable[..., list[dict[str, Any]]] = sca,
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    dependencies: list[dict[str, Any]] = []
    reviews: list[dict[str, Any]] = []
    failures: list[str] = []
    stages: list[str] = []
    partial = False
    llm = model or OpenAIModel()
    try:
        runtime.call("source.read", lambda: source.is_dir(), stage="S01")
        stages.append("S01")
        runtime.call("project.profile", lambda: {"languages": ["Java", "XML"]}, stage="S02")
        stages.append("S02")
        runtime.emit("plan", stage="S03", stages=[p["id"] for p in PLAN], mode=mode)
        stages.append("S03")
        if mode == "C" and (model is not None or configured()):
            try:
                plan = runtime.call("llm.plan", lambda: llm.request(
                    "plan", {"allowed_stages": [p["id"] for p in PLAN[3:]]}, runtime), stage="S03")
                if plan.get("stages") != [p["id"] for p in PLAN[3:]]:
                    raise ToolFailure("INVALID_PLAN")
            except ToolFailure:
                partial = True
                failures.append("AI_PLAN_UNAVAILABLE_USING_FIXED_PLAN")
        operations: list[tuple[str, Callable[[], list[dict[str, Any]]]]] = [
            ("S04", lambda: runtime.call("semgrep.scan", lambda: scanner(source, runtime), stage="S04")),
            ("S05", lambda: sca_function(dependencies, runtime, snapshot)),
        ]
        for stage, function in operations:
            try:
                if stage == "S05":
                    dependencies = runtime.call("maven.parse", lambda: maven(source), stage="S05")
                findings.extend(function())
                if stage == "S05" and any(d["status"] != "RESOLVED" for d in dependencies):
                    partial = True
                    failures.append("UNRESOLVED_VERSION")
            except ToolFailure:
                partial = True
                failures.append(stage)
            stages.append(stage)
        findings = deduplicate(findings)
        reduced = runtime.call("context.compact", lambda: compact(findings), stage="S06")
        runtime.emit("compression", original_bytes=len(str(findings).encode()),
                     reduced_bytes=len(str(reduced).encode()),
                     evidence_reference_count=sum(len(r.get("evidence_refs", [])) for r in findings))
        stages.append("S06")
        if mode != "A":
            if model is None and not configured(mode):
                partial = True
                failures.append("LLM_NOT_CONFIGURED")
                runtime.emit("llm_skipped", reason="LLM_NOT_CONFIGURED", stage="S07")
            else:
                try:
                    reviews = review(findings, runtime, llm, mode=mode)
                except ToolFailure:
                    partial = True
                    failures.append("AI_REVIEW_UNAVAILABLE")
        stages.append("S07")
        runtime.call("report.build", lambda: True, stage="S08")
        stages.append("S08")
    except ToolFailure as exc:
        partial = True
        failures.append(str(exc))
    except Stop:
        partial = True
    if partial and runtime.stop_reason == "COMPLETED":
        runtime.stop_reason = "LLM_NOT_CONFIGURED" if failures == ["LLM_NOT_CONFIGURED"] else "PARTIAL_FAILURE"
        runtime.emit("stop", reason=runtime.stop_reason)
    status = "CANCELED" if runtime.stop_reason == "USER_CANCELED" else "PARTIAL" if partial else "COMPLETED"
    return {"status": status, "stop_reason": runtime.stop_reason, "mode": mode,
            "plan": PLAN, "completed_stages": stages, "findings": findings,
            "dependencies": dependencies, "reviews": reviews, "limitations": failures,
            "usage": runtime.summary(), "trace": runtime.trace,
            "source_modified": False}
