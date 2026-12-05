"""Optional plain-English summary via the xAI Grok API."""

from __future__ import annotations

import os
from typing import Any, Callable

from yield_compare.http import HttpResult, post_json
from yield_compare.rank import YieldRow
from yield_compare.table import format_table, format_tvl

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"


def resolve_api_key(explicit: str | None = None) -> str | None:
    key = explicit if explicit is not None else os.environ.get("XAI_API_KEY")
    if key:
        key = key.strip()
    return key or None


def resolve_model(explicit: str | None = None) -> str:
    return (explicit or os.environ.get("XAI_MODEL") or DEFAULT_MODEL).strip()


def build_prompt(rows: list[YieldRow], principal: float, table: str) -> str:
    compact = []
    for i, row in enumerate(rows, start=1):
        compact.append(
            {
                "rank": i,
                "name": row.name,
                "asset": row.asset,
                "chain": row.chain,
                "apy": round(row.apy, 4),
                "dollars_per_day": round(row.dollars_per_day, 4),
                "tvl": format_tvl(row.tvl_usd),
                "risk_tier": row.risk_tier,
                "risk_note": row.risk_note,
                "meta": row.meta,
            }
        )
    return (
        "You are helping a crypto-literate reader in Singapore compare stablecoin yields.\n"
        "Write a short plain-English briefing (about 150-250 words).\n"
        "Cover: which row pays the most right now, how the risk tiers differ, and that rates are variable.\n"
        "Mention MAS PS-G03 only in one sentence: licensed Singapore DPT exchanges cannot offer retail "
        "staking, lending, or leveraged products, so on-chain and offshore venues are a different risk and "
        "regulatory bucket than a licensed local exchange.\n"
        "Do not give financial advice, do not tell the reader to deposit anywhere, and do not invent numbers.\n"
        "End with one line: This is not financial advice.\n\n"
        f"Principal: ${principal:,.2f}\n\n"
        f"Table:\n{table}\n\n"
        f"Structured rows: {compact}"
    )


def explain(
    rows: list[YieldRow],
    principal: float,
    table: str,
    api_key: str,
    model: str | None = None,
    timeout: float = 45.0,
    poster: Callable[..., HttpResult] | None = None,
    base_url: str | None = None,
) -> HttpResult:
    base = (base_url or os.environ.get("XAI_API_BASE") or DEFAULT_BASE_URL).rstrip("/")
    url = f"{base}/chat/completions"
    payload: dict[str, Any] = {
        "model": resolve_model(model),
        "messages": [
            {
                "role": "system",
                "content": "You write concise, careful explainers. You are not a financial adviser.",
            },
            {"role": "user", "content": build_prompt(rows, principal, table)},
        ],
        "temperature": 0.3,
    }
    send = poster or post_json
    result = send(
        url,
        payload,
        timeout=timeout,
        headers={"Authorization": f"Bearer {api_key}"},
    )
    if not result.ok:
        return result
    text = _extract_text(result.data)
    if not text:
        return HttpResult(ok=False, error="Grok API returned no text", url=url, data=result.data)
    return HttpResult(ok=True, data=text, status=result.status, url=url)


def _extract_text(data: Any) -> str:
    if not isinstance(data, dict):
        return ""
    choices = data.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content") or ""
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("text"):
                parts.append(str(item["text"]))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts).strip()
    return str(content).strip()
