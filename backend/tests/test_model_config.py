"""실제 키/네트워크 없이 역할별 모델 선택·사용량·과금 분리를 검사한다."""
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


def test_supplied_configuration_routes_plan_and_review(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    assert active_models() == {"plan": "gpt-5.4", "review": "gpt-5.4-mini"}
    assert configured("B") and configured("C")
    assert configured("A") is False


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


def test_new_names_take_priority_over_legacy_model(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", "legacy-unit-model")
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", " gpt-5.4 ")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", " gpt-5.4-mini ")
    assert model_for("plan") == "gpt-5.4"
    assert model_for("review") == "gpt-5.4-mini"


def test_review_falls_back_to_default_without_lower(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    assert model_for("review") == "gpt-5.4"


def test_lower_alone_can_run_b_but_c_requires_planning_model(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    assert configured("B") is True
    assert configured("C") is False


def test_reserved_model_names_do_not_trigger_calls(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_REASONING_MODEL", "gpt-5.5")
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    monkeypatch.setenv("OPENAI_JUDGE_MODEL", "gpt-5.5")
    assert not configured("B") and not configured("C")
    with pytest.raises(ToolFailure, match="UNSUPPORTED_MODEL_PURPOSE"):
        model_for("judge")


def test_global_price_is_not_shared_between_different_models(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    for name in ("LLM_INPUT_USD_PER_M", "LLM_CACHED_USD_PER_M", "LLM_OUTPUT_USD_PER_M"):
        monkeypatch.setenv(name, "123")
    assert prices_for("gpt-5.4") is None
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


def test_http_payload_and_usage_keep_each_model_and_price(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "TEST_ONLY_KEY")
    monkeypatch.setenv("OPENAI_DEFAULT_MODEL", "gpt-5.4")
    monkeypatch.setenv("OPENAI_LOWER_MODEL", "gpt-5.4-mini")
    # 테스트용 임의 단가다. 실제 OpenAI 가격표가 아니다.
    monkeypatch.setenv("LLM_PRICES_JSON", json.dumps({
        "gpt-5.4": {"input": 2, "cached": 0.2, "output": 10},
        "gpt-5.4-mini": {"input": 0.5, "cached": 0.05, "output": 2},
    }))
    captured = []
    client_class = httpx.AsyncClient

    def reply(request):
        payload = json.loads(request.content)
        captured.append(payload)
        text = '{"stages":[]}' if payload["model"] == "gpt-5.4" else '{"reviews":[]}'
        return httpx.Response(200, json={
            "status": "completed", "model": payload["model"] + "-unit-test-response",
            "usage": {"input_tokens": 100, "output_tokens": 10,
                      "input_tokens_details": {"cached_tokens": 40}},
            "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
        })

    monkeypatch.setattr("app.model.httpx.AsyncClient",
                        lambda **kwargs: client_class(transport=httpx.MockTransport(reply)))
    runtime = Runtime()
    model = OpenAIModel()
    model.request("plan", {}, runtime)
    model.request("review", {}, runtime)
    assert [row["model"] for row in captured] == ["gpt-5.4", "gpt-5.4-mini"]
    assert [row["purpose"] for row in runtime.usage] == ["plan", "review"]
    assert [row["requested_model"] for row in runtime.usage] == ["gpt-5.4", "gpt-5.4-mini"]
    assert runtime.usage[0]["cost_usd"] == pytest.approx(0.000228)
    assert runtime.usage[1]["cost_usd"] == pytest.approx(0.000052)
    assert runtime.summary()["cost_usd"] == pytest.approx(0.000280)
    assert "TEST_ONLY_KEY" not in json.dumps(runtime.trace)
