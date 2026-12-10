"""CoinGecko Onchain client for Pandora's Box (Solana).

Built Dec 2026 for the Long Tail Solana hackathon. Standard library only.

* Key comes from the environment variable COINGECKO_API_KEY and is sent in the header
  ``x-cg-pro-api-key`` to https://pro-api.coingecko.com/api/v3. The key is never logged,
  never put in an error message and never stored on a result.
* Every successful response is cached for 60 seconds (per URL), so repeated scans of the same
  token stay fast and use few API calls. "Not found" answers (404) are cached too.
* Nothing raises on a network or API problem: every call returns a ``CGResponse`` with ``ok``,
  ``status``, ``data`` and a short ``error`` string, so a missing endpoint never breaks a scan.
* With no key set, no network call is made at all (``error == "no_api_key"``).
"""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://pro-api.coingecko.com/api/v3"
NETWORK = "solana"
CACHE_TTL = 60            # seconds
MAX_HOLDERS = 40          # top_holders is capped at 40
KEY_ENV = "COINGECKO_API_KEY"
KEY_HEADER = "x-cg-pro-api-key"

_BASE58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def is_solana_address(s):
    return bool(isinstance(s, str) and _BASE58.match(s.strip()))


class CGResponse:
    """Result of one CoinGecko call. ``data`` is the decoded JSON (or None)."""
    __slots__ = ("endpoint", "ok", "status", "data", "error", "cached")

    def __init__(self, endpoint, ok, status=None, data=None, error=None, cached=False):
        self.endpoint, self.ok, self.status = endpoint, ok, status
        self.data, self.error, self.cached = data, error, cached

    def __repr__(self):
        return f"CGResponse({self.endpoint!r}, ok={self.ok}, status={self.status}, error={self.error!r}, cached={self.cached})"


def _default_transport(url, headers, timeout):
    """Return (status, body_bytes). HTTP errors come back as a status, not an exception."""
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(5_000_000)
    except urllib.error.HTTPError as e:
        try:
            body = e.read(200_000)
        except Exception:
            body = b""
        return e.code, body


class CoinGeckoClient:
    def __init__(self, api_key=None, base_url=None, ttl=CACHE_TTL, timeout=15,
                 transport=None, clock=time.monotonic):
        self._key = (api_key if api_key is not None else os.environ.get(KEY_ENV, "")).strip()
        self.base_url = (base_url or os.environ.get("COINGECKO_BASE_URL") or BASE_URL).rstrip("/")
        self.ttl, self.timeout = ttl, timeout
        self._transport = transport or _default_transport
        self._clock = clock
        self._cache = {}
        self._lock = threading.Lock()
        self.network_calls = 0   # how many requests actually left this process (cache hits don't count)

    @property
    def has_key(self):
        return bool(self._key)

    # ---------------------------------------------------------------- core
    def _get(self, endpoint, path, params=None):
        if not self._key:
            return CGResponse(endpoint, False, error="no_api_key")
        url = self.base_url + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        now = self._clock()
        with self._lock:
            hit = self._cache.get(url)
            if hit and now - hit[0] < self.ttl:
                r = hit[1]
                return CGResponse(endpoint, r.ok, r.status, r.data, r.error, cached=True)
        try:
            with self._lock:
                self.network_calls += 1
            status, body = self._transport(url, {KEY_HEADER: self._key, "Accept": "application/json"}, self.timeout)
        except Exception as e:      # timeouts, DNS, TLS... never include the URL/headers in the message
            return CGResponse(endpoint, False, error=f"network_error:{type(e).__name__}")
        res = self._interpret(endpoint, status, body)
        if res.ok or res.status == 404:
            with self._lock:
                self._cache[url] = (self._clock(), res)
        return res

    @staticmethod
    def _interpret(endpoint, status, body):
        if status == 200:
            try:
                data = json.loads(body.decode("utf-8", "replace"))
            except ValueError:
                return CGResponse(endpoint, False, status, error="bad_json")
            if not isinstance(data, dict):
                return CGResponse(endpoint, False, status, error="unexpected_shape")
            return CGResponse(endpoint, True, status, data)
        reasons = {401: "unauthorized (check the API key)", 403: "forbidden (plan or key not allowed for this endpoint)",
                   404: "not_found", 429: "rate_limited"}
        return CGResponse(endpoint, False, status, error=reasons.get(status, f"http_{status}"))

    def _addr(self, addr):
        addr = (addr or "").strip()
        if not is_solana_address(addr):
            raise ValueError("not a Solana token mint address (expected base58, 32-44 characters)")
        return addr

    # ----------------------------------------------------------- endpoints
    def token(self, addr):
        """/onchain/networks/solana/tokens/{addr}?include=top_pools&include_composition=true"""
        a = self._addr(addr)
        return self._get("token", f"/onchain/networks/{NETWORK}/tokens/{a}",
                         {"include": "top_pools", "include_composition": "true"})

    def pools(self, addr):
        """/onchain/networks/solana/tokens/{addr}/pools"""
        a = self._addr(addr)
        return self._get("pools", f"/onchain/networks/{NETWORK}/tokens/{a}/pools")

    def info(self, addr):
        """/onchain/networks/solana/tokens/{addr}/info  (holders count + distribution, authorities, socials)"""
        a = self._addr(addr)
        return self._get("info", f"/onchain/networks/{NETWORK}/tokens/{a}/info")

    def top_holders(self, addr, holders=MAX_HOLDERS):
        """/onchain/networks/solana/tokens/{addr}/top_holders  (capped at 40)"""
        a = self._addr(addr)
        n = max(1, min(int(holders), MAX_HOLDERS))
        return self._get("top_holders", f"/onchain/networks/{NETWORK}/tokens/{a}/top_holders", {"holders": n})

    def fetch_all(self, addr, executor=None):
        """All four endpoints at once. Returns {"token": CGResponse, "pools": ..., "info": ..., "top_holders": ...}."""
        fns = {"token": self.token, "pools": self.pools, "info": self.info, "top_holders": self.top_holders}
        if executor is None:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=4) as ex:
                futs = {k: ex.submit(f, addr) for k, f in fns.items()}
                return {k: f.result() for k, f in futs.items()}
        futs = {k: executor.submit(f, addr) for k, f in fns.items()}
        return {k: f.result() for k, f in futs.items()}
