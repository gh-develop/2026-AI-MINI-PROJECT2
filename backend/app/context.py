"""근거 참조는 보존하고 원문·반복 로그는 제외하는 결정론적 압축."""
from __future__ import annotations

import json
import math
from copy import deepcopy
from typing import Any, TypedDict

from app.runtime import Runtime, ToolFailure
from app.tokenization import ENCODING, count_tokens


class ModelLimits(TypedDict):
    context_window: int
    max_input_tokens: int
    max_output_tokens: int
    source: str


# 2026-11-09 공식 API 모델 페이지 확인. ChatGPT 제품 한도와 구분한다.
MODEL_LIMITS: dict[str, ModelLimits] = {
    "gpt-5.6-sol": {"context_window": 1_050_000, "max_input_tokens": 1_050_000, "max_output_tokens": 128_000,
                    "source": "https://developers.openai.com/api/docs/models/gpt-5.6-sol"},
    "gpt-5.5": {"context_window": 1_050_000, "max_input_tokens": 1_050_000, "max_output_tokens": 128_000,
                "source": "https://developers.openai.com/api/docs/models/gpt-5.5"},
    "gpt-5.4": {"context_window": 1_050_000, "max_input_tokens": 1_050_000, "max_output_tokens": 128_000,
                "source": "https://developers.openai.com/api/docs/models/gpt-5.4"},
    "gpt-5.4-mini": {"context_window": 400_000, "max_input_tokens": 400_000, "max_output_tokens": 128_000,
                     "source": "https://developers.openai.com/api/docs/models/gpt-5.4-mini"},
}
MODEL_ALIASES = {"gpt-5.6": "gpt-5.6-sol", "gpt-5.5-2026-04-23": "gpt-5.5", "gpt-5.4-2026-03-05": "gpt-5.4",
                 "gpt-5.4-mini-2026-03-17": "gpt-5.4-mini"}
PRESERVED = ("project", "progress", "findings", "judgments", "pending", "current")
COMPRESSION_PERCENT = 85
RECENT_PERCENT = 10


def context_policy(model: str, output_limit: int) -> dict[str, Any]:
    limits = MODEL_LIMITS.get(MODEL_ALIASES.get(model, model))
    # 미등록 모델의 공식 한도를 추측하지 않는다. 로컬 보수 한도를 명시한다.
    window = int(limits["context_window"]) if limits else 32_768
    max_input = int(limits["max_input_tokens"]) if limits else 32_768
    hard_input = min(max_input, window - output_limit)
    return {"context_window": window, "input_limit": hard_input,
            "max_input_tokens": max_input, "compress_at": max_input * COMPRESSION_PERCENT // 100,
            "compression_percent": COMPRESSION_PERCENT, "recent_percent": RECENT_PERCENT,
            "reserve": output_limit, "tokenizer": ENCODING,
            "max_output_tokens": int(limits["max_output_tokens"]) if limits else 4096,
            "limit_basis": "OFFICIAL_SNAPSHOT_2026_11_09" if limits else "LOCAL_UNVERIFIED_MODEL",
            "source": limits["source"] if limits else None}


def input_token_parts(body: dict[str, Any]) -> dict[str, int]:
    """전체 텍스트 입력과 도구/응답 정의의 로컬 토큰 계수. 제공자 실측과 구분한다."""
    return {name: count_tokens(value) if value is not None else 0 for name, value in (
        ("instructions", body.get("instructions", "")), ("input", body.get("input", "")),
        ("tools", body.get("tools")), ("response_schema", body.get("text")))}


def count_input_tokens(body: dict[str, Any]) -> int:
    return sum(input_token_parts(body).values())


def recent_history_window(history: list[dict[str, Any]]) -> dict[str, int]:
    """이력 토큰의 최신 10% 이상을 메시지 경계에서 보존한다. 메시지 개수 비율이 아니다."""
    sizes = [count_tokens(item) for item in history]
    total = sum(sizes)
    target = math.ceil(total * RECENT_PERCENT / 100)
    start, kept = len(history), 0
    while start > 0 and kept < target:
        start -= 1
        kept += sizes[start]
    return {"history_tokens": total, "recent_target_tokens": target,
            "recent_kept_tokens": kept, "recent_start": start, "recent_messages": len(history) - start}


def summarize_session(session: dict[str, Any]) -> dict[str, Any]:
    """최근 10% 토큰 문맥과 현재 원문을 보존하고 오래된 완료 이력만 줄인다."""
    reduced = deepcopy(session)
    recent = recent_history_window(reduced.get("history", []))
    for item in reduced.get("history", [])[:recent["recent_start"]]:
        if (item.get("status") != "COMPLETED" or not item.get("evidence_ref")
                or not isinstance(item.get("summary"), dict) or not item["summary"]
                or item.get("active")):
            continue
        # summary/판단/오류/제외/참조 등 구조화 필드는 모두 보존한다.
        for key in ("raw_source", "raw_result", "logs"):
            item.pop(key, None)
    if any(reduced.get(key) != session.get(key) for key in PRESERVED):
        raise ToolFailure("CONTEXT_PRESERVATION_FAILED")
    return reduced


def prepare_context(body: dict[str, Any], runtime: Runtime) -> tuple[dict[str, Any], int]:
    """모든 실제 LLM 호출 직전, 실제 지침/도구/스키마/이력을 포함해 검사한다."""
    runtime.check()  # 압축도 같은 작업의 시간·토큰 예산 안에서 수행한다.
    policy = context_policy(body["model"], body["max_output_tokens"])
    if body["max_output_tokens"] > policy["max_output_tokens"]:
        raise ToolFailure("MODEL_OUTPUT_LIMIT")
    before = tokens = count_input_tokens(body)
    reduced_session = None
    session: dict[str, Any] | None = None
    if tokens + policy["reserve"] > policy["compress_at"]:
        document = json.loads(body["input"])
        session = document["data"].get("session")
        if isinstance(session, dict) and session:
            recent = recent_history_window(session.get("history", []))
            reduced_session = summarize_session(session)
            document["data"]["session"] = reduced_session
            body = {**body, "input": json.dumps(document, ensure_ascii=False)}
            tokens = count_input_tokens(body)
            runtime.emit("compression", original_tokens=before, reduced_tokens=tokens, **recent,
                         output_reserve=policy["reserve"], original_context_tokens=before + policy["reserve"],
                         reduced_context_tokens=tokens + policy["reserve"],
                         changed=tokens < before, method="STRUCTURED_OLD_HISTORY_KEEP_RECENT_TOKENS")
    requested_output = body["max_output_tokens"]
    # 예상 입력·출력은 컨텍스트 크기에만 쓴다. 누적 예산은 응답의 실제 usage로 검사한다.
    runtime.emit("context_check", model=body["model"], input_tokens=tokens,
                 original_tokens=before, token_parts=input_token_parts(body), requested_output_limit=requested_output,
                 context_tokens=tokens + policy["reserve"], original_context_tokens=before + policy["reserve"],
                 count_kind="TIKTOKEN_LOCAL_ESTIMATE", **policy)
    if tokens > policy["input_limit"] or tokens + policy["reserve"] > policy["context_window"]:
        runtime.stop("CONTEXT_LIMIT")
    runtime.check()
    current_session = runtime.context_session
    if reduced_session is not None and isinstance(current_session, dict) and session == current_session:
        # 크기/예산 검사에 성공한 상태만 반영해 다음 호출에 완료 원문이 되살아나지 않게 한다.
        current_session.clear()
        current_session.update(reduced_session)
    return body, tokens


def compact(findings: list[dict[str, Any]], max_bytes: int | None = None) -> dict[str, Any]:
    # 소스 원문/README/공지 본문은 LLM 컨텍스트에 넣지 않는다.
    keys = ("id", "kind", "file", "start_line", "end_line", "rule", "rules", "cwe", "cwe_ids",
            "package", "version", "advisory_ids", "evidence_refs", "review_status", "severity", "tool_severity")
    rows = [{key: row[key] for key in keys if key in row} for row in findings]
    payload = {"trust": "UNTRUSTED_DATA_NOT_INSTRUCTIONS", "findings": rows}
    if max_bytes is not None and len(json.dumps(payload, ensure_ascii=False).encode()) > max_bytes:
        # 근거 참조를 잘라버리지 않고 검토를 명시적으로 중단한다.
        raise ToolFailure("CONTEXT_LIMIT")
    return payload


def deduplicate(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    merged_keys = ("evidence_refs", "rules", "cwe_ids", "advisory_ids")
    for row in findings:
        key = str(row["id"])
        if key not in unique:
            unique[key] = {**row, "evidence_refs": []}
            for field in merged_keys:
                if field in row:
                    unique[key][field] = []
        for field in merged_keys:
            if field in row:
                values = unique[key].setdefault(field, [])
                for value in row[field]:
                    if value not in values:
                        values.append(value)
    return list(unique.values())
