import json
import unittest
from helpers import NOW, FAKE_KEY, mint_of, fixture_client
from pandora_vitals import verdict as vd
from pandora_vitals.engine_bridge import FileEngine, normalize
from pandora_vitals.pipeline import scan
from pandora_vitals.vitals import build_vitals
import os
from helpers import FIX


def run(name, engine=True, **kw):
    c, _ = fixture_client(name, **kw)
    eng = FileEngine(os.path.join(FIX, name, "engine.json")) if engine else None
    return scan(mint_of(name), client=c, engine=eng, now=NOW, mode="fixture")


def codes(v, level=None):
    return {f["code"] for f in v["flags"] if level in (None, f["level"])}


class VerdictTests(unittest.TestCase):
    def test_fresh_token_is_high_risk_with_the_headline_flags(self):
        v = run("fresh_sketchy")
        self.assertEqual(v["verdict"], "HIGH_RISK")
        self.assertTrue({"very_new", "thin_liquidity", "scam_program"} <= codes(v, "red"))
        self.assertIn("38 minutes", v["card_text"]); self.assertIn("$3,240", v["card_text"]); self.assertNotIn("78.4%", v["card_text"])   # top-10 share is not shown on the card
        self.assertIn("Data by CoinGecko", v["card_text"])

    def test_established_token_has_no_red_flags(self):
        v = run("established")
        self.assertEqual(v["verdict"], "NO_RED_FLAGS")
        self.assertEqual(codes(v, "red") | codes(v, "amber"), set())
        self.assertIn("does not mean safe", v["card_text"])

    def test_partial_data_degrades_gracefully(self):
        v = run("partial", engine=False)
        self.assertEqual(v["verdict"], "CAUTION")
        self.assertFalse(any("top-10" in g for g in v["gaps"]))        # holder concentration is data only, never a gap or flag
        self.assertTrue(any("info endpoint" in g for g in v["gaps"]))
        self.assertTrue(any("engine" in g for g in v["gaps"]))

    def test_all_endpoints_failing_is_incomplete_not_clean(self):
        ov = {f: (500, b"{}") for f in ("token.json", "pools.json", "info.json", "top_holders.json")}
        v = run("established", engine=False, overrides=ov)
        self.assertEqual(v["verdict"], "INCOMPLETE")
        self.assertIn("NOT ENOUGH DATA", v["card_text"])
        self.assertNotIn("NO RED FLAGS", v["card_text"])

    def test_engine_red_flag_alone_makes_high_risk(self):
        c, _ = fixture_client("established")
        eng = normalize({"clusters": [{"verdict": "FAKE_CLAIM_PORTAL", "account_count": 9, "accounts": ["@someone"]}]})

        class E:
            name = "file"
            def run(self, q): return eng
        v = scan(mint_of("established"), client=c, engine=E(), now=NOW)
        self.assertEqual(v["verdict"], "HIGH_RISK"); self.assertNotIn("someone", json.dumps(v))

    def test_posting_pattern_clusters_are_never_displayed_or_scored(self):
        # Carlos's standing rule: Pandora's Box is framed around scam programs, never posting patterns.
        for code in ("SERIAL_PROMOTER_RING", "SYBIL_RING", "UNCLEAR"):
            c, _ = fixture_client("established")
            eng = normalize({"clusters": [{"verdict": code, "account_count": 4, "publish_gate_reasons": ["weak"]}]})

            class E:
                name = "file"
                def run(self, q): return eng
            v = scan(mint_of("established"), client=c, engine=E(), now=NOW)
            self.assertEqual(v["verdict"], "NO_RED_FLAGS", code)
            self.assertFalse([f for f in v["flags"] if f["source"] == "pandora" and f["code"] != "no_scam_links"], code)
            self.assertIn("No scam-program links found", v["card_text"])

    def thresholds(self, **vitals):
        base = {"first_pool_age_hours": 100, "liquidity_usd": 1e6, "top10_pct": 10, "holders": {"count": 5000}}
        base.update(vitals)
        return codes({"flags": vd.onchain_flags(base)}, "red"), codes({"flags": vd.onchain_flags(base)}, "amber")

    def test_threshold_boundaries(self):
        self.assertIn("very_new", self.thresholds(first_pool_age_hours=1.99)[0])
        self.assertNotIn("very_new", self.thresholds(first_pool_age_hours=2.0)[0])
        self.assertIn("new", self.thresholds(first_pool_age_hours=2.0)[1])
        self.assertIn("thin_liquidity", self.thresholds(liquidity_usd=4999.99)[0])
        self.assertNotIn("thin_liquidity", self.thresholds(liquidity_usd=5000)[0])
        self.assertIn("mint_authority", self.thresholds(mint_authority="yes")[0])
        self.assertIn("honeypot", self.thresholds(is_honeypot="yes")[0])
        self.assertEqual(self.thresholds(), (set(), set()))      # healthy numbers raise nothing

    def test_top10_concentration_alone_never_raises_a_flag(self):
        for pct in (0, 27.6, 50.01, 64.7, 65.01, 78.4, 95, 100):
            red, amber = self.thresholds(top10_pct=pct)
            self.assertEqual((red, amber), (set(), set()), pct)
        v = run("fresh_sketchy")                                        # 78.4% top-10 in the fixture
        self.assertTrue({"concentrated", "fairly_concentrated"}.isdisjoint(codes(v, "red") | codes(v, "amber")))
        self.assertNotIn("top 10", v["card_text"].lower())
        self.assertNotIn("Top 10", vd.render_html(v))

    def test_one_wallet_and_liquidity_above_5k_never_raise_a_flag(self):
        for tw in (5, 20.01, 28.4, 60, 99):
            self.assertEqual(self.thresholds(top_wallet_pct=tw), (set(), set()), tw)
        for liq in (5000, 12_000, 22_962, 24_999.99, 25_000):
            self.assertEqual(self.thresholds(liquidity_usd=liq), (set(), set()), liq)
        self.assertIn("thin_liquidity", self.thresholds(liquidity_usd=4999.99)[0])   # the $5,000 red line stays
        self.assertIn("dev_holding", self.thresholds(developer_holding_pct=20.01)[1])  # developer over 20% stays amber
        self.assertNotIn("dev_holding", self.thresholds(developer_holding_pct=20)[1])
        self.assertFalse([k for k in vd.THRESHOLDS if "top_wallet" in k or "liquidity_amber" in k])

    def test_only_age_and_liquidity_are_coingecko_red_numbers(self):
        self.assertEqual({k for k in vd.THRESHOLDS if k.endswith("_red_hours") or k.endswith("_red_usd") or "red" in k}, {"age_red_hours", "liquidity_red_usd"})
        self.assertFalse([k for k in vd.THRESHOLDS if "top10" in k])

    def test_missing_numbers_never_raise_flags(self):
        self.assertEqual(vd.onchain_flags({}), [])

    def test_html_card_escapes_and_has_badge(self):
        v = run("fresh_sketchy")
        v["name"] = "<script>alert(1)</script>"; v["symbol"] = "X<b>"
        v["flags"].append({"level": "red", "code": "x", "text": "<img src=x onerror=1>", "source": "coingecko"})
        h = vd.render_html(v)
        self.assertNotIn("<script>alert(1)", h); self.assertNotIn("<img src=x", h)
        self.assertIn("Data by CoinGecko", h); self.assertIn("coingecko.com/en/api", h)
        self.assertIn("OFFLINE DEMO", h)

    def test_key_never_appears_in_output(self):
        v = run("fresh_sketchy")
        self.assertNotIn(FAKE_KEY, json.dumps(v, default=str))

    def test_vitals_dedupes_pools_and_lists_missing(self):
        c, _ = fixture_client("established")
        from pandora_vitals.coingecko import CoinGeckoClient
        raw = c.fetch_all(mint_of("established"))
        v = build_vitals(raw, now=NOW)
        self.assertEqual(v["pool_count"], 2)                          # pool in token.included and pools.json counted once
        self.assertAlmostEqual(v["first_pool_age_hours"], (NOW - __import__("datetime").datetime.fromisoformat("2025-06-14T10:00:00+00:00")).total_seconds() / 3600, 2)
        self.assertEqual(v["missing"], [])
        self.assertEqual(v["top10_source"], "info.holders.distribution_percentage.top_10")
        vp = build_vitals({}, now=NOW)
        self.assertIn("liquidity_usd", vp["missing"])


if __name__ == "__main__":
    unittest.main()
