"""Merge CoinGecko on-chain vitals with the Pandora engine result into one plain-English verdict card.

Rules are simple, fixed and printed on the card, so every flag can be traced to a number:

  RED    token's first pool is under 2 hours old | liquidity under $5,000 | top 10 wallets hold over 65%
         | mint authority still active | flagged as honeypot | Pandora engine traced a scam program / scam network
  AMBER  under 24 hours old | liquidity under $25,000 | top 10 over 50% | one wallet over 20%
         | developer holds over 20% | freeze authority active | engine result inconclusive | under 100 holders
  Overall: any RED -> HIGH_RISK; else any AMBER -> CAUTION; else NO_RED_FLAGS; too little data -> INCOMPLETE.

"NO_RED_FLAGS" is not a safety guarantee, and the card says so.
"""
import html
from datetime import datetime, timezone

from .engine_bridge import AMBER_CODES, OK_CODES, RED_CODES

THRESHOLDS = {
    "age_red_hours": 2, "age_amber_hours": 24,
    "liquidity_red_usd": 5_000, "liquidity_amber_usd": 25_000,
    "top10_red_pct": 65, "top10_amber_pct": 50,
    "top_wallet_amber_pct": 20, "dev_amber_pct": 20, "holders_amber_count": 100,
}
CG_URL = "https://www.coingecko.com/en/api?utm_source=pandoras-box&utm_medium=referral"
ATTRIBUTION = "Data by CoinGecko (on-chain data provided by GeckoTerminal) - https://www.coingecko.com/en/api"
DISCLAIMER = "Not financial advice. No red flags found does not mean safe. Top-10 figures can include liquidity-pool wallets."
ICON = {"red": "🔴", "amber": "🟠", "info": "ℹ️", "ok": "🟢"}
HEADLINE = {"HIGH_RISK": "HIGH RISK", "CAUTION": "CAUTION", "NO_RED_FLAGS": "NO RED FLAGS FOUND", "INCOMPLETE": "NOT ENOUGH DATA"}


# ------------------------------------------------------------------ text helpers
def ago(hours):
    if hours is None:
        return "unknown"
    m = hours * 60
    if m < 1:
        return "under a minute"
    if m < 90:
        return f"{round(m)} minute{'s' if round(m) != 1 else ''}"
    if hours < 48:
        return f"{hours:.1f} hours"
    d = hours / 24
    if d < 60:
        return f"{round(d)} days"
    return f"{round(d / 30.44)} months"


def usd(x):
    if x is None:
        return "unknown"
    if abs(x) >= 1_000_000:
        return f"${x / 1_000_000:.2f}M"
    if abs(x) >= 10_000:
        return f"${x / 1_000:.0f}K"
    if abs(x) >= 100:
        return f"${x:,.0f}"
    if abs(x) >= 1:
        return f"${x:,.2f}"
    return f"${x:.6g}"


def pct(x):
    return "unknown" if x is None else f"{x:.1f}%"


def _flag(level, code, text, source):
    return {"level": level, "code": code, "text": text, "source": source}


# ------------------------------------------------------------------ flag logic
def onchain_flags(v, th=THRESHOLDS):
    out = []
    age = v.get("first_pool_age_hours")
    if age is not None:
        if age < th["age_red_hours"]:
            out.append(_flag("red", "very_new", f"Brand new: its first trading pool was created {ago(age)} ago (under {th['age_red_hours']} hours).", "coingecko"))
        elif age < th["age_amber_hours"]:
            out.append(_flag("amber", "new", f"Very young: its first trading pool was created {ago(age)} ago (under {th['age_amber_hours']} hours).", "coingecko"))
    liq = v.get("liquidity_usd")
    if liq is not None:
        if liq < th["liquidity_red_usd"]:
            out.append(_flag("red", "thin_liquidity", f"Thin liquidity: only about {usd(liq)} sits in its pools (under {usd(th['liquidity_red_usd'])}). A small sale can move the price a lot.", "coingecko"))
        elif liq < th["liquidity_amber_usd"]:
            out.append(_flag("amber", "low_liquidity", f"Low liquidity: about {usd(liq)} in its pools (under {usd(th['liquidity_amber_usd'])}).", "coingecko"))
    t10 = v.get("top10_pct")
    if t10 is not None:
        if t10 > th["top10_red_pct"]:
            out.append(_flag("red", "concentrated", f"Concentrated: the top 10 wallets hold {pct(t10)} of the supply (over {th['top10_red_pct']}%).", "coingecko"))
        elif t10 > th["top10_amber_pct"]:
            out.append(_flag("amber", "fairly_concentrated", f"Fairly concentrated: the top 10 wallets hold {pct(t10)} of the supply (over {th['top10_amber_pct']}%).", "coingecko"))
    tw = v.get("top_wallet_pct")
    if tw is not None and tw > th["top_wallet_amber_pct"]:
        out.append(_flag("amber", "whale", f"One wallet holds {pct(tw)} of the supply.", "coingecko"))
    dev = v.get("developer_holding_pct")
    if dev is not None and dev > th["dev_amber_pct"]:
        out.append(_flag("amber", "dev_holding", f"The developer wallet holds {pct(dev)} of the supply.", "coingecko"))
    if str(v.get("mint_authority") or "").lower() == "yes":
        out.append(_flag("red", "mint_authority", "The mint authority is still active: new tokens can be created at any time.", "coingecko"))
    if str(v.get("freeze_authority") or "").lower() == "yes":
        out.append(_flag("amber", "freeze_authority", "A freeze authority is active: token accounts can be frozen.", "coingecko"))
    if str(v.get("is_honeypot") or "").lower() == "yes":
        out.append(_flag("red", "honeypot", "CoinGecko flags this token as a honeypot (buyers may not be able to sell).", "coingecko"))
    hc = (v.get("holders") or {}).get("count")
    if hc is not None and hc < th["holders_amber_count"]:
        out.append(_flag("amber", "few_holders", f"Only {hc:,} holders.", "coingecko"))
    lp = v.get("launchpad")
    if lp and lp.get("completed") is False:
        g = lp.get("graduation_percentage")
        out.append(_flag("info", "bonding_curve", "Still on its launchpad bonding curve" + (f" ({g:.0f}% of the way to graduating)." if g is not None else "."), "coingecko"))
    return out


def engine_flags(e):
    """Pandora engine findings, worded as scam-program findings. Internal engine codes are not shown."""
    out = []
    if not e or not e.get("available"):
        return out
    net = {"SERIAL_PROMOTER_RING": "Coordinated scam network: {n} linked accounts spreading the same lure, tied to an operator behind several tokens.",
           "SYBIL_RING": "Coordinated scam network: {n} linked accounts spreading the same lure."}
    for c in e.get("clusters", []):
        code, n = c["verdict"], c.get("account_count") or 0
        inc = " The evidence is incomplete." if c.get("evidence_incomplete") else ""
        if code in RED_CODES and c.get("weak"):
            out.append(_flag("amber", "unconfirmed_cluster", f"Coordinated posting cluster, unconfirmed: {n} linked accounts posted the same copy within minutes. The engine rates the evidence as weak (it could not name an operator), so this is not a confirmed scam network.{inc}", "pandora"))
        elif code in RED_CODES:
            what = net.get(code, f"Pandora traced a scam program behind this token: {code.replace('_', ' ').lower()}.").format(n=n)
            out.append(_flag("red", code.lower(), what + inc, "pandora"))
        elif code in AMBER_CODES:
            out.append(_flag("amber", "unclear_coordination", f"Pandora's engine found {n} linked accounts spreading the same lure but could not settle it either way.{inc}", "pandora"))
        elif code in OK_CODES:
            out.append(_flag("ok", "no_scam_network", "Pandora's engine checked the posts it sampled and found no scam network behind this token.", "pandora"))
    for f in e.get("findings", []):
        out.append(_flag("red", "scam_program", f, "pandora"))
    if not e.get("findings") and not any(c["verdict"] in RED_CODES and not c.get("weak") for c in e.get("clusters", [])):
        sampled = f" ({e['posts']} posts from {e['accounts']} accounts)" if e.get("posts") and e.get("accounts") else ""
        out.append(_flag("ok", "no_scam_links", f"No scam-program links found: the engine returned no drainer script, fake claim portal, fake reward site or lookalike domain in the posts it sampled{sampled}.", "pandora"))
    return out


# ------------------------------------------------------------------ merge
def build_verdict(mint, vitals, engine=None, mode="live", now=None, thresholds=THRESHOLDS):
    now = now or datetime.now(timezone.utc)
    # Scam-program findings (Pandora engine) lead; CoinGecko on-chain proof follows.
    flags = engine_flags(engine) + onchain_flags(vitals, thresholds)
    order = {"red": 0, "amber": 1, "info": 2, "ok": 3}
    flags.sort(key=lambda f: order[f["level"]])
    reds = [f for f in flags if f["level"] == "red"]
    ambers = [f for f in flags if f["level"] == "amber"]

    core_missing = [k for k in ("first_pool_age_hours", "liquidity_usd", "top10_pct") if vitals.get(k) is None]
    gaps = []
    srcs = vitals.get("sources", {})
    labels = {"first_pool_age_hours": "token/pool age", "liquidity_usd": "liquidity", "top10_pct": "top-10 holder share"}
    for k in core_missing:
        gaps.append(f"No {labels[k]} data from CoinGecko for this token.")
    for ep, s in srcs.items():
        if not s.get("ok") and s.get("error") not in (None, "not_requested"):
            gaps.append(f"CoinGecko {ep} endpoint: {s['error']}.")
    if engine is None or not engine.get("available"):
        gaps.append("Pandora engine scam-program trace not included: " + ((engine or {}).get("reason") or "not run") + ".")

    if reds:
        level = "HIGH_RISK"
    elif len(core_missing) >= 2:
        level = "INCOMPLETE"
    elif ambers:
        level = "CAUTION"
    else:
        level = "NO_RED_FLAGS"

    sym, name = vitals.get("symbol"), vitals.get("name")
    nums = {"price_usd": vitals.get("price_usd"), "fdv_usd": vitals.get("fdv_usd"),
            "liquidity_usd": vitals.get("liquidity_usd"), "volume_h24_usd": vitals.get("volume_h24_usd"),
            "first_pool_age_hours": vitals.get("first_pool_age_hours"), "pool_count": vitals.get("pool_count"),
            "holders_count": (vitals.get("holders") or {}).get("count"), "top10_pct": vitals.get("top10_pct"),
            "top_wallet_pct": vitals.get("top_wallet_pct")}
    verdict = {
        "mint": mint, "symbol": sym, "name": name, "verdict": level, "headline": HEADLINE[level],
        "mode": mode, "generated_at": now.isoformat(), "flags": flags, "numbers": nums, "gaps": gaps,
        "engine": {k: (engine or {}).get(k) for k in ("available", "source", "reason", "query", "posts", "accounts")} | {
            "clusters": [{"verdict": c["verdict"], "account_count": c["account_count"]} for c in (engine or {}).get("clusters", [])]},
        "attribution": ATTRIBUTION, "thresholds": dict(thresholds),
    }
    verdict["card_text"] = render_text(verdict)
    return verdict


# ------------------------------------------------------------------ rendering
def _stamp(d):
    try:
        return datetime.fromisoformat(d["generated_at"]).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except (KeyError, ValueError):
        return "time unknown"


def render_text(d):
    title = f"{d['headline']}" + (f": ${d['symbol']}" if d.get("symbol") else "")
    if d.get("name"):
        title += f" ({d['name']})"
    L = []
    if d.get("mode") == "fixture":
        L += ["OFFLINE DEMO: recorded sample data, not a live scan.", ""]
    L += [f"Pandora's Box verdict - {title}", f"Token mint: {d['mint']}"]
    if d.get("mode") == "live":
        L.append(f"Live scan of CoinGecko Onchain data, {_stamp(d)}")
    L.append("")
    n = d["numbers"]
    L.append("Key numbers: " + " | ".join([
        f"age {ago(n['first_pool_age_hours'])}", f"liquidity {usd(n['liquidity_usd'])}",
        f"top 10 hold {pct(n['top10_pct'])}",
        f"holders {n['holders_count']:,}" if n.get("holders_count") is not None else "holders unknown",
        f"FDV {usd(n['fdv_usd'])}", f"24h volume {usd(n['volume_h24_usd'])}"]))
    L.append("")
    shown = [f for f in d["flags"] if f["level"] != "info"]
    if shown:
        L.append("Why:")
        L += [f"{ICON[f['level']]} {f['text']}" for f in shown]
    else:
        L.append("Why: nothing tripped the red-flag rules on the data available.")
    L += [f"{ICON['info']} {f['text']}" for f in d["flags"] if f["level"] == "info"]
    if d["gaps"]:
        L += ["", "Data gaps:"] + [f"- {g}" for g in d["gaps"]]
    L += ["", d["attribution"], DISCLAIMER]
    return "\n".join(L)


def render_html(d):
    e = html.escape
    rows = "\n".join(f'<li class="{f["level"]}"><span>{ICON[f["level"]]}</span> {e(f["text"])}</li>' for f in d["flags"])
    gaps = "".join(f"<li>{e(g)}</li>" for g in d["gaps"])
    n = d["numbers"]
    stats = [("Age", ago(n["first_pool_age_hours"])), ("Liquidity", usd(n["liquidity_usd"])), ("Top 10 hold", pct(n["top10_pct"])),
             ("Holders", f"{n['holders_count']:,}" if n.get("holders_count") is not None else "unknown"),
             ("FDV", usd(n["fdv_usd"])), ("24h volume", usd(n["volume_h24_usd"]))]
    cells = "".join(f"<div><b>{e(v)}</b><small>{e(k)}</small></div>" for k, v in stats)
    banner = '<p class="demo">OFFLINE DEMO: recorded sample data, not a live scan.</p>' if d.get("mode") == "fixture" else ""
    if d.get("mode") == "live":
        banner = '<p class="live">Live scan of CoinGecko Onchain data, ' + e(_stamp(d)) + '</p>'
    title = f"{e(d['headline'])}" + (f": ${e(d['symbol'])}" if d.get("symbol") else "")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Pandora's Box verdict</title>
<style>body{{font:16px system-ui,sans-serif;background:#0e1116;color:#e8eaed;margin:0;padding:24px}}
.card{{max-width:680px;margin:auto;background:#171b22;border-radius:14px;padding:24px;border:1px solid #2a303a}}
h1{{font-size:22px;margin:0 0 4px}}.mint{{font:12px monospace;color:#8b94a3;word-break:break-all}}
.v-HIGH_RISK h1{{color:#ff5c5c}}.v-CAUTION h1{{color:#ffa94d}}.v-NO_RED_FLAGS h1{{color:#51cf66}}.v-INCOMPLETE h1{{color:#adb5bd}}
.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0}}.stats div{{background:#0e1116;border-radius:8px;padding:10px}}
.stats b{{display:block;font-size:17px}}small{{color:#8b94a3}}ul{{padding-left:0;list-style:none}}li{{margin:8px 0}}
.gaps li{{color:#8b94a3;font-size:14px}}.demo{{background:#3b2f10;color:#ffd43b;padding:8px 12px;border-radius:8px}}.live{{background:#10301c;color:#69db7c;padding:8px 12px;border-radius:8px}}
.badge{{display:inline-block;margin-top:14px;padding:6px 10px;border:1px solid #2a303a;border-radius:8px;color:#e8eaed;text-decoration:none;font-size:13px}}
.disc{{color:#8b94a3;font-size:12px;margin-top:14px}}</style>
<div class="card v-{e(d['verdict'])}">{banner}<h1>Pandora's Box verdict: {title}</h1><div class="mint">{e(d['mint'])}</div>
<div class="stats">{cells}</div><ul>{rows}</ul>{('<p><small>Data gaps</small></p><ul class="gaps">' + gaps + '</ul>') if gaps else ''}
<a class="badge" href="{CG_URL}">Data by CoinGecko</a> <a class="badge" href="https://www.geckoterminal.com?utm_source=pandoras-box&utm_medium=referral">On-chain data provided by GeckoTerminal</a>
<p class="disc">{e(DISCLAIMER)}</p></div></html>"""


# ------------------------------------------------------------------ SimpleX alert wiring
def to_alert_payload(d, receipt=None):
    """Shape a verdict for pandora_sx_alert.post_alert(). Only HIGH_RISK verdicts are alert-worthy there."""
    reds = [f["text"] for f in d["flags"] if f["level"] == "red"]
    p = {"mint": d["mint"], "verdict": d["verdict"], "flags": reds, "symbol": d.get("symbol") or "",
         "source_credit": "Data by CoinGecko (on-chain data provided by GeckoTerminal) https://www.coingecko.com/en/api"}
    if receipt:
        p["receipt"] = receipt
    if d.get("mode") == "fixture":
        p["example"] = True       # recorded sample data is always labelled as an example in the room
    return p


def send_alert(d, live=None):
    """Wire the verdict into pandora_sx_alert.post_alert. Dry by default: it posts only when PANDORA_SX_LIVE=1."""
    from .pandora_sx_alert import post_alert
    return post_alert(to_alert_payload(d), live=live)
