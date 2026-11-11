"""실제 키/네트워크 없이 단일 모델·high 추론·사용량을 검사한다."""
import json

import httpx
import pytest

from app.model import OpenAIModel, active_models, configured, model_for, prices_for
from app.runtime import Runtime, ToolFailure

ENV_NAMES = (
    "OPENAI_API_KEY", "OPENAI_MODEL", "OPENAI_DEFAULT_MODEL", "OPENAI_LOWER_MODEL",
    "OPENAI_REASONING_MODEL", "OPENAI_EMBEDDING_MODEL", "OPENAI_JUDGE_MODEL",
    "LLM_PRICES_JSON", "LLM_INPUT_USD_PER_M", "LLM_CACHED_USD_PER_M", "LLM_OUTPUT_USD_PER_M",
)


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_lower_model_is_ignored_and_all_operations_use_one_model(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    assert active_models() == {"plan": "gpt-5.4", "review": "gpt-5.4"}
    assert configured()


def test_missing_key_is_not_configured(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    monkeypatch.setenv("OPENAI_API_KEY", "   ")
    assert not configured()


def test_legacy_model_remains_supported(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", "legacy-unit-model")
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    assert model_for("plan") == model_for("review") == "legacy-unit-model"
    assert configured()


def test_single_model_setting_takes_priority_over_old_role_variables(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", " gpt-5.4 ")
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "legacy-unit-model")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", " gpt-5.4-mini ")
    assert model_for("plan") == "gpt-5.4"
    assert model_for("review") == "gpt-5.4"


def test_review_falls_back_to_default_without_lower(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    assert model_for("review") == "gpt-5.4"


def test_lower_alone_requires_planning_model(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    assert configured() is False


def test_reasoning_model_takes_priority_and_other_roles_are_ignored(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_REASONING_MODEL", "gpt-5.6")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    monkeypatch.setenv("OPENAI_JUDGE_MODEL", "gpt-5.5")
    assert configured()
    assert active_models() == {"plan": "gpt-5.6", "review": "gpt-5.6"}
    with pytest.raises(ToolFailure, match="UNSUPPORTED_MODEL_PURPOSE"):
        model_for("judge")


def test_global_price_applies_only_to_the_selected_model(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    for name in ("LLM_INPUT_USD_PER_M", "LLM_CACHED_USD_PER_M", "LLM_OUTPUT_USD_PER_M"):
        monkeypatch.setenv(name, "123")
    assert prices_for("gpt-5.4") == [123., 123., 123.]
    assert prices_for("gpt-5.4-mini") is None


@pytest.mark.parametrize("value", [
    "not-json", "[]", '{"gpt-5.4":{"input":1}}',
    '{"gpt-5.4":{"input":-1,"cached":0,"output":1}}',
    '{"gpt-5.4":{"input":true,"cached":0,"output":1}}',
    '{"gpt-5.4":{"input":"nan","cached":0,"output":1}}',
])
def test_invalid_model_prices_are_rejected(value: str, monkeypatch) -> None:
    monkeypatch.setenv("LLM_PRICES_JSON", value)
    with pytest.raises(ToolFailure, match="INVALID_PRICING"):
        prices_for("gpt-5.4")


def test_unknown_model_price_remains_unknown(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PRICES_JSON", "{}")
    assert prices_for("gpt-5.4") is None


def test_gpt55_snapshot_uses_canonical_price(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PRICES_JSON", json.dumps({
        "gpt-5.5": {"input": 5, "cached": 0.5, "output": 30}}))
    assert prices_for("gpt-5.5-2026-04-23") == [5., 0.5, 30.]


def test_gpt56_alias_uses_canonical_price(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PRICES_JSON", json.dumps({
        "gpt-5.6-sol": {"input": 4, "cached": 0.4, "output": 20}}))
    assert prices_for("gpt-5.6") == [4., 0.4, 20.]


@pytest.mark.parametrize("input_tokens,expected", [(272_000, 1.09), (272_001, 2.179008)])
def test_gpt56_long_context_price(monkeypatch, input_tokens, expected) -> None:
    from app.runtime import Budget

    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_REASONING_MODEL", "gpt-5.6")
    monkeypatch.setenv("LLM_PRICES_JSON", json.dumps({
        "gpt-5.6-sol": {"input": 4, "cached": 0.4, "output": 20}}))

    async def reply(body, key, runtime):
        return {"status": "completed", "usage": {"input_tokens": input_tokens, "output_tokens": 100},
                "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"reviews":[]}'}]}]}

    monkeypatch.setattr("app.model.provider_request", reply)
    runtime = Runtime(Budget(max_tokens=None, max_seconds=None))
    OpenAIModel().request("review", {}, runtime)
    assert runtime.usage[0]["cost_usd"] == pytest.approx(expected)


@pytest.mark.parametrize("input_tokens,expected", [(272_000, 1.363), (272_001, 2.72451)])
def test_gpt55_long_context_price_uses_official_multiplier(monkeypatch, input_tokens, expected) -> None:
    from app.runtime import Budget

    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_REASONING_MODEL", "gpt-5.5")
    monkeypatch.setenv("LLM_PRICES_JSON", json.dumps({
        "gpt-5.5": {"input": 5, "cached": 0.5, "output": 30}}))

    async def reply(body, key, runtime):
        return {"status": "completed", "usage": {"input_tokens": input_tokens, "output_tokens": 100},
                "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"reviews":[]}'}]}]}

    monkeypatch.setattr("app.model.provider_request", reply)
    runtime = Runtime(Budget(max_tokens=None, max_seconds=None))
    OpenAIModel().request("review", {}, runtime)
    assert runtime.usage[0]["cost_usd"] == pytest.approx(expected)


def test_http_payload_uses_single_reasoning_model_high_and_records_reasoning_usage(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_REASONING_MODEL", "gpt-5.6")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    # 테스트용 임의 단가다. 실제 OpenAI 가격표가 아니다.
    monkeypatch.setenv("LLM_PRICES_JSON", json.dumps({
        "gpt-5.6-sol": {"input": 2, "cached": 0.2, "output": 10},
        "gpt-5.4-mini": {"input": 0.5, "cached": 0.05, "output": 2},
    }))
    captured = []
    client_class = httpx.AsyncClient

    def reply(request):
        payload = json.loads(request.content)
        captured.append(payload)
        text = '{"action":"FINISH","reason":"TEST","requests":[]}' if payload["text"]["format"]["name"] == "plan" else '{"reviews":[]}'
        return httpx.Response(200, json={
            "status": "completed", "model": payload["model"] + "-unit-test-response",
            "usage": {"input_tokens": 100, "output_tokens": 10,
                      "input_tokens_details": {"cached_tokens": 40},
                      "output_tokens_details": {"reasoning_tokens": 6}},
            "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
        })

    monkeypatch.setattr("app.model.httpx.AsyncClient",
                        lambda **kwargs: client_class(transport=httpx.MockTransport(reply)))
    runtime = Runtime()
    model = OpenAIModel()
    model.request("plan", {}, runtime)
    model.request("review", {}, runtime)
    assert [row["model"] for row in captured] == ["gpt-5.6", "gpt-5.6"]
    assert all(row["reasoning"] == {"effort": "high"} for row in captured)
    assert all(row["max_output_tokens"] == 25_000 for row in captured)
    assert [row["purpose"] for row in runtime.usage] == ["plan", "review"]
    assert [row["requested_model"] for row in runtime.usage] == ["gpt-5.6", "gpt-5.6"]
    assert all(row["reasoning_effort"] == "high" for row in runtime.usage)
    assert runtime.summary()["reasoning_tokens"] == 12 and runtime.summary()["output_tokens"] == 20
    assert runtime.usage[0]["cost_usd"] == pytest.approx(0.000228)
    assert runtime.usage[1]["cost_usd"] == pytest.approx(0.000228)
    assert runtime.summary()["cost_usd"] == pytest.approx(0.000456)
    assert "TEST_ONLY_KEY" not in json.dumps(runtime.trace)


def test_snapshot_model_preserves_output_limit_and_checks_actual_usage_before_next_call(monkeypatch):
    from app.runtime import Budget, Stop

    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.4-2026-03-05")
    captured = []

    async def reply(body, key, runtime):
        captured.append(body)
        assert body["reasoning"] == {"effort": "high"}
        assert runtime.tokens == 0 and runtime.reserved > 1000
        assert body["max_output_tokens"] == 25_000
        return {"status": "completed", "usage": {"input_tokens": 800, "output_tokens": 250},
            "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"reviews":[]}'}]}]}

    monkeypatch.setattr("app.model.provider_request", reply)
    runtime = Runtime(Budget(max_tokens=1000))
    schema = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}
    OpenAIModel(review_schema=schema, instructions="fixture").request("review", {}, runtime)
    assert captured and runtime.tokens == 1050 and runtime.reserved == 0
    event = next(event for event in runtime.trace if event["kind"] == "context_check")
    assert event["requested_output_limit"] == event["reserve"] == 25_000
    with pytest.raises(Stop, match="TOKEN_LIMIT"):
        OpenAIModel().request("review", {}, runtime)
    assert len(captured) == runtime.llm_calls == 1


@pytest.mark.parametrize("seconds", [None, 2.])
def test_high_request_uses_fixed_timeout_independent_of_task_budget(monkeypatch, seconds):
    from app.runtime import Budget

    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.4")
    client_class = httpx.AsyncClient
    timeouts = []

    def reply(request):
        return httpx.Response(200, json={"status": "completed", "usage": {"input_tokens": 10, "output_tokens": 10},
            "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"reviews":[]}'}]}]})

    def client(**kwargs):
        timeouts.append(kwargs["timeout"])
        return client_class(transport=httpx.MockTransport(reply))

    monkeypatch.setattr("app.model.httpx.AsyncClient", client)
    runtime = Runtime(Budget(max_seconds=seconds))
    OpenAIModel().request("review", {}, runtime)
    assert timeouts[0] == 300.


def test_model_can_finish_after_time_budget_then_next_call_stops(monkeypatch):
    import asyncio

    from app.runtime import Budget, Stop

    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.4")
    clock = [0.0]
    client_class = httpx.AsyncClient

    async def reply(request):
        clock[0] = 2.0
        await asyncio.sleep(.08)
        return httpx.Response(200, json={"status": "completed", "usage": {"input_tokens": 10, "output_tokens": 10},
            "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"reviews":[]}'}]}]})

    monkeypatch.setattr("app.model.httpx.AsyncClient", lambda **kwargs: client_class(transport=httpx.MockTransport(reply)))
    runtime = Runtime(Budget(max_seconds=1), clock=lambda: clock[0])
    assert runtime.call("llm.review", lambda: OpenAIModel().request("review", {}, runtime)) == {"reviews": []}
    assert runtime.tokens == 20
    with pytest.raises(Stop, match="TIME_LIMIT"):
        runtime.call("llm.review", lambda: pytest.fail("시간 예산 소진 후 호출됨"))
