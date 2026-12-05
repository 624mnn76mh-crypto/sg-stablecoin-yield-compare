"""Plain-text table formatting (no extra dependencies)."""

from __future__ import annotations

from yield_compare.rank import YieldRow


def format_tvl(value: float | None) -> str:
    if value is None:
        return "—"
    abs_v = abs(value)
    if abs_v >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    if abs_v >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if abs_v >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:,.0f}"


def format_table(rows: list[YieldRow], principal: float) -> str:
    headers = ["Rank", "Venue", "Asset", "Chain", "APY", "$/day", "TVL", "Risk tier"]
    body: list[list[str]] = []
    for i, row in enumerate(rows, start=1):
        body.append(
            [
                str(i),
                row.name,
                row.asset,
                row.chain,
                f"{row.apy:.2f}%",
                f"${row.dollars_per_day:.2f}",
                format_tvl(row.tvl_usd),
                row.risk_tier,
            ]
        )
    table = _align([headers, *body])
    footer = (
        f"Principal: ${principal:,.2f}. $/day is a simple nominal figure "
        f"(APY / 365), not compounded and not net of gas, fees, or tax.\n"
        f"DeFi APYs are variable and pulled live from DefiLlama. CeFi APYs "
        f"come from your config and can go stale."
    )
    notes = _risk_notes(rows)
    return f"{table}\n\n{footer}{notes}"


def _risk_notes(rows: list[YieldRow]) -> str:
    seen: set[str] = set()
    lines: list[str] = []
    for row in rows:
        key = f"{row.name}|{row.chain}|{row.risk_note}"
        if key in seen or not row.risk_note:
            continue
        seen.add(key)
        bits = [row.chain] if row.chain else []
        if row.meta and row.source == "defi":
            bits.append(row.meta)
        extra = f" ({", ".join(bits)})" if bits else ""
        lines.append(f"- {row.name}{extra}: {row.risk_note}")
    if not lines:
        return ""
    return "\n\nRisk notes:\n" + "\n".join(lines)


def _align(grid: list[list[str]]) -> str:
    if not grid:
        return ""
    widths = [0] * len(grid[0])
    for row in grid:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    lines: list[str] = []
    for r, row in enumerate(grid):
        line = "  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row))
        lines.append(line.rstrip())
        if r == 0:
            lines.append("  ".join("-" * w for w in widths))
    return "\n".join(lines)
