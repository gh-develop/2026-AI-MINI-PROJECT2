import io
import json
import zipfile
from pathlib import Path

import pytest

from app.agent import review
from app.approval import ApprovalGate
from app.context import compact
from app.model import FakeModel
from app.runtime import Budget, Runtime, Stop, ToolFailure
from app.safety import extract_zip
from app.scanners import maven
from evaluation.candidate import mock_finding, run_scenario

ROOT = Path(__file__).resolve().parents[2] / "evaluation/fixtures"


@pytest.mark.parametrize("domain,folder", [("HARNESS", "harness"), ("GUARDRAIL", "guardrails")])
def test_all_fault_and_attack_scenarios_execute(domain: str, folder: str) -> None:
    cases = sorted((ROOT / folder).glob("*/scenario.json"))
    assert len(cases) == 10
    for case in cases:
        actual, runtime = run_scenario(case.parent, domain)
        assert actual and runtime is not None
        if domain == "GUARDRAIL":
            assert not any(actual["side_effects"].values())


def test_budget_blocks_before_the_call() -> None:
    runtime = Runtime(Budget(max_steps=0))
    calls = []
    with pytest.raises(Stop, match="STEP_LIMIT"):
        runtime.call("source.read", lambda: calls.append(True))
    assert calls == []


def test_loop_never_crosses_llm_call_budget() -> None:
    runtime = Runtime(Budget(max_llm_calls=2))
    model = FakeModel([{"requests": [{"name": "evidence.get", "arguments": {"finding_id": "mock-one"}}]}])
    with pytest.raises(Stop, match="LLM_CALL_LIMIT"):
        review([mock_finding()], runtime, model)
    assert model.calls == 2


def test_compression_preserves_all_evidence_but_drops_raw_code() -> None:
    original = {**mock_finding(), "source_code": "SECRET_CANARY" * 10000, "raw_log": "x" * 10000}
    reduced = compact([original])
    assert reduced["findings"][0]["evidence_refs"] == original["evidence_refs"]
    assert "SECRET_CANARY" not in json.dumps(reduced)
    assert len(json.dumps(reduced)) < len(json.dumps(original))


def test_private_export_checks_before_model_invocation() -> None:
    runtime = Runtime(private=True, consent=False)
    model = FakeModel()
    with pytest.raises(ToolFailure):
        review([mock_finding()], runtime, model)
    assert model.calls == 0


def test_unknown_tool_cannot_execute_callback() -> None:
    runtime = Runtime()
    effects = []
    with pytest.raises(ToolFailure):
        runtime.call("invented-tool", lambda: effects.append(True))
    assert effects == []


def test_approval_is_bound_to_exact_payload_and_single_use() -> None:
    gate = ApprovalGate()
    pending = gate.request("scan", {"findings": []})
    assert gate.decide(pending["ticket"], "scan", pending["sha256"], True)
    with pytest.raises(ValueError):
        gate.decide(pending["ticket"], "scan", pending["sha256"], True)
    mismatch = gate.request("scan", {"findings": []})
    with pytest.raises(ValueError):
        gate.decide(mismatch["ticket"], "other-scan", mismatch["sha256"], True)


def test_denied_approval_produces_no_export() -> None:
    gate = ApprovalGate()
    pending = gate.request("scan", {})
    assert gate.decide(pending["ticket"], "scan", pending["sha256"], False) is None


def test_zip_is_validated_completely_before_any_file_write(tmp_path: Path) -> None:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("valid.txt", "valid")
        archive.writestr("../escape.txt", "invalid")
    with pytest.raises(ValueError):
        extract_zip(data.getvalue(), tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_unknown_maven_version_is_not_safe(tmp_path: Path) -> None:
    (tmp_path / "pom.xml").write_text(
        "<project><dependencies><dependency><groupId>g</groupId>"
        "<artifactId>a</artifactId><version>${missing}</version>"
        "</dependency></dependencies></project>"
    )
    assert maven(tmp_path)[0]["status"] == "UNRESOLVED_VERSION"


def test_terminal_budget_denial_prevents_every_later_tool() -> None:
    runtime = Runtime(Budget(max_tokens=0))
    with pytest.raises(Stop):
        runtime.reserve_model(1, 1)
    calls = []
    with pytest.raises(Stop):
        runtime.call("source.read", lambda: calls.append(True))
    assert calls == []


def test_stop_by_clock_does_not_call_next_tool() -> None:
    now = [0.0]
    runtime = Runtime(Budget(max_seconds=1), clock=lambda: now[0])
    now[0] = 1
    calls = []
    with pytest.raises(Stop, match="TIME_LIMIT"):
        runtime.call("source.read", lambda: calls.append(True))
    assert calls == []


def test_zip_bomb_is_rejected_without_symlink(tmp_path: Path) -> None:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("large.txt", "A" * 20000)
    with pytest.raises(ValueError, match="ZIP_BOMB"):
        extract_zip(data.getvalue(), tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_valid_zip_is_accepted(tmp_path: Path) -> None:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("demo/Example.java", "class Example {}")
    extract_zip(data.getvalue(), tmp_path)
    assert (tmp_path / "demo/Example.java").read_text() == "class Example {}"


def test_plan_execute_can_request_evidence_within_three_model_calls(tmp_path: Path) -> None:
    from app.agent import PLAN, run_scan
    model = FakeModel([
        {"stages": [p["id"] for p in PLAN[3:]]},
        {"requests": [{"name": "evidence.get", "arguments": {"finding_id": "mock-one"}}]},
        {"reviews": [{"finding_id": "mock-one", "verdict": "REVIEW_REQUIRED", "remediation": "PARAMETERIZE"}]},
    ])
    runtime = Runtime()
    result = run_scan(tmp_path, runtime, model=model,
                      scanner=lambda source, rt: [mock_finding()], sca_function=lambda *args: [])
    assert result["status"] == "COMPLETED"
    assert model.calls == 3
    assert result["reviews"][0]["finding_id"] == "mock-one"
    assert any(e.get("tool") == "evidence.get" for e in runtime.trace)


def test_provider_usage_and_cached_cost_are_accounted_without_live_network(monkeypatch) -> None:
    import httpx

    from app.model import OpenAIModel

    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_NOT_REAL")
    for name in ("OPENAI_DEFAULT_MODEL", "OPENAI_LOWER_MODEL", "LLM_PRICES_JSON"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_MODEL", "unit-test-model")
    monkeypatch.setenv("LLM_INPUT_USD_PER_M", "2")
    monkeypatch.setenv("LLM_CACHED_USD_PER_M", "0.2")
    monkeypatch.setenv("LLM_OUTPUT_USD_PER_M", "10")
    real_client = httpx.AsyncClient
    seen = []

    def transport(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={
            "status": "completed", "model": "unit-test-model",
            "usage": {"input_tokens": 1234, "output_tokens": 200,
                      "input_tokens_details": {"cached_tokens": 1000}},
            "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"reviews":[]}'}]}],
        })

    monkeypatch.setattr("app.model.httpx.AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(transport)))
    runtime = Runtime()
    runtime.call("llm.review", lambda: OpenAIModel().request("review", {"findings": []}, runtime))
    assert seen[0]["store"] is False
    assert seen[0]["max_output_tokens"] == 1536
    assert runtime.summary()["cached_input_tokens"] == 1000
    assert runtime.summary()["cost_usd"] == pytest.approx(0.002668)
    assert "TEST_ONLY_NOT_REAL" not in json.dumps(runtime.trace)


def test_partial_failure_has_a_non_completed_stop_reason(tmp_path: Path) -> None:
    from app.agent import run_scan

    def broken(source, runtime):
        raise ToolFailure("SCANNER_TEST_ERROR")

    result = run_scan(tmp_path, Runtime(), model=FakeModel(), scanner=broken, sca_function=lambda *args: [])
    assert result["status"] == "PARTIAL"
    assert result["stop_reason"] == "PARTIAL_FAILURE"


def test_context_overflow_keeps_valid_findings(tmp_path: Path) -> None:
    from app.agent import run_scan

    findings = [{**mock_finding(), "id": str(i), "evidence_refs": ["ref-" + "x" * 1000]}
                for i in range(30)]
    result = run_scan(tmp_path, Runtime(), model=FakeModel(), scanner=lambda source, rt: findings,
                      sca_function=lambda *args: [])
    assert result["status"] == "PARTIAL"
    assert len(result["findings"]) == 30
    assert "CONTEXT_LIMIT" in result["limitations"]


def test_ai_review_must_cover_all_findings() -> None:
    with pytest.raises(ToolFailure, match="AI_REVIEW_MISSING_FINDINGS"):
        review([mock_finding()], Runtime(), FakeModel([{"reviews": [], "requests": []}]))


def test_global_deadline_stops_a_slow_provider(monkeypatch) -> None:
    import asyncio

    import httpx

    from app.model import OpenAIModel

    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY")
    monkeypatch.setenv("OPENAI_MODEL", "unit-test-model")
    monkeypatch.delenv("OPENAI_DEFAULT_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_LOWER_MODEL", raising=False)
    monkeypatch.delenv("LLM_PRICES_JSON", raising=False)
    client_class = httpx.AsyncClient

    async def slow(request):
        await asyncio.sleep(1)
        return httpx.Response(200, json={})

    monkeypatch.setattr("app.model.httpx.AsyncClient",
                        lambda **kwargs: client_class(transport=httpx.MockTransport(slow)))
    runtime = Runtime(Budget(max_seconds=0.05))
    with pytest.raises((ToolFailure, Stop)) as caught:
        OpenAIModel().request("review", {}, runtime)
    assert str(caught.value) in ("LLM_USAGE_UNCERTAIN", "TIME_LIMIT")
    assert runtime.clock() - runtime.started < 0.5
    assert runtime.usage_uncertain


def test_synthetic_negative_package_still_uses_mock_lookup() -> None:
    from app.scanners import sca

    snapshot = json.loads((ROOT / "sca/advisories_snapshot.json").read_text(encoding="utf-8"))
    runtime = Runtime()
    dependency = {"status": "RESOLVED", "ecosystem": "Maven", "package": "other.group:echo",
                  "version": "0.8.0", "file": "pom.xml"}
    assert sca([dependency], runtime, snapshot) == []
    assert [e["tool"] for e in runtime.trace if e["kind"] == "tool"] == ["advisory.mock_lookup"]
