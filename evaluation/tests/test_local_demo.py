"""로컬 재실행에서 조건 불일치와 유료 호출 전 사전 검증을 점검한다."""
import ast
import json
from copy import deepcopy
from pathlib import Path

import pytest

from demo.compare import compare
from demo.record import MAX_MODEL_CALLS, check_spend, main

ROOT = Path(__file__).resolve().parents[2]


def saved_report() -> dict:
    # 비교기 단위 테스트 자료이며 실제 사전 시연 측정값이 아니다.
    execution = {"report": {"stop_reason": "COMPLETED", "usage": {"latency_ms": 10},
                            "trace": [{"kind": "tool", "tool": "semgrep.scan"}]}}
    return {
        "run_id": "unit-test-only", "source_commit": "test-code", "source_dirty": False,
        "models": {"plan": "test-plan", "review": "test-review"},
        "public_source_commit": "test-source", "rules_sha256": "test-rules",
        "input_hashes": {"Example.java": "test-hash"},
        "applied_model_prices": {"test-review": {"input": 1, "cached": 0, "output": 1}},
        "case_results": [{"case_id": "test-case", "scope_cwe": "CWE-89",
                          "expected_vulnerability_exists": True, "predicted": True, "label": "TP"}],
        "usage": {"model_calls": 1, "input_tokens": 10, "cached_input_tokens": 0,
                  "output_tokens": 5, "cost_usd": 0.001},
        "normal": execution, "sca": execution, "limited": execution,
    }


def test_comparison_preserves_changed_results_and_conditions() -> None:
    baseline = saved_report()
    current = deepcopy(baseline)
    current["models"]["review"] = "different-model"
    current["case_results"][0].update(predicted=False, label="FN")
    current["usage"]["cost_usd"] = None
    result = compare(baseline, current)
    assert not result["same_conditions"]
    assert "models" in result["mismatched_conditions"]
    assert result["case_changes"][0]["changed"]
    assert result["usage"]["cost_usd"]["delta"] is None
    assert baseline["case_results"][0]["label"] == "TP"


def test_missing_provenance_is_unknown_and_dirty_tree_is_mismatch() -> None:
    baseline = saved_report()
    current = deepcopy(baseline)
    current["source_commit"] = None
    current["source_dirty"] = True
    result = compare(baseline, current)
    assert not result["same_conditions"]
    assert "source_commit" in result["unknown_conditions"]
    assert "working_tree_clean" in result["mismatched_conditions"]


def test_final_agent_demo_fits_snapshot_budget_and_stops_before_extra_call(monkeypatch) -> None:
    rates = json.loads((ROOT / "demo/pricing.json").read_text(encoding="utf-8"))["models"]
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    monkeypatch.setenv("LLM_PRICES_JSON", json.dumps(rates))
    check_spend([], MAX_MODEL_CALLS)
    with pytest.raises(RuntimeError, match="DEMO_CALL_LIMIT"):
        check_spend([{"usage": {"model_calls": MAX_MODEL_CALLS, "cost_usd": 0}}], 1)


def test_regression_mismatch_stops_before_server_or_paid_demo(tmp_path, monkeypatch) -> None:
    folder = tmp_path / "evaluation/results"
    folder.mkdir(parents=True)
    (folder / "demo-regression.json").write_text(json.dumps({
        "pipeline": "agent", "counts": {"PASS": 60, "FAIL": 0, "NOT_READY": 0, "ERROR": 0},
        "rules_sha256": "old-rules", "source_commit": "old-code",
        "tasks": [{"domain": "HARNESS" if i < 10 else "GUARDRAIL", "status": "PASS"}
                  for i in range(20)],
    }), encoding="utf-8")
    monkeypatch.setattr("demo.record.ROOT", tmp_path)
    monkeypatch.setattr("demo.record.sha", lambda path: "new-rules")
    monkeypatch.setattr("demo.record.local_source_state", lambda: ("new-code", False))

    def no_start(*args, **kwargs):
        raise AssertionError("준비 검사 실패 뒤 서버/유료 처리를 시작해서는 안 됨")

    monkeypatch.setattr("demo.record.subprocess.Popen", no_start)
    with pytest.raises(RuntimeError, match="REGRESSION_SOURCE_MISMATCH"):
        main()


def test_distributed_notebook_has_no_outputs_and_paid_run_is_opt_in() -> None:
    notebook = json.loads((ROOT / "notebooks/local_demo.ipynb").read_text(encoding="utf-8"))
    code = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    for cell in code:
        assert cell["execution_count"] is None and cell["outputs"] == []
        ast.parse(cell["source"])
    namespace = {}
    assignments = [node for cell in code for node in ast.parse(cell["source"]).body
                   if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "RUN_PAID_DEMO"
                           for target in node.targets)]
    assert len(assignments) == 1
    exec(compile(ast.Module(body=assignments, type_ignores=[]), "<notebook-default>", "exec"), namespace)
    assert namespace["RUN_PAID_DEMO"] is False
