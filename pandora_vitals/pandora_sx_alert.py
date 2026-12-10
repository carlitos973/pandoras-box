"""Pandora Receipts: post a short plain-English alert card to the SimpleX group "Pandora Receipts".

NEW MODULE, written Dec 9 2026 for the Long Tail Solana hackathon (AI Agents track). Built after Dec 1 2026.
Separate from the engine: nothing in the engine imports this file, and importing it does nothing. To use it,
the engine (or any script) calls:

    from pandora_sx_alert import post_alert
    post_alert({"mint": "<token mint>", "verdict": "FAKE_CLAIM_PORTAL",
                "flags": ["34 posts, 27 accounts and 4 domains in one fake claim-portal network"], "symbol": "TOKEN"})

Safety defaults:
  * Sending is OFF unless the environment has PANDORA_SX_LIVE=1. Otherwise post_alert() only formats the card
    (dry run) and returns it.
  * post_alert() never raises, so a SimpleX problem can't break a scan. It returns a result dict.
  * Cards never name accounts or handles: only the token mint, the verdict and short flags.
  * Only alert-worthy verdicts are posted. LEGITIMATE / UNCLEAR / unknown verdicts are skipped.
  * Same mint+verdict is posted once per 6 hours, at most 20 cards per hour.

Where it posts: the local SimpleX bot CLI "Pandora's Box" (service pandora-sx-cli on the Hetzner server) over its
WebSocket API at ws://127.0.0.1:5313. Env overrides: PANDORA_SX_WS (default ws://127.0.0.1:5313),
PANDORA_SX_GROUP_ID (default 1 = "Pandora Receipts"). No secrets are used or logged.
"""
import json
import os
import re
import time
import threading

GROUP_NAME = "Pandora Receipts"
MAX_FLAGS = 5
MAX_FLAG_LEN = 140
DEDUPE_SECONDS = 6 * 3600
MAX_PER_HOUR = 20

# Plain-English names for the engine's verdict codes (cabal_detect.VERDICT_HEADERS) and scam-program verdicts.
# Internal codes are unchanged; only the displayed words are. Every displayed line speaks to the scam program.
VERDICT_TEXT = {
    "SERIAL_PROMOTER_RING": ("🚨", "Coordinated scam campaign: linked accounts running the same scam script across tokens"),
    "SYBIL_RING":           ("🚨", "Coordinated scam campaign: many linked accounts spreading the same lure"),
    "DRAINER":              ("🚨", "Wallet drainer: connecting a wallet can empty it"),
    "WALLET_DRAINER":       ("🚨", "Wallet drainer: connecting a wallet can empty it"),
    "FAKE_CLAIM_PORTAL":    ("🚨", "Fake claim portal: a lookalike site built to steal wallet access"),
    "FAKE_REWARD_SITE":     ("🚨", "Fake reward site: a \"get paid\" page built to drain wallets"),
    "LOOKALIKE_DOMAIN":     ("🚨", "Lookalike domain: a typo copy of a real project's site"),
    "SCAM":                 ("🚨", "Scam program detected"),
    # Dec 2026: merged verdict from pandora_vitals (CoinGecko on-chain vitals + Pandora engine)
    "HIGH_RISK":            ("🚨", "High risk: scam-program signals backed by on-chain red flags (age, liquidity, holder concentration)"),
    "CAUTION":              ("⚠️", "Caution: on-chain warning signs"),
}
# Verdicts that get posted. Caution and anything unknown are not alert-worthy.
ALERT_VERDICTS = set(VERDICT_TEXT) - {"CAUTION"}


_BASE58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
_lock = threading.Lock()
_sent = {}          # (mint, verdict) -> time
_recent = []        # times of recent posts


def _clean(s, n):
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", str(s or "")).strip()
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def format_card(verdict, example=False):
    """Return the alert card text for one Pandora verdict dict.

    Keys: mint (token mint address), verdict (code), flags (list of short strings), optional symbol, receipt (URL),
    example (bool), source_credit (data attribution line, e.g. "Data by CoinGecko ..."). Set example=True (or verdict["example"]) to label the card as EXAMPLE data."""
    v = dict(verdict or {})
    example = bool(example or v.get("example"))
    code = str(v.get("verdict") or "").upper()
    icon, words = VERDICT_TEXT.get(code, ("⚠️", _clean(code.replace("_", " ").capitalize(), 80) or "Flagged"))
    mint = str(v.get("mint") or "").strip()
    if not _BASE58.match(mint):
        mint = "(mint not available)" if not mint else "(invalid mint)"
    flags = [_clean(f, MAX_FLAG_LEN) for f in (v.get("flags") or []) if _clean(f, 1)][:MAX_FLAGS]
    lines = []
    if example:
        lines.append("EXAMPLE ONLY, NOT A REAL ALERT. Sample data to show the card format.")
        lines.append("")
    lines.append(f"{icon} Pandora's Box scam alert" + (f": {_clean(v['symbol'], 20)}" if v.get("symbol") else ""))
    lines.append(f"Token mint: {mint}")
    lines.append(f"Verdict: {words}")
    if flags:
        lines.append("Why it was flagged:")
        lines += [f"• {f}" for f in flags]
    if v.get("receipt"):
        lines.append(f"Receipt: {_clean(v['receipt'], 200)}")
    if v.get("source_credit"):
        lines.append(_clean(v["source_credit"], 200))
    return "\n".join(lines)


def _rate_ok(mint, code):
    now = time.time()
    with _lock:
        _recent[:] = [t for t in _recent if now - t < 3600]
        if now - _sent.get((mint, code), 0) < DEDUPE_SECONDS:
            return False, "duplicate (same mint and verdict posted in the last 6 hours)"
        if len(_recent) >= MAX_PER_HOUR:
            return False, "rate limit (20 cards per hour)"
        _sent[(mint, code)] = now
        _recent.append(now)
    return True, ""


def _send(text, timeout=20):
    from websockets.sync.client import connect   # lazy: importing this module needs no dependency
    url = os.environ.get("PANDORA_SX_WS", "ws://127.0.0.1:5313")
    gid = int(os.environ.get("PANDORA_SX_GROUP_ID", "1"))
    cmd = f"/_send #{gid} json " + json.dumps([{"msgContent": {"type": "text", "text": text}}])
    with connect(url, max_size=None, open_timeout=timeout) as ws:
        ws.send(json.dumps({"corrId": "pxa1", "cmd": cmd}))
        end = time.time() + timeout
        while time.time() < end:
            m = json.loads(ws.recv(timeout=max(0.1, end - time.time())))
            if m.get("corrId") == "pxa1":
                r = m.get("resp", m)
                if r.get("type") == "newChatItems":
                    return True, ""
                return False, str(r.get("type") or "unexpected reply")
    return False, "timeout"


def post_alert(verdict, example=False, live=None):
    """Format and (only if live) post one alert card. Never raises.

    Returns {"posted": bool, "dry_run": bool, "card": str, "skipped": reason or None, "error": reason or None}."""
    out = {"posted": False, "dry_run": True, "card": "", "skipped": None, "error": None}
    try:
        v = dict(verdict or {})
        example = bool(example or v.get("example"))
        out["card"] = format_card(v, example=example)
        live = (os.environ.get("PANDORA_SX_LIVE") == "1") if live is None else bool(live)
        out["dry_run"] = not live
        code = str(v.get("verdict") or "").upper()
        if code not in ALERT_VERDICTS and not example:
            out["skipped"] = f"verdict {code or 'none'} is not alert-worthy"
            return out
        if not live:
            out["skipped"] = "dry run (PANDORA_SX_LIVE is not 1)"
            return out
        if not example:
            ok, why = _rate_ok(str(v.get("mint") or ""), code)
            if not ok:
                out["skipped"] = why
                return out
        ok, why = _send(out["card"])
        out["posted"], out["error"] = ok, (None if ok else why)
    except Exception as e:   # never break the caller
        out["error"] = f"{type(e).__name__}: {_clean(e, 160)}"
    return out


if __name__ == "__main__":
    # Command line: print (dry run) or send the labeled EXAMPLE card. Send needs PANDORA_SX_LIVE=1.
    import sys
    sample = {"example": True, "symbol": "EXAMPLE", "mint": "So11111111111111111111111111111111111111112",
              "verdict": "FAKE_CLAIM_PORTAL",
              "flags": ["EXAMPLE DATA: 34 posts, 27 accounts and 4 domains in one fake claim-portal network",
                        "EXAMPLE DATA: the same claim-portal script hit 7 tokens within 21 seconds"]}
    r = post_alert(sample, live=("--send" in sys.argv) and os.environ.get("PANDORA_SX_LIVE") == "1")
    print(r["card"]); print({k: v for k, v in r.items() if k != "card"})
