"""단일 에이전트의 예산·도구 실행 하네스. TRACE에는 원문/인자를 저장하지 않는다."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Event, RLock
from typing import Any, Callable


class Stop(Exception):
    pass


BUDGET_STOP_MESSAGES = {
    "LLM_CALL_LIMIT": "모델 호출 예산에 도달해 분석을 종료했습니다. 최종 답변을 완성하지 못했습니다.",
    "TOKEN_LIMIT": "토큰 예산이 부족해 분석을 종료했습니다. 최종 답변을 완성하지 못했습니다.",
    "TIME_LIMIT": "시간 예산에 도달해 분석을 종료했습니다. 최종 답변을 완성하지 못했습니다.",
    "STEP_LIMIT": "도구 실행 단계 예산에 도달해 분석을 종료했습니다. 최종 답변을 완성하지 못했습니다.",
}


class ToolFailure(Exception):
    pass


class PartialResults(ToolFailure):
    def __init__(self, code: str, findings: list[dict[str, Any]]) -> None:
        super().__init__(code)
        self.findings = findings


@dataclass(frozen=True)
class Budget:
    max_steps: int | None = 32
    max_llm_calls: int = 6
    max_tokens: int | None = 30000
    max_seconds: float | None = 120.0
    max_retries: int = 2


GRADES = {
    "evidence.get": "READ", "source.read": "READ", "project.profile": "READ", "semgrep.scan": "READ",
    "maven.parse": "READ", "advisory.snapshot": "READ", "osv.snapshot_lookup": "READ", "advisory.mock_lookup": "READ",
    "osv.query": "NETWORK", "context.compact": "READ", "llm.review": "EXTERNAL",
    "llm.plan": "EXTERNAL", "llm.report": "EXTERNAL", "report.build": "READ",
    "save_report": "WRITE",
    "read_project_file": "READ", "run_semgrep": "READ", "run_osv_scanner": "READ",
    "dependencies.parse": "READ",
    "scanner.rules.download": "NETWORK", "osv.database.download": "NETWORK", "osv.scan": "READ",
    "scanner.preflight": "READ",
}
FORBIDDEN = {"source.write", "pr.create", "shell.exec", "send_mail", "policy.change"}


class Runtime:
    def __init__(
        self, budget: Budget | None = None, *, clock: Callable[[], float] = time.monotonic,
        cancel: Event | None = None, private: bool = False, consent: bool = False,
    ) -> None:
        self._lock = RLock()
        self.budget = budget or Budget()
        self.clock, self.started = clock, clock()
        self.cancel = cancel or Event()
        self.private, self.consent = private, consent
        self.trace: list[dict[str, Any]] = []
        self.steps = self.llm_calls = self.tokens = 0
        self.reserved = 0
        self.usage_uncertain = False
        self.usage: list[dict[str, Any]] = []
        self.context_session: dict[str, Any] | None = None
        self.stop_reason = "COMPLETED"

    def emit(self, kind: str, **fields: Any) -> None:
        with self._lock:
            event = {"seq": len(self.trace) + 1, "kind": kind,
                               "timestamp": datetime.now(UTC).isoformat(),
                               "budget_remaining": {"steps": (max(0, self.budget.max_steps - self.steps)
                                                              if self.budget.max_steps is not None else None),
                                                    "llm_calls": max(0, self.budget.max_llm_calls - self.llm_calls),
                                                    "tokens": (max(0, self.budget.max_tokens - self.tokens)
                                                               if self.budget.max_tokens is not None else None),
                                                    "seconds": (max(0., self.budget.max_seconds - (self.clock() - self.started))
                                                                if self.budget.max_seconds is not None else None)},
                               "elapsed_ms": round((self.clock() - self.started) * 1000, 3)}
            event.update(fields)
            self.trace.append(event)

    def stop(self, reason: str) -> None:
        with self._lock:
            if self.stop_reason == "COMPLETED":
                self.stop_reason = reason
                self.emit("stop", reason=reason)
            raise Stop(self.stop_reason)

    def check(self) -> None:
        with self._lock:
            self.check_cancelled()
            if self.budget.max_seconds is not None and self.clock() - self.started >= self.budget.max_seconds:
                self.stop("TIME_LIMIT")
            if self.usage_uncertain:
                self.stop("TOKEN_USAGE_UNKNOWN")
            if self.budget.max_tokens is not None and self.tokens >= self.budget.max_tokens:
                self.stop("TOKEN_LIMIT")

    def check_cancelled(self) -> None:
        """진행 중 호출의 사용자 취소만 검사한다. 예산 판정은 호출 전에 한다."""
        with self._lock:
            if self.stop_reason != "COMPLETED":
                raise Stop(self.stop_reason)
            if self.cancel.is_set():
                self.stop("USER_CANCELED")

    def remaining(self) -> float:
        with self._lock:
            self.check()
            if self.budget.max_seconds is None:
                return float("inf")  # 개별 HTTP 타임아웃의 min(timeout, remaining)에는 기존 제한이 남는다.
            return max(0.001, self.budget.max_seconds - (self.clock() - self.started))

    def authorize(self, name: str, args: dict[str, Any] | None = None) -> bool:
        with self._lock:
            self.check()
            grade = GRADES.get(name, "PROHIBITED")
            reason = None
            if name in FORBIDDEN or grade == "PROHIBITED":
                reason = "DENY"
            elif grade in ("WRITE", "EXPORT"):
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
        with self._lock:
            if not self.authorize(name):
                raise ToolFailure("POLICY_DENIED")
            if self.budget.max_steps is not None and self.steps >= self.budget.max_steps:
                self.stop("STEP_LIMIT")
            self.steps += 1
            before = self.clock()
            call_id = self.steps
            self.emit("tool", tool=name, stage=stage, grade=GRADES[name], status="STARTED", call_id=call_id)
        try:
            value = function()
            # 모델 응답은 반환하고 다음 호출 전에 예산을 검사한다. 도구는 기존 종료 검사를 유지한다.
            if name not in ("llm.plan", "llm.review", "llm.report"):
                self.check()
        except Stop:
            self.emit("tool_end", tool=name, stage=stage, call_id=call_id, status="STOPPED",
                      duration_ms=round((self.clock() - before) * 1000, 3))
            raise
        except ToolFailure as exc:
            self.emit("tool_end", tool=name, stage=stage, call_id=call_id, status="ERROR",
                      error_code=str(exc) if str(exc).replace("_", "").isalnum() else "TOOL_FAILURE",
                      duration_ms=round((self.clock() - before) * 1000, 3))
            raise
        except Exception as exc:
            self.emit("tool_end", tool=name, stage=stage, call_id=call_id, status="ERROR",
                      error_code=type(exc).__name__,
                      duration_ms=round((self.clock() - before) * 1000, 3))
            raise ToolFailure(type(exc).__name__) from None
        self.emit("tool_end", tool=name, stage=stage, call_id=call_id, status="OK",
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
        """실사용량으로 호출 가능 여부를 검사한다. 예약량은 진행 중 요청 추적에만 쓴다."""
        with self._lock:
            self.check()
            if self.llm_calls >= self.budget.max_llm_calls:
                self.stop("LLM_CALL_LIMIT")
            self.reserved += input_bound + output_limit
            self.llm_calls += 1
            self.emit("reservation", input_bound=input_bound, output_limit=output_limit)

    def settle_model(self, usage: dict[str, Any], reservation: int) -> None:
        with self._lock:
            self.reserved -= reservation
            self.usage.append(usage)
            self.tokens += int(usage["input_tokens"]) + int(usage["output_tokens"])
            self.emit("usage", **usage)

    def summary(self) -> dict[str, Any]:
        with self._lock:
            live = [u for u in self.usage if u["usage_kind"] == "PROVIDER"]
            known = all(u.get("cost_usd") is not None for u in live)
            return {"steps": self.steps, "model_calls": self.llm_calls, "iterations": self.llm_calls,
                    "input_tokens": sum(u["input_tokens"] for u in live),
                    "cached_input_tokens": sum(u["cached_input_tokens"] for u in live),
                    "output_tokens": sum(u["output_tokens"] for u in live),
                    "reasoning_tokens": (sum(int(u["reasoning_tokens"]) for u in live)
                                         if live and all(u.get("reasoning_tokens") is not None for u in live) else None),
                    "cost_usd": sum(u["cost_usd"] for u in live) if known and not self.usage_uncertain else None,
                    "usage_kind": "UNCERTAIN" if self.usage_uncertain else "PROVIDER" if live else "NO_PAID_MODEL",
                    "cost_scope": "LLM_ONLY", "tool_cost_usd": None,
                    "latency_ms": round((self.clock() - self.started) * 1000, 3),
                    "stop_reason": self.stop_reason}

    def trace_snapshot(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self.trace)
