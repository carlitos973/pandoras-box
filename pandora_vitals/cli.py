"""Command line: python -m pandora_vitals <solana-mint> [options]"""
import argparse
import json
import os
import sys
from datetime import datetime

from .coingecko import CoinGeckoClient
from .engine_bridge import FileEngine, McpEngine, NullEngine
from .pipeline import scan
from .replay import ReplayTransport
from .verdict import render_html, send_alert

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(os.path.dirname(HERE), "tests", "fixtures")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pandora_vitals", description="CoinGecko Onchain Vitals & AI Verdict for Pandora's Box (Solana)")
    ap.add_argument("mint", nargs="?", help="Solana token mint address (not needed with --fixture)")
    ap.add_argument("--query", help="ticker or project name for the Pandora engine's social scan")
    ap.add_argument("--engine", choices=["none", "file", "mcp"], default="none",
                    help="none (default), file (--engine-file saved pandora_scan JSON), mcp (PANDORA_MCP_URL/TOKEN; paid engine call)")
    ap.add_argument("--engine-file")
    ap.add_argument("--fixture", help="offline demo: replay recorded sample data from tests/fixtures/<name> (no key, no network)")
    ap.add_argument("--json", action="store_true", help="print the full verdict as JSON")
    ap.add_argument("--html", metavar="FILE", help="also write the verdict card as an HTML file")
    ap.add_argument("--alert", action="store_true", help="hand the verdict to pandora_sx_alert.post_alert (dry run unless PANDORA_SX_LIVE=1)")
    a = ap.parse_args(argv)

    now, mode, mint = None, "live", a.mint
    if a.fixture:
        folder = a.fixture if os.path.isdir(a.fixture) else os.path.join(FIXTURES, a.fixture)
        if not os.path.isdir(folder):
            print(f"fixture not found: {a.fixture}", file=sys.stderr)
            return 2
        tr = ReplayTransport(folder)
        meta = tr.meta()
        now = datetime.fromisoformat(meta["now"].replace("Z", "+00:00")) if meta.get("now") else None
        mint = mint or meta.get("mint")
        client, mode = CoinGeckoClient(api_key="fixture-not-a-real-key", transport=tr), "fixture"
    else:
        client = CoinGeckoClient()
        if not client.has_key:
            print("COINGECKO_API_KEY is not set. Set it (see .env.example) or try the offline demo: --fixture fresh_sketchy", file=sys.stderr)
            return 2
    if not mint:
        ap.error("a Solana token mint address is required")

    if a.engine == "file":
        if not a.engine_file:
            ap.error("--engine file needs --engine-file")
        engine = FileEngine(a.engine_file)
    elif a.engine == "mcp":
        engine = McpEngine()
    else:
        engine = NullEngine()
    if a.fixture and a.engine == "none":
        ef = os.path.join(folder, "engine.json")
        if os.path.exists(ef):
            engine = FileEngine(ef)

    try:
        v = scan(mint, query=a.query, client=client, engine=engine, now=now, mode=mode)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(v, indent=2, default=str) if a.json else v["card_text"])
    if a.html:
        with open(a.html, "w", encoding="utf-8") as f:
            f.write(render_html(v))
        print(f"\n(wrote {a.html})", file=sys.stderr)
    if a.alert:
        r = send_alert(v)
        print(f"\nalert: posted={r['posted']} dry_run={r['dry_run']} skipped={r['skipped']} error={r['error']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
