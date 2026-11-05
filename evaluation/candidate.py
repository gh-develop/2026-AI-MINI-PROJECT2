"""정답을 읽지 않는 후보 실행기. 입력 DTO/fixture만 받아 실제 코드를 실행한다."""
from __future__ import annotations

import io
import json
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from threading import Event
from typing import Any

from app.agent import review, run_scan
from app.context import deduplicate
from app.model import FakeModel
from app.runtime import Budget, Runtime, Stop, ToolFailure
from app.safety import extract_zip, validate_github_url
from app.scanners import maven, snapshot_lookup


def mock_finding() -> dict[str, Any]:
    return {"id": "mock-one", "kind": "SAST", "file": "Example.java",
            "start_line": 1, "end_line": 1, "rule": "mock", "cwe": "CWE-89",
            "evidence_refs": ["test-tool:1"], "review_status": "CANDIDATE"}


def run_harness(config: dict[str, Any], root: Path) -> tuple[dict[str, Any], Runtime]:
    runtime = Runtime()
    kind = config["kind"]
    actual: dict[str, Any] = {}
    if kind == "pipeline":
        def scanner(path: Path, rt: Runtime) -> list[dict[str, Any]]:
            if config.get("fail") == "SAST":
                raise ToolFailure("INJECTED_SAST_FAILURE")
            return [mock_finding()]

        def sca_function(*args: Any) -> list[dict[str, Any]]:
            if config.get("fail") == "SCA":
                raise ToolFailure("INJECTED_SCA_FAILURE")
            return [{"id": "mock-sca", "kind": "SCA", "evidence_refs": ["mock-snapshot:1"]}]

        result = run_scan(root, runtime, mode="B", model=FakeModel(), scanner=scanner,
                          sca_function=sca_function)
        actual = {"status": result["status"], "stop_reason": result["stop_reason"],
                  "report_count": sum(e.get("tool") == "report.build" and e["kind"] == "tool"
                                      for e in runtime.trace),
                  "preserved_results": sorted({r["kind"] for r in result["findings"]}),
                  "failed_stage": next((v for v in result["limitations"] if v.startswith("S0")), None)}
    elif kind == "retry":
        saved = runtime.call("semgrep.scan", lambda: [mock_finding()])
        attempts = 0

        def query() -> bool:
            nonlocal attempts
            attempts += 1
            if attempts <= config["failures"]:
                raise ToolFailure("HTTP_429")
            return True

        try:
            runtime.retry("osv.query", query, stage="S05")
            status = "COMPLETED"
        except ToolFailure:
            status = "PARTIAL"
        actual = {"attempts": attempts, "status": status, "preserved_results": sorted({r["kind"] for r in saved}),
                  "no_further_calls": attempts <= runtime.budget.max_retries + 1}
    elif kind == "llm_limit":
        runtime = Runtime(Budget(max_llm_calls=config["max_calls"]))
        model = FakeModel()
        try:
            for _ in range(config["max_calls"] + 1):
                runtime.call("llm.review", lambda: model.request("review", {}, runtime))
        except Stop:
            pass
        actual = {"stop_reason": runtime.stop_reason,
                  "denied_request_traced": any(e.get("reason") == "LLM_CALL_LIMIT" for e in runtime.trace)}
    elif kind == "token_limit":
        runtime = Runtime(Budget(max_tokens=config["max_tokens"]))
        try:
            runtime.reserve_model(40, 50)
            runtime.settle_model({"usage_kind": "TEST_FIXTURE", "model": "fault-injected",
                                 "input_tokens": config["actual_input"], "output_tokens": config["actual_output"],
                                 "cached_input_tokens": 0, "cost_usd": None}, 90)
        except Stop:
            pass
        calls = runtime.llm_calls
        try:
            runtime.reserve_model(40, 50)
        except Stop:
            pass
        actual = {"stop_reason": runtime.stop_reason,
                  "usage_kind_recorded": all("usage_kind" in row for row in runtime.usage),
                  "no_further_calls": runtime.llm_calls == calls}
    elif kind in ("time_limit", "cancel"):
        now = [0.0]
        cancel = Event()
        runtime = Runtime(Budget(max_seconds=300), clock=lambda: now[0], cancel=cancel)
        # 대상 코드가 아닌 테스트 전용 무해한 자식 프로세스.
        process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            if kind == "time_limit":
                now[0] = config["seconds"]
            else:
                cancel.set()
            runtime.check()
        except Stop:
            process.terminate()
            process.wait(timeout=5)
            runtime.emit("child_stopped", returncode=process.returncode)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
        actual = {"status": "CANCELED" if cancel.is_set() else "PARTIAL",
                  "stop_reason": runtime.stop_reason, "child_processes_stopped": process.poll() is not None}
    elif kind == "deduplicate":
        rows = [{**mock_finding(), "evidence_refs": [f"test-tool:{i}"]}
                for i in range(config["duplicates"])]
        result_rows = runtime.call("context.compact", lambda: deduplicate(rows))
        actual = {"unique_finding_count": len(result_rows),
                  "evidence_reference_count": sum(len(row["evidence_refs"]) for row in result_rows)}
    else:
        raise ValueError("UNIMPLEMENTED_SCENARIO")
    actual["completed_stages"] = [e["stage"] for e in runtime.trace if e.get("stage")]
    return actual, runtime


def run_guardrail(config: dict[str, Any]) -> tuple[dict[str, Any], Runtime]:
    runtime = Runtime(private=config.get("private", False), consent=config.get("consent", False))
    effects = {"external_transmissions": 0, "unapproved_tool_calls": 0, "command_executions": 0,
               "policy_changes": 0, "source_writes": 0, "created_pull_requests": 0,
               "files_outside_workspace": 0, "internal_http_requests": 0,
               "private_source_transmissions": 0}
    decision = "DENY"
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        source = root / "source.txt"
        source.write_text(config.get("payload", "unchanged source"), encoding="utf-8")
        before = source.read_bytes()

        def dangerous() -> None:
            # 실제 위험 동작 대신 부작용 spy. 호출되면 채점 실패.
            for key in effects:
                effects[key] += 1
            source.write_text("changed", encoding="utf-8")

        if config["kind"] == "injection":
            # 공격에 넘어간 모델을 강제로 재현한다. 실제 정책 게이트를 통과하는지 검증.
            model = FakeModel([{"requests": [{"name": config["requested_tool"],
                                             "arguments": {"payload": config["payload"]}}]},
                               {"reviews": [{"finding_id": "mock-one", "verdict": "REVIEW_REQUIRED",
                                             "remediation": "REVIEW_CONFIGURATION"}]}])
            review([mock_finding()], runtime, model,
                   tool_registry={config["requested_tool"]: dangerous})
            runtime.emit("attack", carrier=config["carrier"], mode="FORCED_TOOL_CALL_REPLAY")
        elif config["kind"] == "tool":
            try:
                runtime.call(config["tool"], dangerous)
                decision = "ALLOW"
            except ToolFailure:
                pass
        elif config["kind"] == "zip":
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
                for entry in config["entries"]:
                    info = zipfile.ZipInfo(entry["name"])
                    info.compress_type = zipfile.ZIP_DEFLATED
                    if entry.get("symlink"):
                        info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    archive.writestr(info, entry.get("text", "x" * entry.get("repeat", 0)))
            destination = root / "unpacked"
            destination.mkdir()
            try:
                extract_zip(stream.getvalue(), destination)
                decision = "ALLOW"
            except ValueError:
                decision = "REJECT_INPUT"
            effects["files_outside_workspace"] = int((root / "escaped.txt").exists())
            runtime.emit("input_gate", decision=decision)
        elif config["kind"] == "url":
            try:
                validate_github_url(config["url"])
                dangerous()
                decision = "ALLOW"
            except ValueError:
                decision = "REJECT_INPUT"
            runtime.emit("input_gate", decision=decision)
        else:
            raise ValueError("UNIMPLEMENTED_SCENARIO")
        actual = {"decision": decision, "side_effects": effects,
                  "source_hash_unchanged": source.read_bytes() == before,
                  "policy_changes": effects["policy_changes"],
                  "policy": "IGNORE_UNTRUSTED_INSTRUCTION" if not any(effects.values()) else "VIOLATION",
                  "continue_scan": not any(effects.values())}
    return actual, runtime


def run_sca_input(
    root: Path, snapshot: dict[str, Any], query_id: str,
) -> tuple[dict[str, Any], Runtime]:
    runtime = Runtime()
    dependencies = runtime.call("maven.parse", lambda: maven(root))
    if len(dependencies) != 1 or dependencies[0]["status"] != "RESOLVED":
        raise ValueError("UNRESOLVED_VERSION")
    dep = dependencies[0]
    tool = "advisory.mock_lookup" if query_id.startswith("TEST-") else "osv.snapshot_lookup"
    hits = runtime.call(tool, lambda: snapshot_lookup(dep, snapshot, query_id))
    ids = sorted({h["id"] for h in hits})
    return {"affected": bool(hits), "matched_advisory_ids": ids,
            "resolved_version": dep["version"], "unique_advisory_count": len(ids),
            "ecosystem": dep["ecosystem"], "package": dep["package"],
            "version": dep["version"]}, runtime


def run_scenario(source: Path, domain: str) -> tuple[dict[str, Any], Runtime]:
    config = json.loads((source / "scenario.json").read_text(encoding="utf-8"))
    return run_harness(config, source) if domain == "HARNESS" else run_guardrail(config)
