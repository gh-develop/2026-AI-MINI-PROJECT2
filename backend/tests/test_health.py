from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_contract() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok", "service": "VulnGuard AI", "phase": 0,
        "message": "기본 API가 실행 중입니다. 취약점 분석 기능은 아직 준비되지 않았습니다.",
        "scanner_ready": False, "llm_ready": False,
    }


def test_phase_zero_does_not_offer_scan_or_write_endpoints() -> None:
    for path in ("/api/v1/scans", "/api/v1/uploads", "/api/v1/projects"):
        assert client.post(path, json={}).status_code == 404


def test_health_does_not_expose_environment(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-must-not-appear")
    assert "test-only-must-not-appear" not in client.get("/api/v1/health").text
