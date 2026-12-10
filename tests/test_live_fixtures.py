"""Replays of REAL CoinGecko Onchain responses recorded on 2026-12-10 (trimmed to the fields Pandora uses).
JUP is an established token; the other is a token that was about 30 seconds old when recorded."""
import json
import unittest
from datetime import datetime
from helpers import fixture_client, mint_of, FIX
from pandora_vitals.pipeline import scan
from pandora_vitals.engine_bridge import FileEngine
import os


def run(name, engine=False):
    c, tr = fixture_client(name)
    meta = tr.meta()
    eng = FileEngine(os.path.join(FIX, name, "engine.json")) if engine else None
    q = {"live_jup": "JUP", "live_fresh": "ZETH", "live_squeeze": "SQUEEZE"}[name]
    return scan(mint_of(name), query=q, client=c, engine=eng, now=datetime.fromisoformat(meta["now"]), mode="fixture"), c


class LiveRecordingTests(unittest.TestCase):
    def test_jup_established_token(self):
        v, c = run("live_jup")
        n = v["numbers"]
        self.assertEqual(v["symbol"], "JUP")
        self.assertGreater(n["liquidity_usd"], 3_000_000); self.assertGreater(n["holders_count"], 800_000)
        self.assertAlmostEqual(n["top10_pct"], 64.7005, places=3)
        self.assertGreater(n["first_pool_age_hours"], 24 * 365)
        self.assertEqual(v["verdict"], "NO_RED_FLAGS")                  # top-10 share and largest wallet (24.8%) are data only, never flags
        self.assertEqual({f["code"] for f in v["flags"] if f["level"] == "red"}, set())
        self.assertEqual(c.network_calls, 4)

    def test_squeeze_real_vitals_raise_no_flag(self):
        # Real CoinGecko responses for $SQUEEZE (recorded 2026-12-10 02:29 UTC). Liquidity $22,963 is above the $5,000 red line;
        # its largest wallet (28.4%) and top-10 share (54.0%) are data only. The bonding-curve note is information, not a flag.
        v, c = run("live_squeeze")
        n = v["numbers"]
        self.assertEqual(v["symbol"], "Squeeze")
        self.assertEqual(v["verdict"], "NO_RED_FLAGS")
        self.assertEqual([f for f in v["flags"] if f["level"] in ("red", "amber")], [])
        self.assertEqual(n["holders_count"], 1119)
        self.assertAlmostEqual(n["liquidity_usd"], 22962.6, places=1)
        self.assertAlmostEqual(n["top_wallet_pct"], 28.4288, places=3)
        self.assertGreater(n["first_pool_age_hours"], 24 * 365)
        self.assertEqual((n["mint_authority"], n["freeze_authority"], n["developer_holding_pct"]), ("no", "no", 0.0))
        self.assertIn("mint authority off | freeze authority off | developer holds 0.0%", v["card_text"])
        self.assertTrue(any(f["code"] == "bonding_curve" and f["level"] == "info" for f in v["flags"]))
        self.assertEqual(c.network_calls, 4)

    def test_fresh_token_with_empty_holder_data(self):
        v, _ = run("live_fresh")
        self.assertEqual(v["verdict"], "HIGH_RISK")
        self.assertEqual({f["code"] for f in v["flags"] if f["level"] == "red"}, {"very_new", "thin_liquidity"})
        self.assertIsNone(v["numbers"]["top10_pct"])                    # CoinGecko had no holder data yet: shown as a gap, not guessed
        self.assertFalse(any("top-10" in g for g in v["gaps"]))
        self.assertTrue(any(f["code"] == "bonding_curve" for f in v["flags"]))

    def test_jup_with_real_engine_result_shows_no_posting_cluster(self):
        # Real engine output included a posting-pattern cluster. It is dropped from display; only scam-program findings show.
        v, _ = run("live_jup", engine=True)
        self.assertEqual(v["verdict"], "NO_RED_FLAGS")
        codes = {f["code"] for f in v["flags"]}
        self.assertNotIn("unconfirmed_cluster", codes)
        self.assertFalse({c for c in codes if "cluster" in c or "serial" in c or "sybil" in c})
        self.assertIn("no_scam_links", codes)
        self.assertFalse([g for g in v["gaps"] if "engine" in g.lower()])

    def test_fresh_token_with_real_engine_result_finding_nothing(self):
        v, _ = run("live_fresh", engine=True)
        self.assertEqual(v["verdict"], "HIGH_RISK")
        texts = " ".join(f["text"] for f in v["flags"])
        self.assertIn("No scam-program links found", texts)
        self.assertFalse([g for g in v["gaps"] if "engine" in g.lower()])

    def test_live_fixtures_carry_no_key_or_socials(self):
        for name in ("live_jup", "live_fresh"):
            for f in os.listdir(os.path.join(FIX, name)):
                with open(os.path.join(FIX, name, f)) as fh:
                    text = fh.read().lower()
                for bad in ("cg-", "pbx_", "twitter", "telegram", "discord", "api_key", "x-cg-pro"):
                    self.assertNotIn(bad, text, f"{name}/{f}")


if __name__ == "__main__":
    unittest.main()
