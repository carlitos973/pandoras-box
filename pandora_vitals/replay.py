"""Offline replay transport: serves recorded/sample CoinGecko JSON from a fixture folder.

Used by the unit tests and by ``--fixture`` (an offline demo that is always labelled as sample data).
A fixture folder holds token.json, pools.json, info.json, top_holders.json (any may be missing, which
replays as HTTP 404) and meta.json {"now": "...", "description": "..."}.
"""
import json
import os
import re

_ROUTES = [(re.compile(r"/top_holders(\?|$)"), "top_holders.json"), (re.compile(r"/info(\?|$)"), "info.json"),
           (re.compile(r"/pools(\?|$)"), "pools.json"), (re.compile(r"/tokens/[^/?]+(\?|$)"), "token.json")]


class ReplayTransport:
    def __init__(self, folder, overrides=None):
        self.folder, self.overrides, self.calls = folder, overrides or {}, []

    def __call__(self, url, headers, timeout):
        self.calls.append((url, dict(headers)))
        for rx, fname in _ROUTES:
            if rx.search(url):
                if fname in self.overrides:                      # (status, body) override for error-path tests
                    st, body = self.overrides[fname]
                    return st, (body if isinstance(body, bytes) else json.dumps(body).encode())
                path = os.path.join(self.folder, fname)
                if not os.path.exists(path):
                    return 404, b'{"error":"not found"}'
                with open(path, "rb") as f:
                    return 200, f.read()
        return 404, b"{}"

    def meta(self):
        try:
            with open(os.path.join(self.folder, "meta.json")) as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}
