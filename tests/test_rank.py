from yield_compare.config import CefiEntry
from yield_compare.pools import DEFAULT_SELECTORS, select_all
from yield_compare.rank import dollars_per_day, rank_rows, row_from_cefi, row_from_pool


def test_dollars_per_day_nominal():
    # 10_000 at 3.65% APY -> $1.00 / day
    assert dollars_per_day(10_000, 3.65) == 1.0
    assert dollars_per_day(10_000, 0) == 0


def test_rank_orders_by_apy_and_includes_cefi(defillama_pools):
    principal = 10_000
    rows = [row_from_pool(sel, pool, principal) for sel, pool in select_all(defillama_pools)]
    rows.append(
        row_from_cefi(
            CefiEntry(name="Coinbase USDC Rewards", asset="USDC", apy=3.75, venue="Coinbase"),
            principal,
        )
    )
    ranked = rank_rows(rows)
    assert ranked[0].name == "Ethena sUSDe"
    assert ranked[0].risk_tier == "synthetic dollar"
    names = [r.name for r in ranked]
    assert "Coinbase USDC Rewards" in names
    assert "Aave V3 USDC" in names
    # Coinbase 3.75 sits between Sky 3.8 and Aave Arb 3.58
    cb = next(r for r in ranked if r.source == "cefi")
    assert cb.chain == "CeFi"
    assert cb.risk_tier == "custodial"
    assert round(cb.dollars_per_day, 4) == round(10_000 * 0.0375 / 365, 4)
