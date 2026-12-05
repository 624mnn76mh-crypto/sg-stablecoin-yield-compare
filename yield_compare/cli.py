"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from yield_compare import __version__
from yield_compare.config import load_config
from yield_compare.grok import explain, resolve_api_key, resolve_model
from yield_compare.pools import DEFAULT_SELECTORS, fetch_pools, select_all
from yield_compare.rank import YieldRow, rank_rows, row_from_cefi, row_from_pool
from yield_compare.table import format_table, format_tvl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sg-yield",
        description=(
            "Rank live stablecoin yields (Aave V3 USDC, Sky sUSDS, Ethena sUSDe) "
            "and optional fixed-rate CeFi entries for a given principal."
        ),
    )
    parser.add_argument(
        "--principal",
        type=float,
        default=None,
        help="Principal in USD used for the $/day column (default: 10000, or config.principal).",
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        help="YAML or JSON file with optional principal and cefi[] fixed-rate rows.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON instead of a table.",
    )
    parser.add_argument(
        "--explain",
        action="store_true",
        help="Ask the xAI Grok API for a plain-English summary (requires XAI_API_KEY).",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Grok model name (default: env XAI_MODEL, or grok-4).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="HTTP timeout in seconds for DefiLlama (default: 20).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: failed to load config: {exc}", file=sys.stderr)
        return 2

    principal = args.principal if args.principal is not None else config.principal
    if principal <= 0:
        print("error: principal must be positive", file=sys.stderr)
        return 2

    fetched = fetch_pools(timeout=args.timeout)
    rows: list[YieldRow] = []
    warnings: list[str] = []

    if fetched.ok:
        selected = select_all(fetched.data, DEFAULT_SELECTORS)
        found = {s.project + s.symbol + s.chain for s, _ in selected}
        for selector in DEFAULT_SELECTORS:
            key = selector.project + selector.symbol + selector.chain
            if key not in found:
                warnings.append(
                    f"no DefiLlama pool matched {selector.label} "
                    f"({selector.project} {selector.symbol} on {selector.chain})"
                )
        rows.extend(row_from_pool(sel, pool, principal) for sel, pool in selected)
    else:
        warnings.append(f"DefiLlama yields unavailable: {fetched.error}")

    for entry in config.cefi:
        rows.append(row_from_cefi(entry, principal))

    if not rows:
        print("error: no yield rows to show (DefiLlama failed and no CeFi entries were configured).", file=sys.stderr)
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        return 1

    ranked = rank_rows(rows)
    table = format_table(ranked, principal)

    if args.json:
        payload = {
            "principal": principal,
            "rows": [_row_dict(r, i) for i, r in enumerate(ranked, start=1)],
            "warnings": warnings,
        }
        if args.explain:
            payload["explanation"] = _run_explain(ranked, principal, table, args.model, warnings)
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Stablecoin yield comparison  ·  principal ${principal:,.2f}")
    print()
    print(table)
    for warning in warnings:
        print(f"\nwarning: {warning}")

    if args.explain:
        explanation = _run_explain(ranked, principal, table, args.model, warnings)
        if explanation:
            print("\n--- Grok summary ---\n")
            print(explanation)
    return 0


def _run_explain(
    rows: list[YieldRow],
    principal: float,
    table: str,
    model: str | None,
    warnings: list[str],
) -> str | None:
    key = resolve_api_key()
    if not key:
        msg = "Skipping --explain (set XAI_API_KEY to enable)."
        warnings.append(msg)
        print(f"\n{msg}", file=sys.stderr)
        return None
    result = explain(rows, principal, table, api_key=key, model=resolve_model(model))
    if not result.ok:
        msg = f"Grok explain failed: {result.error}"
        warnings.append(msg)
        print(f"\nwarning: {msg}", file=sys.stderr)
        return None
    return str(result.data)


def _row_dict(row: YieldRow, rank: int) -> dict:
    return {
        "rank": rank,
        "name": row.name,
        "asset": row.asset,
        "chain": row.chain,
        "source": row.source,
        "project": row.project,
        "apy": row.apy,
        "dollars_per_day": row.dollars_per_day,
        "tvl_usd": row.tvl_usd,
        "tvl_display": format_tvl(row.tvl_usd),
        "risk_tier": row.risk_tier,
        "risk_note": row.risk_note,
        "meta": row.meta,
        "pool_id": row.pool_id,
    }


if __name__ == "__main__":
    raise SystemExit(main())
