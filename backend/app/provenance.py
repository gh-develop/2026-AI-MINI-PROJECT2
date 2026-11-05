"""실행 코드의 Git 식별자만 기록한다. 키나 소스 내용은 읽지 않는다."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def local_source_state() -> tuple[str | None, bool | None]:
    if os.getenv("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"], False
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, timeout=5, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                               cwd=ROOT, capture_output=True, text=True, timeout=5,
                               check=True).stdout.strip()
        return head, bool(dirty)
    except (OSError, subprocess.SubprocessError):
        return None, None


