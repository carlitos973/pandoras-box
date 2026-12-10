import json
import unittest
from helpers import FAKE_KEY, mint_of, fixture_client
from pandora_vitals import coingecko as cg


class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t


class ClientTests(unittest.TestCase):
    def test_no_key_means_no_network_call(self):
        calls = []
        c = cg.CoinGeckoClient(api_key="", transport=lambda *a: calls.append(a) or (200, b"{}"))
        r = c.token(mint_of("established"))
        self.assertFalse(r.ok); self.assertEqual(r.error, "no_api_key"); self.assertEqual(calls, [])

    def test_key_from_environment(self):
        import os
        old = os.environ.get("COINGECKO_API_KEY")
        os.environ["COINGECKO_API_KEY"] = FAKE_KEY
        try:
            self.assertTrue(cg.CoinGeckoClient().has_key)
        finally:
            os.environ.pop("COINGECKO_API_KEY", None)
            if old: os.environ["COINGECKO_API_KEY"] = old

    def test_urls_header_and_params(self):
        c, tr = fixture_client("fresh_sketchy")
        m = mint_of("fresh_sketchy")
        self.assertTrue(c.token(m).ok); self.assertTrue(c.pools(m).ok)
        self.assertTrue(c.info(m).ok); self.assertTrue(c.top_holders(m, 500).ok)
        urls = [u for u, _ in tr.calls]
        base = "https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/" + m
        self.assertEqual(urls[0], base + "?include=top_pools&include_composition=true")
        self.assertEqual(urls[1], base + "/pools")
        self.assertEqual(urls[2], base + "/info")
        self.assertEqual(urls[3], base + "/top_holders?holders=40")      # capped at 40
        for _, h in tr.calls:
            self.assertEqual(h["x-cg-pro-api-key"], FAKE_KEY)

    def test_cache_60_seconds(self):
        clk = Clock()
        c, tr = fixture_client("established", clock=clk)
        m = mint_of("established")
        a = c.info(m); clk.t = 59.9; b = c.info(m)
        self.assertFalse(a.cached); self.assertTrue(b.cached); self.assertEqual(len(tr.calls), 1)
        clk.t = 60.1; d = c.info(m)
        self.assertFalse(d.cached); self.assertEqual(len(tr.calls), 2)

    def test_404_cached_but_other_errors_not(self):
        c, tr = fixture_client("partial")
        m = mint_of("partial")
        self.assertEqual(c.info(m).error, "not_found"); c.info(m)
        self.assertEqual(len(tr.calls), 1)
        c2, tr2 = fixture_client("established", overrides={"info.json": (429, b"{}")})
        self.assertEqual(c2.info(m).error, "rate_limited"); c2.info(m)
        self.assertEqual(len(tr2.calls), 2)

    def test_error_statuses(self):
        m = mint_of("established")
        for st, text in [(401, "unauthorized"), (403, "forbidden"), (500, "http_500")]:
            c, _ = fixture_client("established", overrides={"info.json": (st, b"{}")})
            r = c.info(m); self.assertFalse(r.ok); self.assertIn(text, r.error)

    def test_bad_json_and_network_errors_never_raise(self):
        m = mint_of("established")
        c, _ = fixture_client("established", overrides={"info.json": (200, b"<html>")})
        self.assertEqual(c.info(m).error, "bad_json")
        c, _ = fixture_client("established", overrides={"info.json": (200, b"[1,2]")})
        self.assertEqual(c.info(m).error, "unexpected_shape")

        def boom(*a): raise TimeoutError("took too long https://x?key=" + FAKE_KEY)
        c = cg.CoinGeckoClient(api_key=FAKE_KEY, transport=boom)
        r = c.info(m)
        self.assertEqual(r.error, "network_error:TimeoutError")
        self.assertNotIn(FAKE_KEY, repr(r) + str(r.error))

    def test_bad_addresses_rejected_before_any_call(self):
        c, tr = fixture_client("established")
        for bad in ["", "abc", "../../etc/passwd", "0" * 44, "a/b" * 12, None]:
            with self.assertRaises(ValueError):
                c.token(bad)
        self.assertEqual(tr.calls, [])

    def test_fetch_all_makes_four_calls(self):
        c, tr = fixture_client("established")
        out = c.fetch_all(mint_of("established"))
        self.assertEqual(set(out), {"token", "pools", "info", "top_holders"})
        self.assertEqual(len(tr.calls), 4)


if __name__ == "__main__":
    unittest.main()
