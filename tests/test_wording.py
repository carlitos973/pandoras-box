"""Displayed wording must speak to scam programs: no promotion / pumper / shill framing anywhere a user sees."""
import os
import re
import unittest
from helpers import NOW, FIX, mint_of, fixture_client
from pandora_vitals import pandora_sx_alert as sx, verdict as vd
from pandora_vitals.engine_bridge import FileEngine
from pandora_vitals.pipeline import scan

BANNED = re.compile(r"promot|pumper|\bpump\b|shill|raid(?!ers\b)|chatter|posting[ -]?(cluster|pattern)|coordinated[ -]?(posting|cluster)|fake[ -]?engagement", re.I)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def card_for(fx):
    c, _ = fixture_client(fx)
    return scan(mint_of(fx), client=c, engine=FileEngine(os.path.join(FIX, fx, "engine.json")), now=NOW, mode="fixture")


class WordingTests(unittest.TestCase):
    def test_alert_verdict_text(self):
        for code, (_, words) in sx.VERDICT_TEXT.items():
            self.assertIsNone(BANNED.search(words), code)
        self.assertIn("FAKE_REWARD_SITE", sx.VERDICT_TEXT)
        self.assertNotIn("CAUTION", sx.ALERT_VERDICTS)

    def test_verdict_cards(self):
        for fx in ("fresh_sketchy", "established", "partial", "live_jup", "live_fresh"):
            v = card_for(fx)
            self.assertIsNone(BANNED.search(v["card_text"]), fx)
            self.assertIsNone(BANNED.search(vd.render_html(v)), fx)
            self.assertIsNone(BANNED.search(send_card(v)), fx)

    def test_readme(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            text = f.read().replace("PumpSwap", "")          # a DEX name, not framing
        self.assertIsNone(BANNED.search(text))
        self.assertIn("docs/pandora-receipts-logo.jpg", text)
        self.assertLess(text.index("## Receipts"), text.index("## CoinGecko Onchain Vitals"))


def send_card(v):
    return sx.format_card(vd.to_alert_payload(v))


if __name__ == "__main__":
    unittest.main()
