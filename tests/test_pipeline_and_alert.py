import json
import os
import threading
import time
import unittest
from unittest import mock

from helpers import FIX, FAKE_KEY, NOW, mint_of, fixture_client
from pandora_vitals import engine_bridge as eb, pandora_sx_alert as sx, verdict as vd
from pandora_vitals.coingecko import CoinGeckoClient
from pandora_vitals.pipeline import scan
from pandora_vitals.replay import ReplayTransport


class PipelineTests(unittest.TestCase):
    def test_engine_and_coingecko_calls_overlap_in_time(self):
        """All four CoinGecko calls and the engine run at once: total time ~ one call, not the sum."""
        spans, lock = [], threading.Lock()
        inner = ReplayTransport(os.path.join(FIX, "fresh_sketchy"))

        def slow(url, headers, timeout):
            t0 = time.monotonic(); time.sleep(0.25)
            out = inner(url, headers, timeout)
            with lock: spans.append(("cg", t0, time.monotonic()))
            return out

        class SlowEngine:
            name = "file"
            def run(self, q):
                t0 = time.monotonic(); time.sleep(0.25)
                with lock: spans.append(("engine", t0, time.monotonic()))
                return eb.normalize({"clusters": []})

        t = time.monotonic()
        v = scan(mint_of("fresh_sketchy"), client=CoinGeckoClient(api_key=FAKE_KEY, transport=slow), engine=SlowEngine(), now=NOW)
        wall = time.monotonic() - t
        self.assertEqual(len([s for s in spans if s[0] == "cg"]), 4)
        self.assertLess(wall, 0.6)                                    # in sequence it would be >= 1.25 s
        eng = [s for s in spans if s[0] == "engine"][0]
        self.assertTrue(any(s[1] < eng[2] and eng[1] < s[2] for s in spans if s[0] == "cg"))
        self.assertEqual(v["verdict"], "HIGH_RISK")

    def test_engine_gets_symbol_from_coingecko_when_no_query(self):
        seen = []

        class E:
            name = "mcp"
            def run(self, q): seen.append(q); return eb.unavailable("mcp", "test")
        c, _ = fixture_client("fresh_sketchy")
        scan(mint_of("fresh_sketchy"), client=c, engine=E(), now=NOW)
        self.assertEqual(seen, ["FRESHDEMO"])
        seen.clear(); c, _ = fixture_client("fresh_sketchy")
        scan(mint_of("fresh_sketchy"), query="MYTICKER", client=c, engine=E(), now=NOW)
        self.assertEqual(seen, ["MYTICKER"])

    def test_engine_crash_does_not_break_onchain_verdict(self):
        class E:
            name = "mcp"
            def run(self, q): raise RuntimeError("boom")
        c, _ = fixture_client("fresh_sketchy")
        v = scan(mint_of("fresh_sketchy"), client=c, engine=E(), now=NOW)
        self.assertEqual(v["verdict"], "HIGH_RISK")
        self.assertTrue(any("engine error" in g for g in v["gaps"]))

    def test_four_calls_per_scan_then_cache(self):
        c, tr = fixture_client("established")
        scan(mint_of("established"), client=c, now=NOW)
        scan(mint_of("established"), client=c, now=NOW)
        self.assertEqual(len(tr.calls), 4)                            # second scan fully served from the 60 s cache

    def test_no_key_scan_makes_no_calls_and_is_incomplete(self):
        calls = []
        c = CoinGeckoClient(api_key="", transport=lambda *a: calls.append(a))
        v = scan(mint_of("established"), client=c, now=NOW)
        self.assertEqual(calls, []); self.assertEqual(v["verdict"], "INCOMPLETE")

    def test_bad_mint_raises_value_error(self):
        with self.assertRaises(ValueError):
            scan("not-a-mint", client=fixture_client("established")[0])


class EngineBridgeTests(unittest.TestCase):
    def test_normalize_drops_names_and_handles_mcp_envelope(self):
        raw = {"structuredContent": {"query": "$X", "corpus": {"posts": 5, "accounts": 3},
               "clusters": [{"verdict": "SERIAL_PROMOTER_RING", "account_count": 4, "accounts": ["alice", "bob"], "hub": "alice"}]}}
        n = eb.normalize(raw, "mcp")
        self.assertTrue(n["available"]); self.assertNotIn("alice", json.dumps(n)); self.assertEqual(n["clusters"][0]["account_count"], 4)

    def test_junk_and_errors(self):
        self.assertFalse(eb.normalize("nope")["available"])
        self.assertFalse(eb.normalize({"isError": True})["available"])
        self.assertFalse(eb.FileEngine("/does/not/exist.json").run("x")["available"])

    def test_mcp_engine_without_env_or_query_makes_no_request(self):
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network used")):
            self.assertFalse(eb.McpEngine(url="", token="").run("TICK")["available"])
            self.assertIn("ticker", eb.McpEngine(url="http://x", token="t").run("bad;query")["reason"])

    def test_mcp_engine_request_shape(self):
        class R:
            def __enter__(s): return s
            def __exit__(s, *a): return False
            def read(s, n): return json.dumps({"result": {"isError": False, "structuredContent": {"clusters": []}}}).encode()
        with mock.patch("urllib.request.urlopen", return_value=R()) as u:
            out = eb.McpEngine(url="http://engine.invalid/mcp", token="tok").run("$ABC")
        req = u.call_args[0][0]
        self.assertEqual(req.get_header("Authorization"), "Bearer tok")
        self.assertEqual(json.loads(req.data)["params"], {"name": "pandora_scan", "arguments": {"query": "$ABC"}})
        self.assertTrue(out["available"])


class AlertWiringTests(unittest.TestCase):
    def setUp(self):
        os.environ.pop("PANDORA_SX_LIVE", None)

    def verdict(self, name):
        c, _ = fixture_client(name)
        from pandora_vitals.engine_bridge import FileEngine
        return scan(mint_of(name), client=c, engine=FileEngine(os.path.join(FIX, name, "engine.json")), now=NOW, mode="fixture")

    def test_dry_by_default_never_sends(self):
        with mock.patch.object(sx, "_send", side_effect=AssertionError("must not send")):
            r = vd.send_alert(self.verdict("fresh_sketchy"))
        self.assertTrue(r["dry_run"]); self.assertFalse(r["posted"]); self.assertIsNone(r["error"])
        self.assertIn("High risk", r["card"]); self.assertIn("Data by CoinGecko", r["card"])
        self.assertTrue(r["card"].startswith("EXAMPLE ONLY"))          # fixture data is always labelled as an example
        self.assertNotIn("@", r["card"])

    def test_live_only_with_env_and_only_for_high_risk(self):
        v = self.verdict("fresh_sketchy"); v["mode"] = "live"
        with mock.patch.object(sx, "_send", return_value=(True, "")) as s:
            self.assertFalse(vd.send_alert(v)["posted"]); s.assert_not_called()
            os.environ["PANDORA_SX_LIVE"] = "1"
            try:
                self.assertTrue(vd.send_alert(v)["posted"]); self.assertEqual(s.call_count, 1)
                safe = self.verdict("established"); safe["mode"] = "live"
                r = vd.send_alert(safe); self.assertFalse(r["posted"]); self.assertIn("not alert-worthy", r["skipped"])
                self.assertEqual(s.call_count, 1)
            finally:
                os.environ.pop("PANDORA_SX_LIVE", None)

    def test_payload_names_no_accounts(self):
        p = vd.to_alert_payload(self.verdict("fresh_sketchy"))
        self.assertEqual(p["verdict"], "HIGH_RISK"); self.assertLessEqual(len(p["flags"]), 8)
        self.assertNotIn("@", json.dumps(p))


class CliTests(unittest.TestCase):
    def test_fixture_demo_and_missing_key(self):
        import io, contextlib
        from pandora_vitals.cli import main
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = main(["--fixture", "fresh_sketchy", "--json"])
        self.assertEqual(rc, 0); self.assertEqual(json.loads(out.getvalue())["verdict"], "HIGH_RISK")
        os.environ.pop("COINGECKO_API_KEY", None)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = main([mint_of("established")])
        self.assertEqual(rc, 2); self.assertIn("COINGECKO_API_KEY", err.getvalue())


if __name__ == "__main__":
    unittest.main()
