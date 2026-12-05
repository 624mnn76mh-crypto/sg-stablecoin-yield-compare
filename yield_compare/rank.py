"""Turn pools and CeFi entries into ranked rows."""

from __future__ import annotations

from dataclasses import dataclass, field

from yield_compare.config import CefiEntry
from yield_compare.pools import PoolSelector


@dataclass
class YieldRow:
    name: str
    asset: str
    chain: str
    source: str  # "defi" or "cefi"
    project: str
    apy: float
    tvl_usd: float | None
    dollars_per_day: float
    risk_tier: str
    risk_note: str
    meta: str = ""
    pool_id: str = ""
    extras: dict[str, object] = field(default_factory=dict)

    @property
    def venue(self) -> str:
        return self.name


def dollars_per_day(principal: float, apy_percent: float) -> float:
    """Nominal dollars per day from a percent APY, ignoring compounding."""
    return principal * (apy_percent / 100.0) / 365.0


def row_from_pool(selector: PoolSelector, pool: dict, principal: float) -> YieldRow:
    apy = float(pool.get("apy") or 0.0)
    tvl = pool.get("tvlUsd")
    tvl_f = float(tvl) if tvl is not None else None
    meta = str(pool.get("poolMeta") or "").strip()
    return YieldRow(
        name=selector.label,
        asset=_display_asset(selector.symbol),
        chain=str(pool.get("chain") or selector.chain),
        source="defi",
        project=selector.project,
        apy=apy,
        tvl_usd=tvl_f,
        dollars_per_day=dollars_per_day(principal, apy),
        risk_tier=selector.risk_tier,
        risk_note=selector.risk_note,
        meta=meta,
        pool_id=str(pool.get("pool") or ""),
        extras={
            "apyBase": pool.get("apyBase"),
            "apyReward": pool.get("apyReward"),
        },
    )


def row_from_cefi(entry: CefiEntry, principal: float) -> YieldRow:
    return YieldRow(
        name=entry.name,
        asset=entry.asset,
        chain="CeFi",
        source="cefi",
        project=entry.venue or entry.name,
        apy=entry.apy,
        tvl_usd=entry.tvl_usd,
        dollars_per_day=dollars_per_day(principal, entry.apy),
        risk_tier="custodial",
        risk_note=entry.note
        or "Custodial / CeFi. You take platform and counterparty risk; the listed APY is user-supplied and may be stale.",
        meta=entry.note,
    )


def rank_rows(rows: list[YieldRow]) -> list[YieldRow]:
    return sorted(rows, key=lambda r: r.apy, reverse=True)


def _display_asset(symbol: str) -> str:
    mapping = {"SUSDS": "sUSDS", "SUSDE": "sUSDe", "USDC": "USDC", "USDT": "USDT", "USDS": "USDS"}
    return mapping.get(symbol.upper(), symbol)
