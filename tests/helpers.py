import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FIX = os.path.join(ROOT, "tests", "fixtures")
NOW = datetime.fromisoformat("2026-12-09T20:00:00+00:00")
FAKE_KEY = "test-key-NOT-REAL-0123456789"

from pandora_vitals.coingecko import CoinGeckoClient          # noqa: E402
from pandora_vitals.replay import ReplayTransport             # noqa: E402


def fixture_client(name, overrides=None, **kw):
    tr = ReplayTransport(os.path.join(FIX, name), overrides)
    return CoinGeckoClient(api_key=FAKE_KEY, transport=tr, **kw), tr


def mint_of(name):
    return ReplayTransport(os.path.join(FIX, name)).meta()["mint"]
