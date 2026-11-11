import base64
import io
import sqlite3
import time
import zipfile
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.projects import ProjectStore


def upload(path="src/Example.java", content="class Example {}"):
    # BytesIO는 구체 클래스다. IDE의 BinaryIO 스텁 상속 판정만 이 생성문에서 제외한다.
    # noinspection PyAbstractClass
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(path, content)
    return {"name": "My service", "filename": "service.zip",
            "zip_base64": base64.b64encode(buffer.getvalue()).decode()}


@pytest.fixture
def setup_store(tmp_path, monkeypatch):
    store = ProjectStore(tmp_path)
    monkeypatch.setattr(main, "project_store", lambda: store)
    main.runs.clear()
    yield store, TestClient(main.app)
    main.runs.clear()


def test_four_defaults_cannot_be_deleted_even_through_api(setup_store):
    store, client = setup_store
    projects = client.get("/api/v1/projects").json()
    assert {p["id"] for p in projects} == {"owasp", "jdbc", "jdbc-safe", "log4j"}
    assert all(p["is_default"] and p["latest_scan"] is None for p in projects)
    for project in projects:
        assert client.delete("/api/v1/projects/" + project["id"]).status_code == 403
    assert len(ProjectStore(store.path.parent).projects()) == 4


def test_default_jdbc_scan_accepts_same_origin_on_configured_web_port(setup_store, monkeypatch):
    store, _ = setup_store
    calls = []
    monkeypatch.setattr("app.main.configured", lambda: True)
    monkeypatch.setattr("app.main.Thread", lambda **kwargs: SimpleNamespace(start=lambda: calls.append(kwargs)))
    response = TestClient(main.app, base_url="http://127.0.0.1:8080").post(
        "/api/v1/scans", json={"project_id": "jdbc", "external_llm_consent": False},
        headers={"Origin": "http://127.0.0.1:8080"})
    assert response.status_code == 202
    assert response.json()["status"] == "RUNNING"
    assert len(calls) == 1 and calls[0]["target"] is main.worker
    assert store.scan(response.json()["scan_id"])["project_id"] == "jdbc"


def test_uploaded_source_survives_restart_and_is_read_only(setup_store, monkeypatch):
    store, client = setup_store
    result = client.post("/api/v1/projects", json=upload())
    assert result.status_code == 201
    project = result.json()
    assert project["is_default"] is False and "source" not in project
    monkeypatch.setattr(main, "project_store", lambda: ProjectStore(store.path.parent))
    path = "/api/v1/projects/" + project["id"]
    assert len(client.get("/api/v1/projects").json()) == 5
    assert client.get(path + "/files").json() == [{"path": "src/Example.java", "size": 16}]
    assert client.get(path + "/files", params={"path": "src/Example.java"}).json()["content"] == "class Example {}"
    for escape in ("../.env", "C:/Windows/win.ini", "/etc/passwd"):
        assert client.get(path + "/files", params={"path": escape}).status_code == 404
    assert client.put(path + "/files", json={"content": "changed"}).status_code in (404, 405)
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


def test_invalid_zip_never_creates_a_project(setup_store):
    store, client = setup_store
    invalid_base64 = upload()
    invalid_base64["zip_base64"] = "bad!"
    for body in (upload("../Example.java"), upload("README.md"), invalid_base64):
        assert client.post("/api/v1/projects", json=body).status_code == 422
    assert len(store.projects()) == 4


def test_project_scan_requires_consent_and_records_history_without_paid_calls(setup_store, monkeypatch):
    store, client = setup_store
    project = client.post("/api/v1/projects", json=upload()).json()
    monkeypatch.setattr("app.main.configured", lambda: True)
    calls = []

    def scan(source, runtime, **_kwargs):
        calls.append(source.joinpath("src/Example.java").read_text())
        return {"status": "COMPLETED", "pipeline": "agent", "findings": [], "trace": [],
                "usage": runtime.summary(), "limitations": [], "stop_reason": "COMPLETED"}

    monkeypatch.setattr("app.main.run_scan", scan)
    assert client.post("/api/v1/scans", json={"project_id": project["id"]}).status_code == 403
    scan_ids = []
    for _ in range(2):
        result = client.post("/api/v1/scans", json={"project_id": project["id"], "external_llm_consent": True})
        assert result.status_code == 202
        scan_id = result.json()["scan_id"]
        scan_ids.append(scan_id)
        saved = result.json()
        for _ in range(100):
            saved = client.get("/api/v1/scans/" + scan_id).json()
            if saved["status"] != "RUNNING":
                break
            time.sleep(.01)
        assert saved["status"] == "COMPLETED"
    assert calls == ["class Example {}", "class Example {}"]
    main.runs.clear()  # 이후 조회/내보내기는 메모리가 아닌 저장된 기록을 사용한다.
    path = "/api/v1/projects/" + project["id"]
    assert len(client.get("/api/v1/scans", params={"project_id": project["id"]}).json()) == 2
    assert client.get(path).json()["latest_scan"]["finding_count"] == 0
    for suffix in ("export-request", "export"):
        assert client.post("/api/v1/scans/" + scan_ids[-1] + "/" + suffix, json={}).status_code == 404
    assert client.delete(path).status_code == 204
    assert store.scans(project["id"]) == []
    assert client.get("/api/v1/scans/" + scan_ids[-1]).status_code == 404


def test_running_project_cannot_be_deleted_and_restart_marks_interruption(setup_store):
    store, client = setup_store
    project = client.post("/api/v1/projects", json=upload()).json()
    store.begin("interrupted", project["id"])
    assert client.delete("/api/v1/projects/" + project["id"]).status_code == 409
    restarted = ProjectStore(store.path.parent)
    assert restarted.scan("interrupted")["status"] == "INTERRUPTED"
    assert restarted.scan("interrupted")["finding_count"] is None
    assert client.post("/api/v1/scans/interrupted/export-request").status_code == 404


@pytest.mark.parametrize("findings", [None, {}])
def test_scan_summary_rejects_invalid_findings_instead_of_reporting_zero(tmp_path, findings):
    store = ProjectStore(tmp_path)
    store.begin("invalid-findings", "jdbc")
    store.finish("invalid-findings", {"status": "COMPLETED", "findings": findings})
    with pytest.raises(ValueError, match="INVALID_SCAN_FINDINGS"):
        store.scan("invalid-findings")


def test_database_context_closes_connections_and_rolls_back_errors(tmp_path):
    def interrupt_transaction() -> None:
        raise RuntimeError("injected failure")

    store = ProjectStore(tmp_path)
    with store.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 4
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        connection.execute("SELECT 1")
    with pytest.raises(RuntimeError, match="injected failure"):
        with store.connect() as failed_connection:
            failed_connection.execute(
                "INSERT INTO projects VALUES ('rollback', 'temporary', '', NULL, NULL, NULL, 'now')")
            interrupt_transaction()
    assert len(store.projects()) == 4
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        failed_connection.execute("SELECT 1")
