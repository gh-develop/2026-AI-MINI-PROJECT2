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
