from yield_compare.grok import build_prompt, explain, resolve_api_key
from yield_compare.http import HttpResult
from yield_compare.rank import YieldRow


def _row() -> YieldRow:
    return YieldRow(
        name="Aave V3 USDC",
        asset="USDC",
        chain="Arbitrum",
        source="defi",
        project="aave-v3",
        apy=4.76,
        tvl_usd=14_000_000,
        dollars_per_day=1.3041,
        risk_tier="blue-chip lending",
        risk_note="Variable supply APY.",
    )


def test_resolve_api_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert resolve_api_key() is None
    monkeypatch.setenv("XAI_API_KEY", "  test-key  ")
    assert resolve_api_key() == "test-key"


def test_prompt_includes_singapore_context_and_nfa():
    prompt = build_prompt([_row()], 10_000, "table-goes-here")
    assert "Singapore" in prompt
    assert "MAS PS-G03" in prompt
    assert "not financial advice" in prompt.lower()
    assert "table-goes-here" in prompt


def test_explain_parses_choices_and_sends_bearer_token():
    captured = {}

    def fake_post(url, payload, timeout=45.0, headers=None):
        captured["url"] = url
        captured["payload"] = payload
        captured["headers"] = headers
        return HttpResult(
            ok=True,
            data={"choices": [{"message": {"content": "Aave is paying 4.76% right now.\nThis is not financial advice."}}]},
            status=200,
            url=url,
        )

    result = explain([_row()], 10_000, "table", api_key="secret", model="grok-4", poster=fake_post)
    assert result.ok
    assert "Aave is paying 4.76%" in result.data
    assert captured["headers"]["Authorization"] == "Bearer secret"
    assert captured["url"].endswith("/chat/completions")
    assert captured["payload"]["model"] == "grok-4"


def test_explain_handles_http_error():
    def fake_post(url, payload, timeout=45.0, headers=None):
        return HttpResult(ok=False, error="HTTP 401 from https://api.x.ai/v1/chat/completions", status=401, url=url)

    result = explain([_row()], 10_000, "table", api_key="bad", poster=fake_post)
    assert not result.ok
    assert "401" in result.error
