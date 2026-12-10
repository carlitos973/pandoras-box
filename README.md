<p align="center"><img src="docs/pandora-receipts-logo.jpg" alt="Pandora Receipts" width="420"></p>

# Pandora's Box

**Pandora's Box is a scam-program hunter for Solana.** It traces the scam program behind a token: the drainer script, the fake claim-portal network (accounts, domains, timing), lookalike domains and fake payout claims, and it links campaigns across tokens and chains. The new **CoinGecko Onchain Vitals & AI Verdict** puts the on-chain proof beside that trace, in one plain-English verdict. Built by Carlos Rivera. Live at https://pandora.squeezecoinhq.com.

### Live read: $SQUEEZE on CoinGecko Onchain

<p align="center"><img src="docs/squeeze-card.png" alt="Pandora's Box verdict card for $SQUEEZE from live CoinGecko Onchain data: 16 months old, $23K liquidity, 1,119 holders, mint and freeze authority off, developer holds 0.0%, no red flags found" width="640"></p>

*A live CoinGecko Onchain read of the Solana token $SQUEEZE (`AmSLebuF5rPu1GeWswy9TV5baQtQzKVsGGrK5raEbunt`), taken Dec 10, 2026, 02:29 UTC: first pool about 16 months old, about $23K liquidity, 1,119 holders, mint and freeze authority off, developer wallet 0.0%, and no red flags. It is still on its launchpad bonding curve (102% of the way to graduating). Data by CoinGecko.*

## Receipts: five scam-program busts, with the proof links

These are public posts. Each one is a scam program Pandora traced and exposed:

1. **Aug 10, 2026. One script, seven tokens, 21 seconds.** Seven tokens (MANCER, LICKINGCAT, TSLR, VICTOR, TUT, SWIRL, BUCKET) were hit by the same claim-portal script within 21 seconds. https://x.com/Squeezecoinhq/status/2087047446345957383
2. **Aug 14, 2026 (Ethereum, community service). A claim-portal network mapped end to end.** A fake $SQUEEZE claim-portal network of 34 posts, 27 accounts and 4 domains, plus 18 or more other tokens. Reported to ChainPatrol. https://x.com/Squeezecoinhq/status/2088266870415605934
   - **Community service:** there are several Squeeze tokens, and this claim-portal network's apparent target was a Squeeze token on Ethereum, not ours. Squeeze communities across several networks are under attack from programs like this one. Pandora caught it and mapped it anyway. From the Aug 14 post: "it handed out an Ethereum-format 0x address for a Solana token -- structurally impossible."
   - **The four drainer domains** (plain text, from the Aug 11 post): claim-yj.netlify.app, evm-xa.netlify.app, squeeze.airdrop15.click, squeeze-evm.airdrop3.click.
   - **Correction (Aug 11):** the contract addresses in the Aug 10 posts were the projects' real contracts. The domains were the crime. https://x.com/Squeezecoinhq/status/2087196954845384944
3. **Nov 21, 2026. Cross-chain (XRPL, not Solana).** A fake $ARMY claim portal on a typo lookalike domain. Reported to X. https://x.com/Squeezecoinhq/status/2124399819321967074
4. **Dec 6, 2026. Fake payout against an empty fund.** The @backpayfi "paid for X history" scam. The account and domain were created 6 minutes apart, and it showed $486K "confirmed" against a $0 reward fund. A victim replied that it explained where his SOL went. https://x.com/Squeezecoinhq/status/2129584821584179549

5. **Dec 9, 2026. SoWallet (sowallet.app): a fake reward site with a "$30,000 prize box" and a deposit-to-win leaderboard.**
   - **Domain:** sowallet.app was registered on **Dec 1, 2026** (RDAP, Cloudflare registrar). The campaign's posts started 5 days later.
   - **Campaign timeline, Dec 6–10:** 24 posts from the SoWallet account in about 4 days, all pointing to the same site and its Telegram. The hooks were a "Mystery Box" (claim only after one buy or sell trade), "The $30,000 SoWallet Grand Prize Box is LIVE" (Dec 7), "FIRST DEPOSIT 2X BONUS IS LIVE: deposit 5 USDT, get 10 USDT" (Dec 8), "70% OFF ALL PRE-MARKET COINS", and on Dec 9 the prize-box post: "1st Place ($10,000): only 344 PTS (just a 35 USDT deposit puts you at #1)". That post had **666 views**, 7 replies, 3 reposts and 11 likes when read on Dec 9 (X API).
   - **Fake-reward mechanics (from the site's own code):** the deposit flow shows every user one fixed address per network. Deposits and withdrawals are rows in database tables that an admin approves or rejects. **Balances are database numbers, not on-chain balances, and withdrawals need manual admin approval.**
   - **Money trail (on-chain, public explorers and RPCs, read Dec 9–10, 2026).** Confirmed total in: **233.82 USDT plus about 0.32 SOL** across the three deposit wallets the site shows to every user. Hops are confirmed on-chain; what the end points are is marked *inferred*.
     - TRON deposit wallet `TWasRNGpTbk5CodHN3UPbAwGVAaVasEbp7`: **90.02 USDT in from 4 senders** (Dec 6–9). **80.91 USDT was swept on Dec 7**: 74.50 to `TLhUYukBuEvcAJdWVqheqaavY5mvMpu8SL` and 6.41 to `TDii6vao7xyWg2rKPbCPWVRpSmne8xcqYx`. 9.11 USDT is left.
     - BNB Chain deposit wallet `0x2EeC3a8D5f9Dfc53b7B350182d824606a42D3339`: **143.80 USDT in, 24 deposits from 20 senders** (Dec 7 18:35 to Dec 9 23:04 UTC). **105.34 USDT was swept in 3 sweeps** (22.49 on Dec 7, 33.71 on Dec 8, 49.14 on Dec 9) to `0x1e387491ebfbbda8aab004170f6c9e9eba1c9d6e`. 38.46 USDT is left. Each sweep equals the sum of the deposits since the previous one.
     - Solana deposit wallet `2PJjeXzMGmQWitScS7kKNVE3jP412aJCPyg3egNFhGC2`: 0.2155 SOL came in on Dec 9 and 0.3155 SOL in total was swept in 2 moves to `F59dk7Ebz1xo8G4Db5xRnmLkXGrqDWMHh7HDUeUywXw1`.
   - **Network trace: where the swept funds go.**
     - **TRON:** `TLhUYuk…` has only 4 USDT transfers in its life. Two came in from the SoWallet wallet, one from the test wallet below, and it sent out **84.85 USDT, the exact total, to `TJTKCzQpsG19CSMYF9TPtxz6wSHPSyeKfa` on Dec 7 at 10:36 UTC, 15 minutes after the last sweep.** That destination holds 37.5M USDT and 65.6M TRX and received from about 190 different wallets in one minute of history (confirmed). *Inferred:* it is an exchange hot wallet and `TLhUYuk…` is a single-use exchange deposit address. No exchange is named because no free source confirmed one.
     - **BNB Chain:** `0x1e3874…` forwarded each sweep in full, 6 to 8 minutes later, to `0x52854a35cf896a57b3a861ba7fbd2171f2445ef2` (confirmed). That wallet has 1.17M transactions and holds 42.0M USDT. *Inferred:* an exchange hot wallet, with `0x1e3874…` as the matching single-use deposit address.
     - **Same route on both chains:** deposit wallet, then a one-use forwarding address, then a large wallet, within minutes (confirmed pattern; the exchange reading is inferred).
     - **Solana:** `F59dk7…` has no outflows and holds 0.3255 SOL. *Inferred:* the operator's collection wallet.
     - **The small side transfers on TRON** (3.33 and 3.08 USDT from this wallet to `TDii6vao…`) go out beside each sweep. *Inferred:* a gas-fee service, not the operator (that wallet received from 182 different senders in 8 minutes).
     - **A likely test wallet (inferred).** `TWvexA9WFDACLujSJ8HsYa7vrz1KJUT5aD` sent 10.34 USDT to the same forwarding address `TLhUYuk…` on Dec 5, two days before SoWallet's own first sweep, and then made the first deposit the TRON deposit wallet ever received (1.81 USDT, Dec 6 15:12 UTC). Both transfers are confirmed; that it is an operator wallet testing the flow is inferred.
     - **A victim's receipt matches on-chain.** A victim's 5.89 USDT exchange withdrawal to the BNB Chain deposit wallet (tx `0x277f108c649be9aaf8d0ba0485e755fcf04fdef17eae58195844a76b98471a67`, Dec 9 07:54 UTC) is in the deposit list. The victim reported that a withdrawal back never arrived (their own account).
     - **Shared build (confirmed):** `wallet-profile-design.pages.dev` serves the same site files as sowallet.app (same logo and favicon hashes on urlscan.io, and the same JavaScript bundle hash). No other site was found with the same build or addresses.
     - **Telegram channel:** `t.me/SoWalletapp` shows "Channel created" on 2025-08-12, then no posts until Dec 3, 2026 (messages #2 to #237 are gone).
     - **Three other X accounts** (one fan page for a coin SoWallet lists, and two older generic accounts) carried the same bait copy within minutes of each post. No X post quotes any of the deposit addresses.
   - **User complaints, 7 of 7 replies on the prize-box post:** every reply was a complaint, none defended the site. They report a withdrawal that had not arrived, being logged out after depositing, a deposit that could not be made, a blank app, and warnings not to deposit. One reply's screenshot shows a withdrawal history with two rejections and one "Approved" 9.623 USDT withdrawal; the TRON address on that screen showed no incoming USDT in December 2026.
   - **Unconfirmed:** who runs it; which exchanges own the two large TRON and BNB Chain wallets (the free label sources returned 401 or 403); whether the three wallets are the whole picture (9 of the BNB Chain wallet's 12 outgoing transactions, mostly gas or BNB moves, were not traced, and the first 0.10 SOL into the Solana wallet is not in the public RPC history); whether the earlier owner of the domain (it has 2023 certificates, so it was held before) is connected; whether the site blocks withdrawals for everyone (a few user reports plus one on-chain check); and its claimed exchange "listing talks". No wallet-drainer code was found in the site files that were read; the login-gated pages were not reviewed.
   - Bait post: https://x.com/Sowalletapp/status/2130647096436867210

<p align="center"><img src="docs/receipts/bust5-sowallet-network-trace.png" alt="SoWallet network trace: deposit wallets, sweeps, forwarding addresses and end points on TRON, BNB Chain and Solana" width="900"></p>

<p align="center"><img src="docs/receipts/bust5-sowallet-post-666-views.png" alt="SoWallet prize-box post showing 666 views" width="420"> <img src="docs/receipts/bust5-sowallet-prize-box.jpg" alt="SoWallet $30,000 prize box with first-deposit 2x bonus and a Reward Claimed card" width="230"> <img src="docs/receipts/bust5-sowallet-withdrawal-history.jpg" alt="SoWallet withdrawal history: two rejected withdrawals and one marked Approved" width="230"></p>

*Evidence for Receipt 5: the network trace diagram (top), the prize-box post (666 views), the "$30,000 prize box" and first-deposit 2x bonus screen, and a withdrawal history with two rejected withdrawals and one marked "Approved".*

### Pandora as a gate agent

Pandora as a gate agent: she guarded the $SQUEEZE Telegram group and screened users before letting them in. Anyone a little suspect stayed on her watch list, and one spam post got them booted and the spam deleted. The group doesn't allow marketers filling the room with service offers, and anyone who kept at it got booted too. When raiders tried to take the group over, she banned them, kept the receipts and reported them, even at 3 AM.

Sources (Nov 19, 2026): https://x.com/Squeezecoinhq/status/2123476230410215784 and https://x.com/Squeezecoinhq/status/2123477236909277397

Busts 1 to 3 predate the hackathon window. Bust 4 (Dec 6) was made with the existing engine. All five are the track record behind the engine that the new CoinGecko layer now sits beside; they are not part of the Dec 1–15 build.

---

This repository is the entry for the **Long Tail** Solana hackathon (Superteam + CoinGecko), **AI Agents** track. It contains one new feature, built during the hackathon window, and everything in it is described below. The features that existed before Dec 1 are listed separately so the two are easy to tell apart.

---
## CoinGecko Onchain Vitals & AI Verdict (built Dec 1–15, 2026)

**New in this repo, built from Dec 1, 2026.** Give it a Solana token mint address. It does two things at the same time:

1. **Pandora engine: the scam-program trace.** It traces what is behind the token: the drainer script, the fake claim-portal network (accounts, domains, timing), lookalike domains and fake payout claims, and links the campaign across tokens and chains. This is what the Receipts above document.
2. **CoinGecko Onchain layer: the on-chain proof.** It pulls the token's on-chain vitals from the CoinGecko API: how old it is, how much liquidity is behind it, and how many holders it has (shown as data, not as a flag).

It then merges both into **one plain-English verdict card** that leads with the scam-program findings, followed by the on-chain proof, where every flag points to the number behind it:

```
Pandora's Box verdict - HIGH RISK: $FRESHDEMO
Key numbers: age 38 minutes | liquidity $3,240 | holders 143 | ...
Token checks: mint authority off | freeze authority off | developer holds 31.2%
Why:
🔴 Scam-program trace (EXAMPLE DATA): the same fake claim-portal script hit 7 tokens within 21 seconds
🔴 Claim-portal network (EXAMPLE DATA): 34 posts, 27 accounts and 4 domains
🔴 Brand new: its first trading pool was created 38 minutes ago (under 2 hours).
🔴 Thin liquidity: only about $3,240 sits in its pools (under $5,000).
🟠 The developer wallet holds 31.2% of the supply.
Data by CoinGecko (on-chain data provided by GeckoTerminal) - https://www.coingecko.com/en/api
```

The offline demo card below uses synthetic sample data and says so on the card. It is not a live scan.

![Verdict card from the offline sample data](docs/offline-demo-card.png)

(That card is from the synthetic fixtures in `tests/fixtures`, see [Try it offline](#try-it-offline-no-key-needed).)

### The rules

| Level | Trigger |
|---|---|
| 🔴 red | first trading pool under **2 hours** old · liquidity under **$5,000** · mint authority still active · CoinGecko flags a honeypot · Pandora's engine traces a scam program or scam network |
| 🟠 amber | under 24 hours old · developer wallet over 20% · freeze authority active · fewer than 100 holders · engine result inconclusive |

Any red gives **HIGH RISK**. Otherwise any amber gives **CAUTION**. Otherwise **NO RED FLAGS FOUND**. If CoinGecko has too little data for the token, the verdict is **NOT ENOUGH DATA**, never a clean result. The card always lists data gaps and says that no red flags does not mean safe. Holder concentration and the largest single wallet's share are deliberately not flags, and neither is liquidity above $5,000: on real coins the biggest wallets are often liquidity pools, locks and exchanges, and a small but established token should not be marked down for being small. These numbers are shown on the card as data. Thresholds live in `pandora_vitals/verdict.py` (`THRESHOLDS`).

### How CoinGecko API is used

CoinGecko Onchain data drives the product: without it there is no verdict. The module `pandora_vitals/coingecko.py` calls four endpoints on `https://pro-api.coingecko.com/api/v3`, with the key in the `x-cg-pro-api-key` header, network `solana`:

| Endpoint | Used for |
|---|---|
| `/onchain/networks/solana/tokens/{addr}?include=top_pools&include_composition=true` | `total_reserve_in_usd` (liquidity), `launchpad_details` (bonding-curve status), price, FDV, 24h volume, and each top pool's `pool_created_at` and `reserve_in_usd` |
| `/onchain/networks/solana/tokens/{addr}/pools` | every pool for the token: DEX, creation time, reserves, 24h volume and traders |
| `/onchain/networks/solana/tokens/{addr}/info` | holder count (data only), mint and freeze authority, honeypot flag, developer holding |
| `/onchain/networks/solana/tokens/{addr}/top_holders` | the top wallets (up to 40) and their share of supply, shown as data (largest-wallet share) |

* The four calls run in parallel, together with the Pandora engine check.
* Responses are cached for **60 seconds**, so a repeat scan costs no extra calls. One fresh scan is four API calls.
* Errors and missing data never crash a scan: a failed endpoint becomes a "data gap" line on the card and a lower-confidence verdict.
* CoinGecko's `symbol` from `/info` is also what the engine uses as its ticker when you don't pass one, so CoinGecko data feeds the scam-program trace as well.
* Attribution follows CoinGecko's guide: every card (text, HTML and the SimpleX alert) carries **Data by CoinGecko** with the on-chain data credited to GeckoTerminal, linking to coingecko.com/en/api.
* The API key is read from `COINGECKO_API_KEY`. It is never printed, logged or committed. `.env` is git-ignored.

### How Solana is used

The on-chain half is Solana-native. The scanner takes a **Solana token mint address** and reads Solana on-chain data through CoinGecko's `solana` network: the token's DEX pools (PumpSwap, Raydium, Meteora and others), the age of those pools, the liquidity in them, the wallets that hold the token and how much each holds, and token-level on-chain settings such as mint and freeze authority. The verdict is about the risk of buying or connecting a wallet to a Solana token. It needs no wallet connection and never asks for one.

### Alerts: Pandora Receipts (SimpleX)

`pandora_vitals/pandora_sx_alert.py` posts a short scam-alert card to the "Pandora Receipts" SimpleX group. The merged verdict is wired into it: `verdict.send_alert(v)` calls `post_alert()`. **It is dry by default**: it only posts when the environment has `PANDORA_SX_LIVE=1`; otherwise it formats the card and returns it. Only `HIGH_RISK` verdicts are alert-worthy, the same token and verdict is posted once per 6 hours, at most 20 cards per hour, and cards never name accounts. No relay address or credentials are in this repo.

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
python -m pandora_vitals --fixture fresh_sketchy          # young, thin token + scam-program trace -> HIGH RISK
python -m pandora_vitals --fixture established            # old, deep, spread out -> NO RED FLAGS FOUND
python -m pandora_vitals --fixture partial --html out.html  # two endpoints missing -> CAUTION (very young) with data gaps
```

The fixtures `fresh_sketchy`, `established` and `partial` in `tests/fixtures` are **synthetic samples shaped like the CoinGecko Onchain API responses**. They are not real market data, the addresses are random, and every offline card is labelled "OFFLINE DEMO". `live_jup` and `live_fresh` are the exception: trimmed recordings of real CoinGecko Onchain responses.

### Tests

```bash
python -m unittest discover -s tests -v
```

46 tests, all offline, using fixtures and mocked transports: URL, header and 40-holder cap; the 60-second cache (including expiry); error handling for 401/403/404/429/500, bad JSON and network failures; threshold boundaries (exactly 2 hours and $5,000 are not red), and that top-10 concentration, the largest single wallet and liquidity above $5,000 never raise a flag at any level; partial and total data loss; the CoinGecko and engine calls overlapping in time; the engine failing without breaking the on-chain half; the alert staying dry unless `PANDORA_SX_LIVE=1`; the key never appearing in any output; and replays of the two real recorded responses (a mature token that lands on CAUTION, and a brand-new token with empty holder data that lands on HIGH RISK).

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

* **Scam-program tracing on X.** For a ticker or project name, Pandora maps the network of accounts behind the posts, finds the account at its centre and traces which other tokens the same operation has hit. The result is a scam-network verdict backed by counts (accounts, posts, tokens, timing), plus a "nothing found" result when the evidence does not support one. The four Receipts above are this work in public.
* **Evidence receipts.** Each result carries a tamper-evident SHA-256 receipt.
* **Full account check** across X, TikTok, Facebook and Telegram for one account.
* **MCP server** exposing `pandora_scan`, `pandora_scan_full`, `pandora_quota`, `pandora_history`, `pandora_investigate` and `pandora_result`, plus a public site at pandora.squeezecoinhq.com.
* **Spend controls** on every paid lookup (per-run, per-day and per-user ceilings).

---

*Nothing here is financial advice. Coingecko is a trademark of its owner; this project is not endorsed by or partnered with CoinGecko.*
