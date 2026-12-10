# Pandora's Box

Pandora's Box is Carlos Rivera's token-risk engine. It finds coordinated promotion rings and wallet-drainer campaigns around crypto tokens and produces evidence you can check. It is live at https://pandora.squeezecoinhq.com.

This repository is the entry for the **Long Tail** Solana hackathon (Superteam + CoinGecko), **AI Agents** track. It contains one new feature, built during the hackathon window, and everything in it is described below. The features that existed before Dec 1 are listed separately so the two are easy to tell apart.

---

## CoinGecko Onchain Vitals & AI Verdict (built Dec 1–15, 2026)

**New in this repo, built from Dec 1, 2026.** Give it a Solana token mint address. It does two things at the same time:

1. **CoinGecko Onchain layer.** It pulls the token's on-chain vitals from the CoinGecko API: how old it is, how much liquidity is behind it, how many holders it has and how concentrated they are.
2. **Pandora engine.** It takes the engine's social and coordination check for the same token (is a ring of accounts pushing it?).

It then merges both into **one plain-English verdict card** where every flag points to the number behind it:

```
Pandora's Box verdict - HIGH RISK: $FRESHDEMO
Key numbers: age 38 minutes | liquidity $3,240 | top 10 hold 78.4% | holders 143 | ...
Why:
🔴 Brand new: its first trading pool was created 38 minutes ago (under 2 hours).
🔴 Thin liquidity: only about $3,240 sits in its pools (under $5,000).
🔴 Concentrated: the top 10 wallets hold 78.4% of the supply (over 65%).
🔴 Coordinated promotion: 14 accounts pushed matching posts ...
Data by CoinGecko (on-chain data provided by GeckoTerminal) - https://www.coingecko.com/en/api
```

(That card is from the offline sample data in `tests/fixtures`, see [Try it offline](#try-it-offline-no-key-needed).)

![Verdict card from the offline sample data](docs/offline-demo-card.png)

*The screenshot above is the offline demo. It uses synthetic sample data and says so on the card. It is not a live scan.*

### The rules

| Level | Trigger |
|---|---|
| 🔴 red | first trading pool under **2 hours** old · liquidity under **$5,000** · top 10 wallets hold over **65%** · mint authority still active · CoinGecko flags a honeypot · Pandora's engine finds a coordinated ring |
| 🟠 amber | under 24 hours old · liquidity under $25,000 · top 10 over 50% · one wallet over 20% · developer wallet over 20% · freeze authority active · fewer than 100 holders · engine result inconclusive |

Any red gives **HIGH RISK**. Otherwise any amber gives **CAUTION**. Otherwise **NO RED FLAGS FOUND**. If CoinGecko has too little data for the token, the verdict is **NOT ENOUGH DATA**, never a clean result. The card always lists data gaps and says that no red flags does not mean safe. Thresholds live in `pandora_vitals/verdict.py` (`THRESHOLDS`).

### How CoinGecko API is used

CoinGecko Onchain data drives the product: without it there is no verdict. The module `pandora_vitals/coingecko.py` calls four endpoints on `https://pro-api.coingecko.com/api/v3`, with the key in the `x-cg-pro-api-key` header, network `solana`:

| Endpoint | Used for |
|---|---|
| `/onchain/networks/solana/tokens/{addr}?include=top_pools&include_composition=true` | `total_reserve_in_usd` (liquidity), `launchpad_details` (bonding-curve status), price, FDV, 24h volume, and each top pool's `pool_created_at` and `reserve_in_usd` |
| `/onchain/networks/solana/tokens/{addr}/pools` | every pool for the token: DEX, creation time, reserves, 24h volume and traders |
| `/onchain/networks/solana/tokens/{addr}/info` | holder count and distribution (`top_10`, `11_20`, `21_40`, `rest`), mint and freeze authority, honeypot flag, developer holding |
| `/onchain/networks/solana/tokens/{addr}/top_holders` | the top wallets (up to 40) and their share of supply |

* The four calls run in parallel, together with the Pandora engine check.
* Responses are cached for **60 seconds**, so a repeat scan costs no extra calls. One fresh scan is four API calls.
* Errors and missing data never crash a scan: a failed endpoint becomes a "data gap" line on the card and a lower-confidence verdict.
* CoinGecko's `symbol` from `/info` is also what the engine uses as its ticker when you don't pass one, so CoinGecko data feeds the social check as well.
* Attribution follows CoinGecko's guide: every card (text, HTML and the SimpleX alert) carries **Data by CoinGecko** with the on-chain data credited to GeckoTerminal, linking to coingecko.com/en/api.
* The API key is read from `COINGECKO_API_KEY`. It is never printed, logged or committed. `.env` is git-ignored.

### How Solana is used

The on-chain half is Solana-native. The scanner takes a **Solana token mint address** and reads Solana on-chain data through CoinGecko's `solana` network: the token's DEX pools (PumpSwap, Raydium, Meteora and others), the age of those pools, the liquidity in them, the wallets that hold the token and how much each holds, and token-level on-chain settings such as mint and freeze authority. The verdict is about the risk of buying or connecting a wallet to a Solana token. It needs no wallet connection and never asks for one.

### Alerts: Pandora Receipts (SimpleX)

`pandora_vitals/pandora_sx_alert.py` posts a short alert card to the "Pandora Receipts" SimpleX group. The merged verdict is wired into it: `verdict.send_alert(v)` calls `post_alert()`. **It is dry by default**: it only posts when the environment has `PANDORA_SX_LIVE=1`; otherwise it formats the card and returns it. Only `HIGH_RISK` verdicts are alert-worthy, the same token and verdict is posted once per 6 hours, at most 20 cards per hour, and cards never name accounts. No relay address or credentials are in this repo.

### Run it

Python 3.9 or newer. No third-party packages are needed (posting live alerts additionally needs `pip install websockets`).

```bash
cp .env.example .env            # put your CoinGecko key in COINGECKO_API_KEY, then load it into your shell
export COINGECKO_API_KEY=...    # or export it directly
python -m pandora_vitals <SOLANA_MINT_ADDRESS>                 # on-chain verdict
python -m pandora_vitals <MINT> --html card.html               # also write the card as HTML
python -m pandora_vitals <MINT> --query TICKER --engine file --engine-file scan.json
python -m pandora_vitals <MINT> --alert                        # hand the verdict to the SimpleX alert module (dry run unless PANDORA_SX_LIVE=1)
```

Engine options: `--engine none` (default), `--engine file` (a saved `pandora_scan` result as JSON, no network), `--engine mcp` (calls `pandora_scan` on a Pandora MCP server using `PANDORA_MCP_URL` and `PANDORA_MCP_TOKEN`; each scan is a paid engine call, so it is opt-in). The engine result is reduced to verdict codes and counts: account handles are dropped before anything is shown.

### Try it offline (no key needed)

```bash
python -m pandora_vitals --fixture fresh_sketchy          # young, thin, concentrated token + a coordination ring -> HIGH RISK
python -m pandora_vitals --fixture established            # old, deep, spread out -> NO RED FLAGS FOUND
python -m pandora_vitals --fixture partial --html out.html  # two endpoints missing -> CAUTION with data gaps
```

The fixtures in `tests/fixtures` are **synthetic samples shaped like the CoinGecko Onchain API responses**. They are not real market data, the addresses are random, and every offline card is labelled "OFFLINE DEMO".

### Tests

```bash
python -m unittest discover -s tests -v
```

33 tests, all offline, using fixtures and mocked transports: URL, header and 40-holder cap; the 60-second cache (including expiry); error handling for 401/403/404/429/500, bad JSON and network failures; threshold boundaries (exactly 2 hours, $5,000 and 65% are not red); partial and total data loss; the CoinGecko and engine calls overlapping in time; the engine failing without breaking the on-chain half; the alert staying dry unless `PANDORA_SX_LIVE=1`; the key never appearing in any output.

### What was built from Dec 1 onward

Everything in `pandora_vitals/` and `tests/` in this repository:

* `coingecko.py`: CoinGecko Onchain client (key from env, 60 s cache, graceful errors)
* `vitals.py`: turns the four responses into one set of vitals
* `engine_bridge.py`: adapters for the Pandora engine (none, saved file, MCP)
* `verdict.py`: rules, plain-English card (text and HTML), "Data by CoinGecko" badge, alert wiring
* `pipeline.py`: parallel CoinGecko + engine run and merge
* `pandora_sx_alert.py`: the Pandora Receipts SimpleX alert card module (dry by default)
* `cli.py`, `replay.py`: command line and the offline fixture replay
* `tests/`: the unit tests and fixtures

---

## Existing project: what Pandora's Box already did before Dec 1

These features are **not** part of the hackathon build. This repository contains only the new feature above and a connector to the existing engine. The engine itself runs as a service.

* **Coordination detection on X.** For a ticker or project name, Pandora clusters near-identical posts, finds the hub account that originated them and classifies the cluster: serial promoter ring, sybil ring, inconclusive, or legitimate community amplification (a project's own account being reposted is never flagged).
* **Evidence receipts.** Each result carries a tamper-evident SHA-256 receipt.
* **Full account check** across X, TikTok, Facebook and Telegram for one account.
* **MCP server** exposing `pandora_scan`, `pandora_scan_full`, `pandora_quota`, `pandora_history`, `pandora_investigate` and `pandora_result`, plus a public site at pandora.squeezecoinhq.com.
* **Spend controls** on every paid lookup (per-run, per-day and per-user ceilings).

### Receipts

Pandora's work has already caught wallet-drainer campaigns in the wild. These four busts are public posts, linked as proof:

1. **Aug 10, 2026.** Seven tokens (MANCER, LICKINGCAT, TSLR, VICTOR, TUT, SWIRL, BUCKET) were hit by the same claim-portal script within 21 seconds. https://x.com/Squeezecoinhq/status/2087047446345957383
2. **Aug 14, 2026.** A fake $SQUEEZE claim-portal network of 34 posts, 27 accounts and 4 domains, plus 18 or more other tokens. Reported to ChainPatrol. https://x.com/Squeezecoinhq/status/2088266870415605934
3. **Nov 21, 2026 (XRPL, cross-chain, not Solana).** A fake $ARMY claim portal. Reported to X. https://x.com/Squeezecoinhq/status/2124399819321967074
4. **Dec 6, 2026.** The @backpayfi "paid for X history" scam. The account and domain were created 6 minutes apart, and it showed $486K "confirmed" against a $0 reward fund. A victim replied that it explained where his SOL went. https://x.com/Squeezecoinhq/status/2129584821584179549

Busts 1 to 3 predate the hackathon window, and bust 4 (Dec 6) was made with the existing engine. All four are the track record behind the engine that the new CoinGecko layer now sits beside. They are not part of the Dec 1–15 build.

---

*Pandora reports observable patterns only. Nothing here is financial advice. Coingecko is a trademark of its owner; this project is not endorsed by or partnered with CoinGecko.*
