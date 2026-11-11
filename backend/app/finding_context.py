"""화면/보고서용 소스 발췌. AI 검토가 끝난 뒤 로컬에서만 추가한다."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from app.safety import checked_tree


def dependency_lines(content: str, package: str) -> tuple[int, int] | None:
    parts = package.split(":", 1)
    if len(parts) != 2:
        return None
    # 주석/CDATA 안의 예시 XML을 실제 의존성 선언으로 표시하지 않는다.
    content = re.sub(r"<!--.*?-->|<!\[CDATA\[.*?\]\]>",
                     lambda comment: re.sub(r"[^\n]", " ", comment.group()), content, flags=re.DOTALL)
    blocks = []
    for match in re.finditer(r"<(?:[\w.-]+:)?dependency\b[^>]*>.*?</(?:[\w.-]+:)?dependency\s*>",
                             content, re.DOTALL):
        values = []
        for tag in ("groupId", "artifactId"):
            value = re.search(rf"<(?:[\w.-]+:)?{tag}\s*>\s*([^<]+?)\s*</(?:[\w.-]+:)?{tag}\s*>",
                              match.group())
            values.append(value[1].strip() if value else "")
        if values == parts:
            blocks.append((content.count("\n", 0, match.start()) + 1,
                           content.count("\n", 0, match.end()) + 1))
    return blocks[0] if len(blocks) == 1 else None


def source_context(root: Path, finding: dict[str, Any], *, origin: str = "scan_snapshot") -> dict[str, Any]:
    root = root.resolve()
    file = str(finding.get("file", ""))
    unavailable = {"file": file, "origin": origin, "available": False,
                   "message": "이 항목의 정확한 코드 위치를 확인할 수 없습니다."}
    files = {path.relative_to(root).as_posix(): path for path in checked_tree(root)}
    if file not in files:
        return unavailable
    raw = files[file].read_bytes()
    content = raw.decode("utf-8", errors="replace")
    lines = content.splitlines()
    start, end = finding.get("start_line"), finding.get("end_line")
    if finding.get("kind") == "SCA" and finding.get("ecosystem", "Maven") == "Maven":
        location = dependency_lines(content, str(finding.get("package", "")))
        start, end = location if location else (None, None)
    if not isinstance(start, int) or isinstance(start, bool) or not 1 <= start <= len(lines):
        return unavailable
    end = end if isinstance(end, int) and not isinstance(end, bool) and start <= end <= len(lines) else start
    first, last = max(1, start - 3), min(len(lines), end + 3, start + 32)
    excerpt = [{"number": number, "text": lines[number - 1][:1500],
                "highlight": start <= number <= end} for number in range(first, last + 1)]
    return {"available": True, "file": file, "origin": origin,
            "sha256": hashlib.sha256(raw).hexdigest(), "focus_start": start, "focus_end": end,
            "lines": excerpt, "truncated": last < end or any(len(lines[n - 1]) > 1500 for n in range(first, last + 1))}


def attach_source_context(report: dict[str, Any], root: Path) -> None:
    remaining = 2 * 1024 * 1024
    for finding in report.get("findings", []):
        unavailable = {"available": False, "file": finding.get("file", ""),
                       "origin": "scan_snapshot", "message": "코드 발췌 저장 한도에 도달했습니다. 전체 파일에서 확인해 주세요."}
        if remaining <= 0:
            finding["source_context"] = unavailable
            continue
        try:
            context = source_context(root, finding)
            remaining -= len(json.dumps(context, ensure_ascii=False).encode())
            finding["source_context"] = context if remaining >= 0 else unavailable
        except (OSError, ValueError):
            finding["source_context"] = {"available": False, "file": finding.get("file", ""),
                                         "origin": "scan_snapshot", "message": "소스 파일을 읽을 수 없습니다."}
