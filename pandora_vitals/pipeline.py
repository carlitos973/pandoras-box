"""Run CoinGecko Onchain and the Pandora engine in parallel, then merge into one verdict."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from .coingecko import CoinGeckoClient, is_solana_address
from .engine_bridge import NullEngine, unavailable
from .verdict import build_verdict
from .vitals import build_vitals


def _symbol_from(resp_token, resp_info):
    for r in (resp_info, resp_token):
        if r is not None and r.ok:
            a = (((r.data or {}).get("data") or {}).get("attributes") or {})
            if a.get("symbol"):
                return str(a["symbol"])
    return None


def scan(mint, query=None, client=None, engine=None, now=None, mode="live", max_workers=6):
    """Scan one Solana token mint. Never raises on data problems (only ValueError for a malformed mint).

    * The four CoinGecko Onchain calls run at the same time.
    * The Pandora engine runs at the same time too. If no ``query`` ticker is given, the engine waits only for
      CoinGecko's /info answer to learn the token's symbol, then starts while the other calls are still in flight.
    """
    mint = (mint or "").strip()
    if not is_solana_address(mint):
        raise ValueError("not a Solana token mint address (expected base58, 32-44 characters)")
    client = client or CoinGeckoClient()
    engine = engine or NullEngine()
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = {"token": ex.submit(client.token, mint), "pools": ex.submit(client.pools, mint),
                "info": ex.submit(client.info, mint), "top_holders": ex.submit(client.top_holders, mint)}

        def run_engine():
            q = query
            if not q and getattr(engine, "name", "") == "mcp":
                q = _symbol_from(futs["token"].result(), futs["info"].result())
            try:
                return engine.run(q)
            except Exception as e:   # an engine problem must never break the on-chain half
                return unavailable(getattr(engine, "name", "engine"), f"engine error ({type(e).__name__})")

        efut = ex.submit(run_engine)
        raw = {k: f.result() for k, f in futs.items()}
        eng = efut.result()
    vitals = build_vitals(raw, now=now)
    return build_verdict(mint, vitals, eng, mode=mode, now=now or datetime.now(timezone.utc))
