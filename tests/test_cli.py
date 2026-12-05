import json
from pathlib import Path

from yield_compare.cli import main
from yield_compare.http import HttpResult


def test_cli_table_uses_fixture_and_config(tmp_path, defillama_payload, monkeypatch, capsys):
    import yield_compare.pools as pools

    def fake_get(url, timeout=20.0):
        return HttpResult(ok=True, data=defillama_payload, status=200, url=url)

    monkeypatch.setattr(pools, "get_json", fake_get)

    config = tmp_path / "config.yaml"
    config.write_text(
        "principal: 10000\ncefi:\n  - name: Coinbase USDC Rewards\n    asset: USDC\n    apy: 3.75\n",
        encoding="utf-8",
    )
    exit_code = main(["--config", str(config)])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "Ethena sUSDe" in out
    assert "Coinbase USDC Rewards" in out
    assert "Aave V3 USDC" in out
    assert "synthetic dollar" in out
    assert "custodial" in out
    assert "$10,000" in out


def test_cli_json_and_explain_skips_without_key(defillama_payload, monkeypatch, capsys):
    import yield_compare.pools as pools

    monkeypatch.setattr(
        pools,
        "get_json",
        lambda url, timeout=20.0: HttpResult(ok=True, data=defillama_payload, status=200, url=url),
    )
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    exit_code = main(["--json", "--explain", "--principal", "10000"])
    assert exit_code == 0
    err = capsys.readouterr().err
    assert "Skipping --explain" in err


def test_cli_survives_defillama_outage_with_cefi(tmp_path, monkeypatch, capsys):
    import yield_compare.pools as pools

    monkeypatch.setattr(
        pools,
        "get_json",
        lambda url, timeout=20.0: HttpResult(ok=False, error="HTTP 503 from https://yields.llama.fi/pools", status=503, url=url),
    )
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"cefi": [{"name": "Coinbase USDC Rewards", "asset": "USDC", "apy": 3.75}]}), encoding="utf-8")
    exit_code = main(["--config", str(config)])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "Coinbase USDC Rewards" in captured.out
    assert "DefiLlama yields unavailable" in captured.out


def test_cli_errors_when_everything_fails(monkeypatch, capsys):
    import yield_compare.pools as pools

    monkeypatch.setattr(
        pools,
        "get_json",
        lambda url, timeout=20.0: HttpResult(ok=False, error="timed out", url=url),
    )
    exit_code = main([])
    assert exit_code == 1
    assert "no yield rows" in capsys.readouterr().err


def test_missing_config_file_is_a_clean_error(capsys):
    exit_code = main(["--config", "/tmp/does-not-exist-yield-config.yaml"])
    assert exit_code == 2
    assert "config file not found" in capsys.readouterr().err
