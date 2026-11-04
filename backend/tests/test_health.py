from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_contract(monkeypatch) -> None:
    monkeypatch.setattr("app.main.image_available", lambda: False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["phase"] == 1
    assert response.json()["scanner_ready"] is False


def test_scan_requires_valid_input_and_no_target_write_api() -> None:
    assert client.post("/api/v1/scans", json={}).status_code == 422
    for path in ("/api/v1/uploads", "/api/v1/projects", "/api/v1/source/write", "/api/v1/pr"):
        assert client.post(path, json={}).status_code == 404


def test_health_does_not_expose_environment(monkeypatch) -> None:
    monkeypatch.setattr("app.main.image_available", lambda: False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-must-not-appear")
    assert "test-only-must-not-appear" not in client.get("/api/v1/health").text


def test_validation_error_does_not_echo_source() -> None:
    value = "SOURCE_CANARY_NOT_FOR_ERRORS"
    response = client.post("/api/v1/scans", json={"sample": value})
    assert response.status_code == 422
    assert value not in response.text


def test_cross_origin_mutation_is_rejected() -> None:
    response = client.post("/api/v1/scans", json={"sample": "jdbc"},
                           headers={"Origin": "https://attacker.invalid"})
    assert response.status_code == 403
