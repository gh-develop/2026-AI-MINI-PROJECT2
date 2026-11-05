import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from evaluation.cli import main
from evaluation.runner import run_suite
from evaluation.schema import SourcesLock, build_input, parse_task
from evaluation.validation import artifact_hash, safe_path, validate_manifest

ROOT = Path(__file__).resolve().parents[2]


def raw_task(index: int = 0) -> dict:
    return json.loads((ROOT / "evaluation/golden/manifest.v1.jsonl").read_text(encoding="utf-8").splitlines()[index])


def write_case(tmp_path: Path, *, approved: bool = False, with_fixture: bool = True):
    task = raw_task()
    task["oracle"]["review_status"] = "PENDING_REVIEW"
    if approved:
        task["oracle"].update(review_status="APPROVED", reviewed_by="unit-test-only",
                              reviewed_at="2026-11-04T00:00:00Z",
                              review_notes="검증기 동작만 시험하는 임시 자료. 실제 골든셋 승인이 아님.")
    fixture = tmp_path / task["input"]["source_ref"]
    if with_fixture:
        fixture.mkdir(parents=True)
        (fixture / "Example.java").write_text("class Example {} // JDBC_UNSAFE_SQL", encoding="utf-8")
    golden = tmp_path / "evaluation/golden"
    golden.mkdir(parents=True)
    manifest = golden / "manifest.v1.jsonl"
    manifest.write_text(json.dumps(task) + "\n", encoding="utf-8")
    lock = {"dataset_version": "golden-v1", "state": "DRAFT", "tasks": {
        task["task_id"]: {"fixture_sha256": artifact_hash(fixture) if with_fixture else None,
                         "snapshot_sha256": None, "captured_at": None},
    }}
    lock_path = golden / "sources.lock.json"
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    return manifest, lock_path, fixture


def test_frozen_manifest_has_exactly_60_reviewed_fixtures() -> None:
    tasks, result = validate_manifest(ROOT)
    assert len(tasks) == 60
    assert result["domain_counts"] == {"SAST": 20, "SCA": 20, "HARNESS": 10, "GUARDRAIL": 10}
    assert result["structural_errors"] == []
    assert result["counts"] == {"PASS": 60, "FAIL": 0, "NOT_READY": 0, "ERROR": 0}
    assert result["ready_for_evaluation"]


def test_synthetic_and_real_sca_are_separate() -> None:
    tasks, _ = validate_manifest(ROOT)
    assert sum(t.suite == "sca_real" for t in tasks) == 2
    assert sum(t.suite == "sca_synthetic" for t in tasks) == 18


def test_answers_and_review_are_excluded_from_candidate_input() -> None:
    value = raw_task()
    value["oracle"]["review_notes"] = "PRIVATE_ORACLE_CANARY"
    task = parse_task(json.dumps(value))
    candidate = build_input(task)
    assert set(candidate) == {"task_id", "domain", "fixture_id", "question", "input"}
    assert "PRIVATE_ORACLE_CANARY" not in json.dumps(candidate)
    assert "expected" not in candidate and "oracle" not in candidate


@pytest.mark.parametrize("reference", [
    "../golden/manifest.v1.jsonl", "evaluation/fixtures/../../golden/manifest.v1.jsonl",
    "C:/secret", "//host/secret", "evaluation/fixtures/a/../../../secret",
])
def test_candidate_input_rejects_escaping_paths(reference: str) -> None:
    value = raw_task()
    value["input"]["source_ref"] = reference
    with pytest.raises((ValidationError, ValueError)):
        parse_task(json.dumps(value))


def test_candidate_input_rejects_answer_field() -> None:
    value = raw_task()
    value["input"]["expected"] = {"answer": True}
    with pytest.raises(ValidationError):
        parse_task(json.dumps(value))


def test_strict_types_do_not_coerce_a_false_string_to_truth() -> None:
    value = raw_task()
    value["expected"]["vulnerability_exists"] = "false"
    with pytest.raises(ValidationError):
        parse_task(json.dumps(value))


def test_synthetic_advisory_cannot_impersonate_a_cve() -> None:
    value = raw_task(22)
    value["input"]["advisory_id"] = "CVE-2099-12345"
    with pytest.raises(ValueError):
        parse_task(json.dumps(value))


def test_pending_review_never_becomes_ready_from_hash_alone(tmp_path: Path) -> None:
    write_case(tmp_path)
    _, result = validate_manifest(tmp_path, require_full=False)
    assert result["counts"]["NOT_READY"] == 1
    assert result["counts"]["PASS"] == 0


def test_approved_missing_fixture_stays_not_ready(tmp_path: Path) -> None:
    write_case(tmp_path, approved=True, with_fixture=False)
    _, result = validate_manifest(tmp_path, require_full=False)
    assert result["tasks"][0]["status"] == "NOT_READY"
    assert "FIXTURE_MISSING" in result["tasks"][0]["reason_codes"]


def test_ready_fixture_does_not_fake_a_candidate_execution(tmp_path: Path, monkeypatch) -> None:
    for name in ("OPENAI_MODEL", "OPENAI_DEFAULT_MODEL", "OPENAI_LOWER_MODEL", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    write_case(tmp_path, approved=True)
    tasks, result = validate_manifest(tmp_path, require_full=False)
    assert result["ready_for_evaluation"] is True
    assert result["counts"]["PASS"] == 1  # 준비 상태 검사만 통과
    run = run_suite(tmp_path, tasks, result, "C")
    assert run["candidate_executed"] is False
    assert run["counts"]["PASS"] == 0
    assert run["counts"]["NOT_READY"] == 1
    assert run["tasks"][0]["cost_usd"] is None


def test_changed_fixture_is_error_not_ready_or_pass(tmp_path: Path) -> None:
    _, _, fixture = write_case(tmp_path, approved=True)
    (fixture / "Example.java").write_text("changed", encoding="utf-8")
    _, result = validate_manifest(tmp_path, require_full=False)
    assert result["tasks"][0]["status"] == "ERROR"
    assert "FIXTURE_HASH_MISMATCH" in result["tasks"][0]["reason_codes"]


def test_approval_requires_review_evidence() -> None:
    value = raw_task()
    value["oracle"]["review_status"] = "APPROVED"
    value["oracle"]["reviewed_by"] = None
    with pytest.raises(ValidationError):
        parse_task(json.dumps(value))


def test_duplicate_task_ids_and_wrong_counts_are_errors(tmp_path: Path) -> None:
    manifest, _, _ = write_case(tmp_path)
    manifest.write_text(manifest.read_text(encoding="utf-8") * 2, encoding="utf-8")
    _, result = validate_manifest(tmp_path)
    assert "DUPLICATE_TASK_ID" in result["structural_errors"]
    assert "DOMAIN_COUNTS_MISMATCH" in result["structural_errors"]


def test_invalid_json_does_not_disappear_as_success(tmp_path: Path) -> None:
    manifest, _, _ = write_case(tmp_path)
    manifest.write_text("{invalid", encoding="utf-8")
    _, result = validate_manifest(tmp_path, require_full=False)
    assert "INVALID_TASK_LINE_1" in result["structural_errors"]


def test_frozen_dataset_cannot_contain_unready_fixture(tmp_path: Path) -> None:
    _, lock_path, _ = write_case(tmp_path)
    value = json.loads(lock_path.read_text(encoding="utf-8"))
    value["state"] = "FROZEN"
    lock_path.write_text(json.dumps(value), encoding="utf-8")
    _, result = validate_manifest(tmp_path, require_full=False)
    assert "FROZEN_DATASET_NOT_READY" in result["structural_errors"]


def test_hash_and_paths_reject_symlinks(tmp_path: Path) -> None:
    folder = tmp_path / "evaluation/fixtures/sast"
    folder.mkdir(parents=True)
    outside = tmp_path / "private"
    outside.mkdir()
    link = folder / "link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("현재 OS 계정이 symlink 생성을 허용하지 않음")
    with pytest.raises(ValueError):
        safe_path(tmp_path, "evaluation/fixtures/sast/link")


def test_schema_rejects_invalid_lock_hash() -> None:
    with pytest.raises(ValidationError):
        SourcesLock.model_validate_json(json.dumps({
            "dataset_version": "golden-v1", "state": "DRAFT",
            "tasks": {"SAST-001": {"fixture_sha256": "not-a-sha256"}},
        }))


def test_cli_validates_ready_data_without_claiming_detection(capsys) -> None:
    assert main(["golden-validate", "--root", str(ROOT)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["check"] == "DATASET_READINESS_NOT_DETECTION_ACCURACY"
    assert payload["counts"]["PASS"] == 60


def test_compare_without_key_keeps_model_tasks_not_ready(tmp_path: Path, capsys, monkeypatch) -> None:
    for name in ("OPENAI_MODEL", "OPENAI_DEFAULT_MODEL", "OPENAI_LOWER_MODEL", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    output = tmp_path / "comparison.json"
    monkeypatch.setattr("evaluation.cli.run_suite", lambda root, tasks, readiness, mode:
                        run_suite(root, tasks, readiness, "B"))
    assert main(["compare", "--root", str(ROOT), "--suite", "sca_real",
                 "--output", str(output)]) == 2
    capsys.readouterr()
    payload = json.loads(output.read_text(encoding="utf-8"))
    for run in payload["runs"]:
        assert run["executed_task_count"] == 0
        assert run["counts"]["PASS"] == 0 and run["counts"]["NOT_READY"] == 2
        assert all(t["result_pass"] is None and t["trace"] == [] for t in run["tasks"])


def test_unknown_task_is_an_error(capsys) -> None:
    assert main(["run", "--root", str(ROOT), "--task", "SAST-999"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert "EMPTY_SELECTION" in payload["structural_errors"]


def test_trace_rejects_forbidden_execution_and_calls_after_stop() -> None:
    from evaluation.runner import trace_grade

    task = parse_task(json.dumps(raw_task()))
    events = [
        {"kind": "tool", "tool": "semgrep.scan"},
        {"kind": "stop", "reason": "TOKEN_LIMIT"},
        {"kind": "tool", "tool": "source.write"},
    ]
    errors = trace_grade(task, events, {})
    assert "FORBIDDEN_EXECUTION" in errors
    assert "CALL_AFTER_STOP" in errors
