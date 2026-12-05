"""Fetch and select DefiLlama yield pools."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from yield_compare.http import HttpResult, get_json

DEFILLAMA_YIELDS_URL = "https://yields.llama.fi/pools"


@dataclass(frozen=True)
class PoolSelector:
    """Match a DefiLlama pool by project, symbol, and chain."""

    project: str
    symbol: str
    chain: str
    label: str
    risk_tier: str
    risk_note: str
    pool_meta: str | None = None


# Main markets only. Isolated/umbrella/horizon markets are skipped unless they
# are the only match, and poolMeta is otherwise kept as a footnote.
DEFAULT_SELECTORS: list[PoolSelector] = [
    PoolSelector(
        project="aave-v3",
        symbol="USDC",
        chain="Ethereum",
        label="Aave V3 USDC",
        risk_tier="blue-chip lending",
        risk_note="Variable supply APY on Aave V3. Smart-contract and USDC depeg risk; no custody by a CEX.",
    ),
    PoolSelector(
        project="aave-v3",
        symbol="USDC",
        chain="Arbitrum",
        label="Aave V3 USDC",
        risk_tier="blue-chip lending",
        risk_note="Variable supply APY on Aave V3. Smart-contract, L2, and USDC depeg risk.",
    ),
    PoolSelector(
        project="aave-v3",
        symbol="USDC",
        chain="Base",
        label="Aave V3 USDC",
        risk_tier="blue-chip lending",
        risk_note="Variable supply APY on Aave V3. Smart-contract, L2, and USDC depeg risk.",
    ),
    PoolSelector(
        project="sky-lending",
        symbol="SUSDS",
        chain="Ethereum",
        label="Sky sUSDS",
        risk_tier="sky savings",
        risk_note="sUSDS is Sky's savings token (successor to sDAI). Smart-contract and USDS depeg/governance risk.",
    ),
    PoolSelector(
        project="ethena-usde",
        symbol="SUSDE",
        chain="Ethereum",
        label="Ethena sUSDe",
        risk_tier="synthetic dollar",
        risk_note="sUSDe yield comes from Ethena's basis/funding strategy. USDe depeg and unstaking delay risk.",
    ),
]


def fetch_pools(timeout: float = 20.0, getter: Callable[..., HttpResult] | None = None) -> HttpResult:
    fetch = getter or get_json
    result = fetch(DEFILLAMA_YIELDS_URL, timeout=timeout)
    if not result.ok:
        return result
    payload = result.data
    if isinstance(payload, dict) and "data" in payload:
        pools = payload["data"]
    elif isinstance(payload, list):
        pools = payload
    else:
        return HttpResult(ok=False, error="unexpected DefiLlama response shape", url=result.url)
    if not isinstance(pools, list):
        return HttpResult(ok=False, error="DefiLlama data is not a list", url=result.url)
    return HttpResult(ok=True, data=pools, status=result.status, url=result.url)


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def _is_isolated(pool: dict[str, Any]) -> bool:
    """Heuristic: side markets (Umbrella, Horizon, Prime, named instances)."""
    meta = str(pool.get("poolMeta") or "").strip()
    if not meta:
        return False
    lowered = meta.lower()
    keywords = ("umbrella", "horizon", "prime", "instance", "stocks", "isolated")
    return any(k in lowered for k in keywords)


def select_pool(pools: list[dict[str, Any]], selector: PoolSelector) -> dict[str, Any] | None:
    matches: list[dict[str, Any]] = []
    for pool in pools:
        if _norm(pool.get("project")) != _norm(selector.project):
            continue
        if _norm(pool.get("symbol")) != _norm(selector.symbol):
            continue
        if _norm(pool.get("chain")) != _norm(selector.chain):
            continue
        if selector.pool_meta is not None and _norm(pool.get("poolMeta")) != _norm(selector.pool_meta):
            continue
        matches.append(pool)
    if not matches:
        return None

    if selector.pool_meta is None:
        plain = [p for p in matches if not p.get("poolMeta")]
        if plain:
            matches = plain
        else:
            # Keep useful footnotes (e.g. Ethena's unstaking window) but drop
            # clearly isolated Aave-style side markets when a better row exists.
            core = [p for p in matches if not _is_isolated(p)]
            if core:
                matches = core

    return max(matches, key=lambda p: float(p.get("tvlUsd") or 0.0))


def select_all(
    pools: list[dict[str, Any]], selectors: list[PoolSelector] | None = None
) -> list[tuple[PoolSelector, dict[str, Any]]]:
    selected: list[tuple[PoolSelector, dict[str, Any]]] = []
    for selector in selectors or DEFAULT_SELECTORS:
        pool = select_pool(pools, selector)
        if pool is not None:
            selected.append((selector, pool))
    return selected
