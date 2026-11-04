"""스키마·검수·파일·해시 준비 상태 검사. 분석 대상 파일을 실행하지 않는다."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from evaluation.schema import COUNTS, SourceLock, SourcesLock, Task, parse_task


def safe_path(root: Path, reference: str) -> Path:
    base = root.resolve()
    path = base / reference
    resolved = path.resolve()
    fixture_root = (base / "evaluation" / "fixtures").resolve()
    if not resolved.is_relative_to(fixture_root):
        raise ValueError("fixture 경계 밖 경로")
    current = base
    for part in path.relative_to(base).parts:
        current /= part
        if current.is_symlink() or (
            getattr(current, "is_junction", lambda: False)()
        ):
            raise ValueError("링크 경로는 fixture로 승인할 수 없습니다")
    return path


def artifact_hash(path: Path) -> str:
    if path.is_symlink():
        raise ValueError("링크는 해시할 수 없습니다")
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    if not path.is_dir():
        raise FileNotFoundError(path.name)
    files = sorted(path.rglob("*"), key=lambda p: p.relative_to(path).as_posix())
    digest = hashlib.sha256()
    found = False
    for entry in files:
        if entry.is_symlink():
            raise ValueError("fixture 내부 링크")
        if entry.is_file():
            found = True
            name = entry.relative_to(path).as_posix().encode("utf-8")
            data = entry.read_bytes()
            digest.update(len(name).to_bytes(8, "big") + name)
            digest.update(len(data).to_bytes(8, "big") + data)
    if not found:
        raise ValueError("빈 fixture")
    return digest.hexdigest()


def check_task(root: Path, task: Task, lock: SourceLock | None) -> dict[str, Any]:
    reasons: list[str] = []
    errors: list[str] = []
    if task.oracle.review_status != "APPROVED":
        reasons.append("ORACLE_NOT_APPROVED")
    try:
        path = safe_path(root, task.input.source_ref)
        if not path.exists():
            reasons.append("FIXTURE_MISSING")
        elif lock is None or lock.fixture_sha256 is None:
            reasons.append("FIXTURE_HASH_NOT_PINNED")
        elif artifact_hash(path) != lock.fixture_sha256:
            errors.append("FIXTURE_HASH_MISMATCH")
        snapshot = task.input.advisory_snapshot_ref
        if snapshot:
            source = safe_path(root, snapshot)
            if not source.is_file():
                reasons.append("SNAPSHOT_MISSING")
            elif lock is None or lock.snapshot_sha256 is None or lock.captured_at is None:
                reasons.append("SNAPSHOT_NOT_PINNED")
            elif artifact_hash(source) != lock.snapshot_sha256:
                errors.append("SNAPSHOT_HASH_MISMATCH")
        if task.suite == "sca_real" and (
            not task.oracle.source_url or not task.oracle.snapshot_id
            or task.oracle.snapshot_id == "TO_BE_PINNED"
        ):
            reasons.append("OFFICIAL_ORACLE_NOT_PINNED")
    except (OSError, ValueError):
        errors.append("UNSAFE_OR_UNREADABLE_FIXTURE")
    return {
        "task_id": task.task_id, "domain": task.domain, "suite": task.suite,
        "status": "ERROR" if errors else "NOT_READY" if reasons else "PASS",
        "reason_codes": errors + reasons,
    }


def validate_manifest(
    root: Path, *, manifest: Path | None = None, lock_path: Path | None = None,
    require_full: bool = True,
) -> tuple[list[Task], dict[str, Any]]:
    manifest = manifest or root / "evaluation/golden/manifest.v1.jsonl"
    lock_path = lock_path or root / "evaluation/golden/sources.lock.json"
    tasks: list[Task] = []
    errors: list[str] = []
    try:
        lines = manifest.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
        errors.append("MANIFEST_UNAVAILABLE")
    for number, text in enumerate(lines, 1):
        if not text.strip():
            continue
        try:
            tasks.append(parse_task(text))
        except (ValidationError, ValueError, json.JSONDecodeError):
            errors.append(f"INVALID_TASK_LINE_{number}")
    ids = [t.task_id for t in tasks]
    if len(set(ids)) != len(ids):
        errors.append("DUPLICATE_TASK_ID")
    counts = dict(Counter(t.domain for t in tasks))
    if require_full and counts != COUNTS:
        errors.append("DOMAIN_COUNTS_MISMATCH")
    try:
        lock = SourcesLock.model_validate_json(lock_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        lock = SourcesLock(dataset_version="golden-v1", state="DRAFT", tasks={})
        errors.append("LOCK_UNAVAILABLE_OR_INVALID")
    if set(lock.tasks) != set(ids):
        errors.append("LOCK_TASK_IDS_MISMATCH")
    checks = [check_task(root, t, lock.tasks.get(t.task_id)) for t in tasks]
    status_counts = {key: sum(c["status"] == key for c in checks)
                     for key in ("PASS", "FAIL", "NOT_READY", "ERROR")}
    ready = not errors and status_counts["PASS"] == len(tasks) and bool(tasks)
    if lock.state == "FROZEN" and not ready:
        errors.append("FROZEN_DATASET_NOT_READY")
    return tasks, {
        "check": "DATASET_READINESS_NOT_DETECTION_ACCURACY",
        "dataset_version": "golden-v1", "lock_state": lock.state,
        "planned_task_count": len(tasks), "domain_counts": counts,
        "ready_for_evaluation": ready and not errors, "structural_errors": errors,
        "counts": status_counts, "tasks": checks,
    }
