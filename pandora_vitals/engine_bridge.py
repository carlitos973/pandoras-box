"""Bridge to the Pandora's Box engine (the pre-existing scam-program tracer).

The engine looks at X posts for a ticker and reports scam networks behind a token (internal codes
``SERIAL_PROMOTER_RING``, ``SYBIL_RING``, ``UNCLEAR``, ``LEGITIMATE``). A findings file may also list
``findings``: plain-English scam-program evidence (drainer script, claim-portal network, lookalike domain). Running it is a paid call on the operator's side, so this
module never calls it by itself: you pick a provider explicitly.

  * ``NullEngine``  - engine not used.
  * ``FileEngine``  - read a saved ``pandora_scan`` result (JSON) from disk. No network.
  * ``McpEngine``   - call ``pandora_scan`` on a running Pandora MCP server (JSON-RPC over HTTP).
                      Needs PANDORA_MCP_URL and PANDORA_MCP_TOKEN. Paid on the engine side. Opt-in only.

``normalize()`` reduces any of those results to counts and verdict codes. It deliberately drops account
handles and the hub, so a verdict card never names anyone.
"""
import json
import os
import re
import urllib.error
import urllib.request

RED_CODES = {"SERIAL_PROMOTER_RING", "SYBIL_RING", "DRAINER", "WALLET_DRAINER", "FAKE_CLAIM_PORTAL", "SCAM"}
AMBER_CODES = {"UNCLEAR"}
OK_CODES = {"LEGITIMATE"}
_QUERY_RE = re.compile(r"^[A-Za-z0-9 $'._\-]{1,40}$")


def valid_query(q):
    return bool(isinstance(q, str) and _QUERY_RE.match(q.strip()))


def unavailable(source, reason):
    return {"available": False, "source": source, "reason": reason, "query": None, "clusters": [], "findings": []}


def normalize(raw, source="file"):
    """Reduce a pandora_scan result (or an MCP tools/call envelope around one) to what the verdict needs."""
    if not isinstance(raw, dict):
        return unavailable(source, "engine result was not a JSON object")
    if isinstance(raw.get("structuredContent"), dict):          # MCP envelope
        raw = raw["structuredContent"]
    elif isinstance(raw.get("result"), dict) and isinstance(raw["result"].get("structuredContent"), dict):
        raw = raw["result"]["structuredContent"]
    if raw.get("isError"):
        return unavailable(source, "engine returned an error")
    clusters = []
    for c in raw.get("clusters") or []:
        if not isinstance(c, dict):
            continue
        code = str(c.get("verdict") or "").upper()
        if not code:
            continue
        try:
            n = int(c.get("account_count") or 0)
        except (TypeError, ValueError):
            n = 0
        # The engine's own publish gate lists reasons it considers the evidence too weak (for example "hub identified
        # only by posting order"). A non-empty list marks the cluster as unconfirmed. The reason text names nobody.
        weak = bool(c.get("weak")) or bool(c.get("publish_gate_reasons"))
        clusters.append({"verdict": code, "account_count": n, "evidence_incomplete": bool(c.get("evidence_incomplete")), "weak": weak})
    extra = [str(f)[:200] for f in (list(raw.get("flags") or []) + list(raw.get("findings") or [])) if isinstance(f, str) and f.strip()][:5]
    corpus = raw.get("corpus") if isinstance(raw.get("corpus"), dict) else {}
    return {"available": True, "source": source, "reason": None, "query": raw.get("query"),
            "posts": corpus.get("posts"), "accounts": corpus.get("accounts"),
            "clusters": clusters, "findings": extra}


class NullEngine:
    name = "none"

    def run(self, query):
        return unavailable("none", "engine not used for this scan")


class FileEngine:
    name = "file"

    def __init__(self, path):
        self.path = path

    def run(self, query):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return normalize(json.load(f), "file")
        except (OSError, ValueError) as e:
            return unavailable("file", f"could not read engine file ({type(e).__name__})")


class McpEngine:
    """Calls ``pandora_scan`` on a Pandora MCP server. One call = one paid engine scan. Never raises."""
    name = "mcp"

    def __init__(self, url=None, token=None, timeout=150):
        self.url = url or os.environ.get("PANDORA_MCP_URL", "")
        self._token = token or os.environ.get("PANDORA_MCP_TOKEN", "")
        self.timeout = timeout

    def run(self, query):
        if not (self.url and self._token):
            return unavailable("mcp", "PANDORA_MCP_URL / PANDORA_MCP_TOKEN not set")
        if not valid_query(query or ""):
            return unavailable("mcp", "no usable ticker to scan (pass --query)")
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": "pandora_scan", "arguments": {"query": query.strip()}}}).encode()
        req = urllib.request.Request(self.url, data=body, method="POST", headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + self._token})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                payload = json.loads(r.read(2_000_000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            return unavailable("mcp", f"engine http {e.code}")
        except Exception as e:
            return unavailable("mcp", f"engine unreachable ({type(e).__name__})")
        res = payload.get("result") if isinstance(payload, dict) else None
        if not isinstance(res, dict):
            return unavailable("mcp", "engine returned no result")
        return normalize(res, "mcp")
