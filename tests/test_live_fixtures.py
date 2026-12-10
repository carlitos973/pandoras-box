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
    q = {"live_jup": "JUP", "live_fresh": "ZETH"}[name]
    return scan(mint_of(name), query=q, client=c, engine=eng, now=datetime.fromisoformat(meta["now"]), mode="fixture"), c


class LiveRecordingTests(unittest.TestCase):
    def test_jup_established_token(self):
        v, c = run("live_jup")
        n = v["numbers"]
        self.assertEqual(v["symbol"], "JUP")
        self.assertGreater(n["liquidity_usd"], 3_000_000); self.assertGreater(n["holders_count"], 800_000)
        self.assertAlmostEqual(n["top10_pct"], 64.7005, places=3)
        self.assertGreater(n["first_pool_age_hours"], 24 * 365)
        self.assertEqual(v["verdict"], "CAUTION")                       # no red flags; top-10 over 50% and one wallet over 20% are amber
        self.assertEqual({f["code"] for f in v["flags"] if f["level"] == "red"}, set())
        self.assertEqual(c.network_calls, 4)

    def test_fresh_token_with_empty_holder_data(self):
        v, _ = run("live_fresh")
        self.assertEqual(v["verdict"], "HIGH_RISK")
        self.assertEqual({f["code"] for f in v["flags"] if f["level"] == "red"}, {"very_new", "thin_liquidity"})
        self.assertIsNone(v["numbers"]["top10_pct"])                    # CoinGecko had no holder data yet: shown as a gap, not guessed
        self.assertTrue(any("top-10" in g for g in v["gaps"]))
        self.assertTrue(any(f["code"] == "bonding_curve" for f in v["flags"]))

    def test_jup_with_real_engine_result_is_unconfirmed_not_a_scam_network(self):
        # Real engine output: 4 accounts posted identical copy, but the engine's own gate called the evidence too weak.
        v, _ = run("live_jup", engine=True)
        self.assertEqual(v["verdict"], "CAUTION")
        codes = {f["code"]: f for f in v["flags"]}
        self.assertEqual(codes["unconfirmed_cluster"]["level"], "amber")
        self.assertIn("not a confirmed scam network", codes["unconfirmed_cluster"]["text"])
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
