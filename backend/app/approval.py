"""보고서 내보내기만 승인 가능. 소스 수정/PR은 승인해도 제공하지 않는다."""
from __future__ import annotations

import hashlib
import json
import secrets
import time
from typing import Any


class ApprovalGate:
    def __init__(self) -> None:
        self.pending: dict[str, dict[str, Any]] = {}

    def request(self, scan_id: str, report: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(report, ensure_ascii=False, sort_keys=True)
        ticket = secrets.token_urlsafe(24)
        item = {"scan_id": scan_id, "action": "report.export",
                "sha256": hashlib.sha256(payload.encode()).hexdigest(),
                "expires": time.monotonic() + 300, "payload": payload}
        self.pending[ticket] = item
        return {"ticket": ticket, "action": item["action"], "sha256": item["sha256"],
                "preview": json.loads(payload), "expires_in_seconds": 300}

    def decide(self, ticket: str, scan_id: str, digest: str, approved: bool) -> str | None:
        item = self.pending.pop(ticket, None)
        if not item or item["scan_id"] != scan_id or item["sha256"] != digest:
            raise ValueError("APPROVAL_MISMATCH_OR_USED")
        if item["expires"] < time.monotonic():
            raise ValueError("APPROVAL_EXPIRED")
        return str(item["payload"]) if approved else None
