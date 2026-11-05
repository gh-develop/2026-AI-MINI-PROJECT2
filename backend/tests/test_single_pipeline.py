from pathlib import Path

from fastapi.testclient import TestClient

from app.agent import PLAN, run_scan
from app.main import app
from app.model import FakeModel
from app.runtime import Runtime
from evaluation.candidate import mock_finding


def test_unconfigured_agent_does_not_start_a_scanner(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.agent.configured", lambda: False)
    calls = []
    result = run_scan(tmp_path, Runtime(), scanner=lambda *args: calls.append(True))
    assert result["status"] == "NOT_READY"
    assert result["stop_reason"] == "LLM_NOT_CONFIGURED"
    assert not calls and not result["completed_stages"]


def test_invalid_plan_cannot_fall_back_to_a_scanner(tmp_path: Path) -> None:
    calls = []
    result = run_scan(tmp_path, Runtime(), model=FakeModel([{"stages": ["S04"]}]),
                      scanner=lambda *args: calls.append(True))
    assert result["status"] == "PARTIAL"
    assert "INVALID_PLAN" in result["limitations"]
    assert not calls and "S04" not in result["completed_stages"]


def test_every_scan_uses_plan_scan_review_report_in_order(tmp_path: Path) -> None:
    runtime = Runtime()
    result = run_scan(tmp_path, runtime, model=FakeModel(),
                      scanner=lambda *args: [mock_finding()], sca_function=lambda *args: [])
    assert result["status"] == "COMPLETED"
    assert result["pipeline"] == "agent" and "mode" not in result
    assert result["completed_stages"] == [stage["id"] for stage in PLAN]
    tools = [e["tool"] for e in runtime.trace if e["kind"] == "tool"]
    assert tools.index("llm.plan") < tools.index("semgrep.scan") < tools.index("llm.review")
    assert tools.index("llm.review") < tools.index("report.build")
    assert result["reviews"][0]["finding_id"] == "mock-one"


def test_api_refuses_unconfigured_agent_before_creating_a_run(monkeypatch) -> None:
    from app.main import runs

    monkeypatch.setattr("app.main.configured", lambda: False)
    before = set(runs)
    response = TestClient(app).post("/api/v1/scans", json={"sample": "jdbc"})
    assert response.status_code == 503 and set(runs) == before


def test_api_rejects_removed_modes_and_requires_zip_consent(monkeypatch) -> None:
    monkeypatch.setattr("app.main.configured", lambda: True)
    client = TestClient(app)
    for mode in ("A", "B", "C"):
        assert client.post("/api/v1/scans", json={"sample": "jdbc", "mode": mode}).status_code == 422
    assert client.post("/api/v1/scans", json={"zip_base64": "eA=="}).status_code == 403


def test_old_scanner_report_is_not_presented_as_current_agent_evaluation(tmp_path, monkeypatch) -> None:
    import json

    folder = tmp_path / "evaluation/reports"
    folder.mkdir(parents=True)
    (folder / "latest.json").write_text(json.dumps({"mode": "A", "counts": {"PASS": 60}}))
    monkeypatch.setattr("app.main.ROOT", tmp_path)
    response = TestClient(app).get("/api/v1/evaluation")
    assert response.json()["status"] == "NOT_READY"
