"""Turn the four raw CoinGecko Onchain responses into one plain dict of "vitals".

Every field is optional: if CoinGecko has no data for it, it is None and its name is listed in
``vitals["missing"]``. Nothing here guesses or invents a number.
"""
from datetime import datetime, timezone


def _f(x):
    """string/number -> float, or None."""
    try:
        if x is None or x == "":
            return None
        v = float(x)
        return v if v == v and v not in (float("inf"), float("-inf")) else None
    except (TypeError, ValueError):
        return None


def _i(x):
    v = _f(x)
    return int(v) if v is not None else None


def parse_time(s):
    """ISO-8601 ('2025-11-03T20:41:29Z' / '...000Z' / '+00:00') or UNIX seconds -> aware UTC datetime, or None."""
    if s is None or s == "":
        return None
    try:
        if isinstance(s, (int, float)) or str(s).strip().isdigit():
            return datetime.fromtimestamp(int(float(s)), tz=timezone.utc)
        t = str(s).strip().replace("Z", "+00:00")
        d = datetime.fromisoformat(t)
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def _attrs(resp):
    d = (resp.data or {}).get("data") if resp is not None and resp.ok else None
    if isinstance(d, dict):
        a = d.get("attributes")
        return a if isinstance(a, dict) else {}
    return {}


def _pool(item, now):
    a = (item or {}).get("attributes") or {}
    rel = (item or {}).get("relationships") or {}
    dex = ((rel.get("dex") or {}).get("data") or {}).get("id")
    created = parse_time(a.get("pool_created_at"))
    vol = a.get("volume_usd") or {}
    tx24 = (a.get("transactions") or {}).get("h24") or {}
    return {
        "address": a.get("address"),
        "name": a.get("name"),
        "dex": dex,
        "created_at": created.isoformat() if created else None,
        "age_hours": round((now - created).total_seconds() / 3600, 4) if created else None,
        "reserve_usd": _f(a.get("reserve_in_usd")),
        "volume_h24_usd": _f(vol.get("h24")) if isinstance(vol, dict) else None,
        "buys_h24": _i(tx24.get("buys")), "sells_h24": _i(tx24.get("sells")),
        "unique_traders_h24": _i(tx24.get("unique_traders")),
        "base_token_liquidity_usd": _f(a.get("base_token_liquidity_usd")),
        "quote_token_liquidity_usd": _f(a.get("quote_token_liquidity_usd")),
    }


def build_vitals(raw, now=None):
    """raw = {"token": CGResponse, "pools": CGResponse, "info": CGResponse, "top_holders": CGResponse}"""
    now = now or datetime.now(timezone.utc)
    tok, pls, inf, top = (raw.get(k) for k in ("token", "pools", "info", "top_holders"))
    ta, ia = _attrs(tok), _attrs(inf)

    # ---- pools: merge the pools included with the token call and the /pools endpoint (dedupe by address)
    pools, seen = [], set()
    included = (tok.data or {}).get("included") if tok is not None and tok.ok else None
    plist = list(included or []) + (list((pls.data or {}).get("data") or []) if pls is not None and pls.ok else [])
    for item in plist:
        if not isinstance(item, dict) or item.get("type") not in (None, "pool"):
            continue
        p = _pool(item, now)
        key = p["address"] or item.get("id")
        if key in seen:
            continue
        seen.add(key)
        pools.append(p)
    pools.sort(key=lambda p: -(p["reserve_usd"] or 0))

    ages = [p["age_hours"] for p in pools if p["age_hours"] is not None]
    launch = ta.get("launchpad_details") or ia.get("launchpad_details")
    launchpad = None
    if isinstance(launch, dict):
        launchpad = {"graduation_percentage": _f(launch.get("graduation_percentage")),
                     "completed": launch.get("completed"), "completed_at": launch.get("completed_at")}

    # ---- liquidity: CoinGecko's own total for this token, else the sum of the pools we can see
    liquidity = _f(ta.get("total_reserve_in_usd"))
    liquidity_source = "total_reserve_in_usd" if liquidity is not None else None
    if liquidity is None:
        res = [p["reserve_usd"] for p in pools if p["reserve_usd"] is not None]
        if res:
            liquidity, liquidity_source = sum(res), "sum_of_pool_reserves"

    # ---- holders
    h = ia.get("holders") if isinstance(ia.get("holders"), dict) else {}
    dist = h.get("distribution_percentage") if isinstance(h.get("distribution_percentage"), dict) else {}
    holders = {"count": _i(h.get("count")), "top_10_pct": _f(dist.get("top_10")), "pct_11_20": _f(dist.get("11_20")),
               "pct_21_40": _f(dist.get("21_40")), "rest_pct": _f(dist.get("rest")), "last_updated": h.get("last_updated")}

    top_list = []
    if top is not None and top.ok:
        td = (top.data or {}).get("data")          # a real response for a brand-new token is {"data": []}
        ta2 = (td.get("attributes") if isinstance(td, dict) else None) or {}
        hl = ta2.get("holders") if isinstance(ta2, dict) else None
        for x in (hl if isinstance(hl, list) else [])[:40]:
            if isinstance(x, dict):
                top_list.append({"rank": _i(x.get("rank")), "address": x.get("address"), "label": x.get("label"),
                                 "percentage": _f(x.get("percentage"))})
    top10_from_list = None
    if len(top_list) >= 10 and all(x["percentage"] is not None for x in top_list[:10]):
        top10_from_list = round(sum(x["percentage"] for x in top_list[:10]), 4)
    top_wallet = top_list[0]["percentage"] if top_list else None

    v = {
        "name": ta.get("name") or ia.get("name"),
        "symbol": ta.get("symbol") or ia.get("symbol"),
        "price_usd": _f(ta.get("price_usd")),
        "fdv_usd": _f(ta.get("fdv_usd")),
        "market_cap_usd": _f(ta.get("market_cap_usd")),
        "volume_h24_usd": _f((ta.get("volume_usd") or {}).get("h24")) if isinstance(ta.get("volume_usd"), dict) else None,
        "liquidity_usd": liquidity,
        "liquidity_source": liquidity_source,
        "launchpad": launchpad,
        "pools": pools,
        "pool_count": len(pools) if pools else None,
        "first_pool_age_hours": max(ages) if ages else None,      # oldest pool = how long it has been tradable
        "newest_pool_age_hours": min(ages) if ages else None,
        "holders": holders,
        "top10_pct_from_wallet_list": top10_from_list,
        "top_wallet_pct": top_wallet,
        "top_holders": top_list,
        "mint_authority": ia.get("mint_authority"),          # 'yes' / 'no' / 'unknown' as CoinGecko reports it
        "freeze_authority": ia.get("freeze_authority"),
        "is_honeypot": ia.get("is_honeypot"),
        "developer_holding_pct": _f(ia.get("developer_holding_percentage")),
        "gt_score": _f(ia.get("gt_score")),
        "gt_verified": ia.get("gt_verified"),
        "coingecko_coin_id": ta.get("coingecko_coin_id") or ia.get("coingecko_coin_id"),
        "sources": {k: _status(raw.get(k)) for k in ("token", "pools", "info", "top_holders")},
    }
    # top-10 share, kept as neutral data only (never a flag): CoinGecko's own top-10 distribution, else the sum of the wallet list
    v["top10_pct"] = holders["top_10_pct"] if holders["top_10_pct"] is not None else top10_from_list
    v["top10_source"] = ("info.holders.distribution_percentage.top_10" if holders["top_10_pct"] is not None
                         else ("sum of first 10 in top_holders" if top10_from_list is not None else None))
    wanted = {"first_pool_age_hours": v["first_pool_age_hours"], "liquidity_usd": v["liquidity_usd"],
              "top10_pct": v["top10_pct"], "holders_count": holders["count"], "price_usd": v["price_usd"]}
    v["missing"] = sorted(k for k, x in wanted.items() if x is None)
    return v


def _status(r):
    if r is None:
        return {"ok": False, "error": "not_requested"}
    return {"ok": bool(r.ok), "status": r.status, "error": r.error, "cached": bool(getattr(r, "cached", False))}
