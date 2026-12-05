# sg-stablecoin-yield-compare

A small Python CLI that ranks **live stablecoin yields** next to optional fixed-rate CeFi entries, then shows what that APY is worth in **dollars per day** for a principal you choose (default US$10,000).

It is a research tool I built to compare the venues I actually look at in Singapore — Aave V3 USDC on Ethereum, Arbitrum, and Base, Sky sUSDS, Ethena sUSDe, and a Coinbase USDC Rewards row you supply yourself — without copy-pasting numbers from five dashboards.

**This is not financial advice.** Rates are variable, DeFi has smart-contract and depeg risk, and CeFi has custody risk. Nothing here is a recommendation to deposit, stake, or lend.

## Why this exists

Passive yield tables go stale in hours. I wanted a command I can rerun that:

- pulls current APYs and TVL from the public [DefiLlama yields API](https://yields.llama.fi/pools)
- picks the *main* market for each selector (highest TVL, skipping isolated Aave markets such as Umbrella or Prime)
- lets you add fixed-rate CeFi rows from a YAML/JSON config, because those APIs are usually behind a login
- prints a ranked table with a simple risk tier, and can optionally ask the [xAI Grok API](https://docs.x.ai/) to summarise the table in plain English

## Singapore context

Since 19 June 2025, MAS notice **PS-G03** has barred licensed Singapore digital payment token exchanges from offering retail staking, lending, futures, and leverage. That does not make on-chain lending “illegal to research,” but it does mean:

- a licensed local exchange is the wrong mental model for Aave, Sky, or Ethena
- offshore or self-custodial venues sit in a different regulatory and operational risk bucket
- you are responsible for your own eligibility, tax, and custody decisions

This tool does not check whether a product is offered to Singapore residents.

## Quickstart

Python 3.10+ is required. No API keys are needed for the default table.

```bash
git clone https://github.com/624mnn76mh-crypto/sg-stablecoin-yield-compare.git
cd sg-stablecoin-yield-compare
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Live DeFi rows only
python -m yield_compare --principal 10000

# Add CeFi rates from the example config (edit the APY first — it goes stale)
python -m yield_compare --config config.example.yaml
```

Optional flags:

| Flag | What it does |
| --- | --- |
| `--principal 10000` | USD notional used for the $/day column |
| `--config path.yaml` | YAML or JSON with `principal` and `cefi[]` entries |
| `--json` | Machine-readable output |
| `--explain` | Plain-English summary via Grok (needs `XAI_API_KEY`) |
| `--model grok-4` | Override the model (or set `XAI_MODEL`) |
| `--timeout 20` | HTTP timeout for DefiLlama |

If DefiLlama is down, the CLI still prints any CeFi rows from your config and warns you about the outage.

## Example output

Captured on 5 Dec 2026 (Asia/Singapore) with `python -m yield_compare --config config.example.yaml`. Numbers will have moved by the time you run it.

```
Stablecoin yield comparison  ·  principal $10,000.00

Rank  Venue                  Asset  Chain     APY    $/day  TVL      Risk tier
----  ---------------------  -----  --------  -----  -----  -------  -----------------
1     Ethena sUSDe           sUSDe  Ethereum  5.24%  $1.44  $992.0M  synthetic dollar
2     Sky sUSDS              sUSDS  Ethereum  3.80%  $1.04  $2.52B   sky savings
3     Coinbase USDC Rewards  USDC   CeFi      3.75%  $1.03  —        custodial
4     Aave V3 USDC           USDC   Arbitrum  3.58%  $0.98  $14.1M   blue-chip lending
5     Aave V3 USDC           USDC   Base      3.28%  $0.90  $30.7M   blue-chip lending
6     Aave V3 USDC           USDC   Ethereum  2.89%  $0.79  $803.4M  blue-chip lending

Principal: $10,000.00. $/day is a simple nominal figure (APY / 365), not compounded and not net of gas, fees, or tax.
DeFi APYs are variable and pulled live from DefiLlama. CeFi APYs come from your config and can go stale.

Risk notes:
- Ethena sUSDe (Ethereum, 7 days unstaking): sUSDe yield comes from Ethena's basis/funding strategy. USDe depeg and unstaking delay risk.
- Sky sUSDS (Ethereum): sUSDS is Sky's savings token (successor to sDAI). Smart-contract and USDS depeg/governance risk.
- Coinbase USDC Rewards (CeFi): Variable program rate. Confirm in the Coinbase app. Custodial / platform risk.
- Aave V3 USDC (Arbitrum): Variable supply APY on Aave V3. Smart-contract, L2, and USDC depeg risk.
- Aave V3 USDC (Base): Variable supply APY on Aave V3. Smart-contract, L2, and USDC depeg risk.
- Aave V3 USDC (Ethereum): Variable supply APY on Aave V3. Smart-contract and USDC depeg risk; no custody by a CEX.
```

A higher APY is not automatically the better row. Ethena’s sUSDe yield is a different risk (synthetic dollar, basis/funding, a 7-day unstaking window) from Aave’s overcollateralised USDC supply market or a custodial Coinbase balance.

## Config format

See `config.example.yaml`:

```yaml
principal: 10000

cefi:
  - name: Coinbase USDC Rewards
    venue: Coinbase
    asset: USDC
    apy: 3.75
    note: "Variable program rate. Confirm in the Coinbase app. Custodial / platform risk."
```

The Coinbase figure in the example is a placeholder. Confirm the live program rate before you trust that row.

## Optional Grok summary

```bash
export XAI_API_KEY="xai-..."
# optional: export XAI_MODEL="grok-4"
# optional: export XAI_API_BASE="https://api.x.ai/v1"
python -m yield_compare --config config.example.yaml --explain
```

If the key is missing, the table still prints and `--explain` is skipped with a short warning. The model is configurable; the default is `grok-4`.

## Tests and CI

```bash
pip install -r requirements.txt
pytest -q
```

The suite is offline: it uses fixtures under `tests/fixtures/` rather than calling the network. GitHub Actions runs the same tests on every push and pull request.

## Built with Grok

Designed and implemented with [Grok](https://grok.com), including the DefiLlama pool-selection rules, the CLI, the tests, and this README. The optional `--explain` flag calls the xAI API so a later Grok pass can narrate a fresh table.

## Disclaimer

This repository is for education and personal research. It is **not financial, legal, or tax advice**, not an offer of any product, and not a statement that any venue is available to you. Yields, TVL, and promotional CeFi rates change. You can lose money, including from smart-contract bugs, stablecoin depegs, custodial failure, or simply being paid a lower rate than the last snapshot. Do your own research.

MIT licensed. See [LICENSE](LICENSE).
