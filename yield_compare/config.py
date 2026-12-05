"""Load optional YAML/JSON config for principal and fixed-rate CeFi rows."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class CefiEntry:
    name: str
    asset: str
    apy: float
    venue: str = ""
    note: str = ""
    tvl_usd: float | None = None


@dataclass
class AppConfig:
    principal: float = 10_000.0
    cefi: list[CefiEntry] = field(default_factory=list)


def load_config(path: str | Path | None) -> AppConfig:
    if path is None:
        return AppConfig()
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"config file not found: {file_path}")
    text = file_path.read_text(encoding="utf-8")
    suffix = file_path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        data = _load_yaml(text, file_path)
    elif suffix == ".json":
        data = json.loads(text)
    else:
        # Try YAML first, then JSON, so a typo-less filename still works.
        try:
            data = _load_yaml(text, file_path)
        except Exception:
            data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"config root must be a mapping, got {type(data).__name__}")
    return _from_dict(data)


def _load_yaml(text: str, file_path: Path) -> Any:
    try:
        import yaml
    except ImportError as exc:
        raise SystemExit(
            "PyYAML is required for .yaml config files. Install with: pip install -r requirements.txt"
        ) from exc
    data = yaml.safe_load(text)
    if data is None:
        return {}
    return data


def _from_dict(data: dict[str, Any]) -> AppConfig:
    principal = data.get("principal", 10_000.0)
    try:
        principal_f = float(principal)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"principal must be a number, got {principal!r}") from exc
    if principal_f <= 0:
        raise ValueError("principal must be positive")

    entries: list[CefiEntry] = []
    raw_list = data.get("cefi") or data.get("fixed") or []
    if not isinstance(raw_list, list):
        raise ValueError("cefi must be a list of rate entries")
    for i, raw in enumerate(raw_list):
        if not isinstance(raw, dict):
            raise ValueError(f"cefi[{i}] must be a mapping")
        name = str(raw.get("name") or raw.get("venue") or f"CeFi #{i + 1}")
        asset = str(raw.get("asset") or raw.get("symbol") or "USDC")
        if raw.get("apy") is None:
            raise ValueError(f"cefi[{i}] ({name}) is missing apy")
        try:
            apy = float(raw["apy"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"cefi[{i}] ({name}) apy must be a number") from exc
        tvl = raw.get("tvl_usd", raw.get("tvl"))
        tvl_f = float(tvl) if tvl is not None and tvl != "" else None
        entries.append(
            CefiEntry(
                name=name,
                asset=asset,
                apy=apy,
                venue=str(raw.get("venue") or name),
                note=str(raw.get("note") or ""),
                tvl_usd=tvl_f,
            )
        )
    return AppConfig(principal=principal_f, cefi=entries)
