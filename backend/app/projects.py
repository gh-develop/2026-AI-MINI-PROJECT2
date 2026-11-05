"""로컬 프로젝트 카탈로그와 검사 기록. 업로드는 ZIP 원본으로 보관하고 검사할 때만 푼다."""
from __future__ import annotations

import json
import secrets
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULTS = {
    "owasp": {"name": "OWASP Benchmark Java", "path": "demo/inputs/owasp-java",
              "description": "SQL Injection · 경로 탐색 · XSS의 취약/안전 사례 6개",
              "origin": "OWASP BenchmarkJava v1.2 · commit 0119da4",
              "source_url": "https://github.com/OWASP-Benchmark/BenchmarkJava/tree/0119da404a3418bc337beb529b72ae755f018f97"},
    "jdbc": {"name": "JDBC SQL Injection", "path": "evaluation/fixtures/sast/jdbc_sqli_vulnerable",
             "description": "사용자 입력을 SQL 문자열에 결합하는 교육용 취약 예제",
             "origin": "프로젝트 내부 교육용 코드", "source_url": ""},
    "jdbc-safe": {"name": "JDBC Parameter Binding", "path": "evaluation/fixtures/sast/jdbc_sqli_safe",
                  "description": "PreparedStatement 매개변수 바인딩을 사용하는 안전 대조 예제",
                  "origin": "프로젝트 내부 교육용 코드", "source_url": ""},
    "log4j": {"name": "Log4j 2.14.1", "path": "demo/inputs/sca",
              "description": "log4j-core 2.14.1 직접 의존성의 보안 공지 매칭 예제",
              "origin": "내부 Maven 예제 · GitHub Advisory 고정 스냅샷",
              "source_url": "https://github.com/advisories/GHSA-jfh8-c2jp-5v3q"},
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ProjectStore:
    def __init__(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "projects.sqlite3"
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
                    sample TEXT UNIQUE, filename TEXT, source BLOB, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS scans (
                    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id)
                    ON DELETE CASCADE, status TEXT NOT NULL, created_at TEXT NOT NULL,
                    finished_at TEXT, report TEXT
                );
                CREATE INDEX IF NOT EXISTS scans_project ON scans(project_id, created_at);
            """)
            for key, value in DEFAULTS.items():
                db.execute("INSERT OR IGNORE INTO projects VALUES (?, ?, ?, ?, NULL, NULL, ?)",
                           (key, value["name"], value["description"], key, now()))
            # 프로세스 종료로 중단된 검사는 완료나 통과로 표시하지 않는다.
            db.execute("UPDATE scans SET status='INTERRUPTED', finished_at=? WHERE status='RUNNING'",
                       (now(),))

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self.path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db

    def project(self, project_id: str) -> dict[str, Any]:
        with self.connect() as db:
            row = db.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
            if row is None:
                raise KeyError(project_id)
            result = {key: row[key] for key in row.keys() if key != "source"}
            result["is_default"] = bool(row["sample"])
            default = DEFAULTS.get(row["sample"], {})
            result["origin"] = default.get("origin", "사용자 업로드")
            result["source_url"] = default.get("source_url", "")
            latest = db.execute("SELECT * FROM scans WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                                (project_id,)).fetchone()
            result["latest_scan"] = self.scan_row(latest) if latest else None
            return result

    def projects(self) -> list[dict[str, Any]]:
        with self.connect() as db:
            ids = [row[0] for row in db.execute(
                "SELECT id FROM projects ORDER BY sample IS NULL, created_at, id")]
        return [self.project(key) for key in ids]

    def create(self, name: str, description: str, filename: str, source: bytes) -> dict[str, Any]:
        key = secrets.token_hex(16)
        with self.connect() as db:
            db.execute("INSERT INTO projects VALUES (?, ?, ?, NULL, ?, ?, ?)",
                       (key, name, description, filename, source, now()))
        return self.project(key)

    def source(self, project_id: str) -> bytes:
        with self.connect() as db:
            row = db.execute("SELECT source FROM projects WHERE id=?", (project_id,)).fetchone()
            if row is None or row[0] is None:
                raise KeyError(project_id)
            return bytes(row[0])

    def delete(self, project_id: str) -> None:
        with self.connect() as db:
            row = db.execute("SELECT sample FROM projects WHERE id=?", (project_id,)).fetchone()
            if row is None:
                raise KeyError(project_id)
            if row[0] is not None:
                raise PermissionError("DEFAULT_PROJECT")
            if db.execute("SELECT 1 FROM scans WHERE project_id=? AND status='RUNNING'",
                          (project_id,)).fetchone():
                raise ValueError("PROJECT_RUNNING")
            db.execute("DELETE FROM projects WHERE id=?", (project_id,))

    @staticmethod
    def scan_row(row: sqlite3.Row) -> dict[str, Any]:
        report = json.loads(row["report"]) if row["report"] else None
        findings = report.get("findings", []) if report else []
        return {"scan_id": row["id"], "project_id": row["project_id"], "status": row["status"],
                "created_at": row["created_at"], "finished_at": row["finished_at"],
                "finding_count": len(findings) if report else None,
                "sast_count": sum(f.get("kind") == "SAST" for f in findings) if report else None,
                "sca_count": sum(f.get("kind") == "SCA" for f in findings) if report else None}

    def begin(self, scan_id: str, project_id: str) -> None:
        with self.connect() as db:
            db.execute("INSERT INTO scans VALUES (?, ?, 'RUNNING', ?, NULL, NULL)",
                       (scan_id, project_id, now()))

    def finish(self, scan_id: str, report: dict[str, Any]) -> None:
        with self.connect() as db:
            db.execute("UPDATE scans SET status=?, finished_at=?, report=? WHERE id=?",
                       (report["status"], now(), json.dumps(report, ensure_ascii=False), scan_id))

    def update_report(self, scan_id: str, report: dict[str, Any]) -> None:
        with self.connect() as db:
            db.execute("UPDATE scans SET report=? WHERE id=?",
                       (json.dumps(report, ensure_ascii=False), scan_id))

    def scan(self, scan_id: str) -> dict[str, Any]:
        with self.connect() as db:
            row = db.execute("SELECT * FROM scans WHERE id=?", (scan_id,)).fetchone()
            if row is None:
                raise KeyError(scan_id)
            return {**self.scan_row(row), "report": json.loads(row["report"]) if row["report"] else None}

    def scans(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM scans WHERE (? IS NULL OR project_id=?) ORDER BY created_at DESC",
                              (project_id, project_id)).fetchall()
            return [self.scan_row(row) for row in rows]
