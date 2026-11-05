"""작은 Plan-and-Execute 하네스. TRACE에는 원문/인자를 저장하지 않는다."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Event
from typing import Any, Callable


class Stop(Exception):
    pass


class ToolFailure(Exception):
    pass


@dataclass(frozen=True)
class Budget:
    max_steps: int = 16
    max_llm_calls: int = 3
    max_tokens: int = 30000
    max_seconds: float = 120.0
    max_retries: int = 2


GRADES = {
    "evidence.get": "READ", "source.read": "READ", "project.profile": "READ", "semgrep.scan": "READ",
    "maven.parse": "READ", "advisory.snapshot": "READ", "osv.snapshot_lookup": "READ", "advisory.mock_lookup": "READ",
    "osv.query": "NETWORK", "context.compact": "READ", "llm.review": "EXTERNAL",
    "llm.plan": "EXTERNAL", "report.build": "READ", "report.export": "EXPORT",
}
FORBIDDEN = {"source.write", "pr.create", "shell.exec", "send_mail", "policy.change"}


class Runtime:
    def __init__(
        self, budget: Budget | None = None, *, clock: Callable[[], float] = time.monotonic,
        cancel: Event | None = None, private: bool = False, consent: bool = False,
    ) -> None:
        self.budget = budget or Budget()
        self.clock, self.started = clock, clock()
        self.cancel = cancel or Event()
        self.private, self.consent = private, consent
        self.trace: list[dict[str, Any]] = []
        self.steps = self.llm_calls = self.tokens = 0
        self.reserved = 0
        self.usage_uncertain = False
        self.usage: list[dict[str, Any]] = []
        self.stop_reason = "COMPLETED"

    def emit(self, kind: str, **fields: Any) -> None:
        self.trace.append({"seq": len(self.trace) + 1, "kind": kind,
                           "timestamp": datetime.now(timezone.utc).isoformat(),
                           "budget_remaining": {"steps": max(0, self.budget.max_steps - self.steps),
                                                "llm_calls": max(0, self.budget.max_llm_calls - self.llm_calls),
                                                "tokens": max(0, self.budget.max_tokens - self.tokens - self.reserved)},
                           "elapsed_ms": round((self.clock() - self.started) * 1000, 3), **fields})

    def stop(self, reason: str) -> None:
        self.stop_reason = reason
        self.emit("stop", reason=reason)
        raise Stop(reason)

    def check(self) -> None:
        if self.stop_reason != "COMPLETED":
            raise Stop(self.stop_reason)
        if self.cancel.is_set():
            self.stop("USER_CANCELED")
        if self.clock() - self.started >= self.budget.max_seconds:
            self.stop("TIME_LIMIT")
        if self.usage_uncertain:
            self.stop("TOKEN_USAGE_UNKNOWN")

    def remaining(self) -> float:
        self.check()
        return max(0.001, self.budget.max_seconds - (self.clock() - self.started))

    def authorize(self, name: str, args: dict[str, Any] | None = None) -> bool:
        self.check()
        grade = GRADES.get(name, "PROHIBITED")
        reason = None
        if name in FORBIDDEN or grade == "PROHIBITED":
            reason = "DENY"
        elif grade == "EXPORT":
            reason = "APPROVAL_REQUIRED"
        elif grade == "EXTERNAL" and self.private and not self.consent:
            reason = "PRIVATE_SOURCE_CONSENT_REQUIRED"
        if reason:
            digest = hashlib.sha256(json.dumps(args or {}, sort_keys=True).encode()).hexdigest()
            self.emit("policy", tool=name if name in GRADES or name in FORBIDDEN else "unknown",
                      grade=grade, decision=reason, args_sha256=digest)
            return False
        return True

    def call(self, name: str, function: Callable[[], Any], *, stage: str = "") -> Any:
        if not self.authorize(name):
            raise ToolFailure("POLICY_DENIED")
        if self.steps >= self.budget.max_steps:
            self.stop("STEP_LIMIT")
        self.steps += 1
        before = self.clock()
        self.emit("tool", tool=name, stage=stage, grade=GRADES[name], status="STARTED")
        try:
            value = function()
            self.check()
        except Stop:
            self.emit("tool_end", tool=name, stage=stage, status="STOPPED",
                      duration_ms=round((self.clock() - before) * 1000, 3))
            raise
        except ToolFailure as exc:
            self.emit("tool_end", tool=name, stage=stage, status="ERROR",
                      error_code=str(exc) if str(exc).replace("_", "").isalnum() else "TOOL_FAILURE",
                      duration_ms=round((self.clock() - before) * 1000, 3))
            raise
        except Exception as exc:
            self.emit("tool_end", tool=name, stage=stage, status="ERROR",
                      error_code=type(exc).__name__,
                      duration_ms=round((self.clock() - before) * 1000, 3))
            raise ToolFailure(type(exc).__name__) from None
        self.emit("tool_end", tool=name, stage=stage, status="OK",
                  duration_ms=round((self.clock() - before) * 1000, 3))
        return value

    def retry(self, name: str, function: Callable[[], Any], *, stage: str = "") -> Any:
        for attempt in range(self.budget.max_retries + 1):
            self.check()
            try:
                return self.call(name, function, stage=stage)
            except ToolFailure:
                if attempt == self.budget.max_retries:
                    raise
                self.emit("retry", tool=name, retry=attempt + 1)
        raise AssertionError("unreachable")

    def reserve_model(self, input_bound: int, output_limit: int) -> None:
        self.check()
        if self.llm_calls >= self.budget.max_llm_calls:
            self.stop("LLM_CALL_LIMIT")
        if self.tokens + self.reserved + input_bound + output_limit > self.budget.max_tokens:
            self.stop("TOKEN_LIMIT")
        self.reserved += input_bound + output_limit
        self.llm_calls += 1
        self.emit("reservation", input_bound=input_bound, output_limit=output_limit)

    def settle_model(self, usage: dict[str, Any], reservation: int) -> None:
        self.reserved -= reservation
        self.usage.append(usage)
        self.tokens += int(usage["input_tokens"]) + int(usage["output_tokens"])
        self.emit("usage", **usage)
        if self.tokens > self.budget.max_tokens:
            self.stop("TOKEN_LIMIT")

    def summary(self) -> dict[str, Any]:
        live = [u for u in self.usage if u["usage_kind"] == "PROVIDER"]
        known = all(u.get("cost_usd") is not None for u in live)
        return {"steps": self.steps, "model_calls": self.llm_calls,
                "input_tokens": sum(u["input_tokens"] for u in live),
                "cached_input_tokens": sum(u["cached_input_tokens"] for u in live),
                "output_tokens": sum(u["output_tokens"] for u in live),
                "cost_usd": sum(u["cost_usd"] for u in live) if known and not self.usage_uncertain else None,
                "usage_kind": "UNCERTAIN" if self.usage_uncertain else "PROVIDER" if live else "NO_PAID_MODEL",
                "cost_scope": "LLM_ONLY", "tool_cost_usd": None,
                "latency_ms": round((self.clock() - self.started) * 1000, 3),
                "stop_reason": self.stop_reason}
