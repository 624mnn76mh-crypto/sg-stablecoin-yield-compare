from yield_compare.pools import DEFAULT_SELECTORS, select_all, select_pool


def test_selects_main_aave_markets_not_isolated_or_low_tvl(defillama_pools):
    selected = {(s.project, s.chain): pool for s, pool in select_all(defillama_pools)}

    eth = selected[("aave-v3", "Ethereum")]
    # Main Ethereum USDC market, not Umbrella or Prime Instance.
    assert eth["pool"] == "aa70268e-4b52-42bf-a116-608b370f9501"
    assert eth["poolMeta"] is None
    assert eth["tvlUsd"] == 803375276

    arb = selected[("aave-v3", "Arbitrum")]
    # Highest-TVL plain Arbitrum market, not the 233k side pool.
    assert arb["pool"] == "d9fa8e14-0447-4207-9ae8-7810199dfa1f"
    assert arb["apy"] == 3.58099

    base = selected[("aave-v3", "Base")]
    assert base["symbol"] == "USDC"
    assert base["pool"] == "7e0661bf-8cf3-45e6-9424-31916d4c7b84"


def test_does_not_match_syrupusdc_as_usdc(defillama_pools):
    from yield_compare.pools import PoolSelector

    selector = PoolSelector(
        project="aave-v3",
        symbol="USDC",
        chain="Base",
        label="x",
        risk_tier="x",
        risk_note="x",
    )
    pool = select_pool(defillama_pools, selector)
    assert pool is not None
    assert pool["symbol"] == "USDC"


def test_ethena_keeps_unstaking_meta_and_sky_is_ethereum(defillama_pools):
    by_project = {s.project: (s, p) for s, p in select_all(defillama_pools)}
    _, susde = by_project["ethena-usde"]
    assert susde["symbol"] == "SUSDE"
    assert susde["poolMeta"] == "7 days unstaking"

    _, susds = by_project["sky-lending"]
    assert susds["chain"] == "Ethereum"
    assert susds["tvlUsd"] > 2_000_000_000


def test_all_default_selectors_match_fixture(defillama_pools):
    selected = select_all(defillama_pools, DEFAULT_SELECTORS)
    assert len(selected) == len(DEFAULT_SELECTORS)


def test_missing_selector_returns_none(defillama_pools):
    from yield_compare.pools import PoolSelector

    pool = select_pool(
        defillama_pools,
        PoolSelector("aave-v3", "USDT", "Solana", "x", "x", "x"),
    )
    assert pool is None
