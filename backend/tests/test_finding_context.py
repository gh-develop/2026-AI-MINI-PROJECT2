import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.context import compact
from app.finding_context import attach_source_context, source_context
from app.projects import ProjectStore


def test_exact_detected_lines_are_saved_with_surrounding_code(tmp_path):
    (tmp_path / "Example.java").write_text("class Example {\n  dangerous();\n}\n")
    finding = {"id": "one", "kind": "SAST", "file": "Example.java", "start_line": 2,
               "end_line": 2, "rule": "jdbc-sqli"}
    report = {"findings": [finding]}
    attach_source_context(report, tmp_path)
    context = finding["source_context"]
    assert context["origin"] == "scan_snapshot" and context["focus_start"] == 2
    assert [line["number"] for line in context["lines"] if line["highlight"]] == [2]
    assert "dangerous();" in context["lines"][1]["text"]
    (tmp_path / "Example.java").write_text("changed")
    assert context["lines"][1]["text"] == "  dangerous();"


def test_relative_source_root_uses_the_same_canonical_path_as_checked_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "Example.java").write_text("class Example {}")
    monkeypatch.chdir(tmp_path)
    result = source_context(Path("source"), {"file": "Example.java", "start_line": 1})
    assert result["available"] and result["lines"][0]["text"] == "class Example {}"


def test_paths_outside_project_and_invalid_line_numbers_are_not_fabricated(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    (tmp_path / "secret.java").write_text("PRIVATE_CANARY")
    (root / "Example.java").write_text("one line")
    for file, line in (("../secret.java", 1), ("Example.java", 50), ("Example.java", -1)):
        result = source_context(root, {"file": file, "start_line": line})
        assert result["available"] is False
        assert "PRIVATE_CANARY" not in json.dumps(result)


def test_dependency_block_gets_real_manifest_lines_without_inventing_a_location(tmp_path):
    (tmp_path / "pom.xml").write_text(
        "<project>\n<dependencies>\n<dependency>\n<groupId>g</groupId>\n"
        "<artifactId>a</artifactId>\n<version>${v}</version>\n</dependency>\n"
        "</dependencies>\n</project>")
    result = source_context(tmp_path, {"kind": "SCA", "file": "pom.xml", "package": "g:a"})
    assert result["focus_start"] == 3 and result["focus_end"] == 7
    assert [row["number"] for row in result["lines"] if row["highlight"]] == [3, 4, 5, 6, 7]
    assert source_context(tmp_path, {"kind": "SCA", "file": "pom.xml", "package": "g:missing"})["available"] is False


def test_dependency_examples_in_xml_comments_are_not_real_locations(tmp_path):
    (tmp_path / "pom.xml").write_text(
        "<!-- <dependency><groupId>g</groupId><artifactId>a</artifactId></dependency> -->\n"
        "<project><dependencies>\n<dependency><groupId>g</groupId><artifactId>a</artifactId>"
        "<version>1.0.0</version></dependency>\n</dependencies></project>")
    result = source_context(tmp_path, {"kind": "SCA", "file": "pom.xml", "package": "g:a"})
    assert result["available"] is True and result["focus_start"] == 3


def test_source_excerpt_is_excluded_from_ai_payload(tmp_path):
    (tmp_path / "Example.java").write_text('String password = "PRIVATE_CODE_CANARY";')
    finding = {"id": "one", "file": "Example.java", "start_line": 1, "end_line": 1}
    attach_source_context({"findings": [finding]}, tmp_path)
    assert "PRIVATE_CODE_CANARY" in json.dumps(finding)
    assert "PRIVATE_CODE_CANARY" not in json.dumps(compact([finding]))
    assert "source_context" not in compact([finding])["findings"][0]


def test_context_api_distinguishes_scan_snapshot_from_legacy_current_source(tmp_path, monkeypatch):
    store = ProjectStore(tmp_path / "data")
    monkeypatch.setattr(main, "project_store", lambda: store)
    source = tmp_path / "evaluation/fixtures/sast/jdbc_sqli_vulnerable"
    source.mkdir(parents=True)
    file = source / "Example.java"
    file.write_text("original();")
    monkeypatch.setattr(main, "ROOT", tmp_path)
    finding = {"id": "one", "file": "Example.java", "kind": "SAST", "start_line": 1}
    report = {"status": "COMPLETED", "findings": [finding]}
    store.begin("legacy", "jdbc")
    store.finish("legacy", report)
    attach_source_context(report, source)
    store.begin("saved", "jdbc")
    store.finish("saved", report)
    file.write_text("new_source();")
    client = TestClient(main.app)
    saved = client.get("/api/v1/scans/saved/findings/one/context").json()
    assert saved["origin"] == "scan_snapshot" and saved["lines"][0]["text"] == "original();"
    legacy = client.get("/api/v1/scans/legacy/findings/one/context").json()
    assert legacy["origin"] == "current_source" and legacy["lines"][0]["text"] == "new_source();"
    assert client.get("/api/v1/scans/saved/findings/missing/context").status_code == 404
    assert client.get("/api/v1/scans/missing/findings/one/context").status_code == 404
