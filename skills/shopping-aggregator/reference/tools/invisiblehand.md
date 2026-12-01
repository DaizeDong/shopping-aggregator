# Tool: ⚠ InvisibleHand, AVOID / tombstone (status 2026-06)

- **Domain(s):** browser-extensions
- **Barrier route:** ① free service · **Source tier:** L3 → effectively L5 (brand retired) · **Ready MCP:** no
- **Cost:** free
- **Repo / Provider:** getinvisiblehand.com → now **CNET Shopping** (Skimlinks 2013 → CNET / Red Ventures)
- **Top pick for its domain:** **NO, brand no longer exists; do not recommend "InvisibleHand"**

## ⚠ Status (survival check done, this was the high-death-risk entry)

**The standalone "InvisibleHand" extension is gone.** Survival check (2026-06) confirms the death:

- Skimlinks acquired InvisibleHand in **2013** ([techcrunch.com](https://techcrunch.com/2013/08/09/skimlinks-acquires-invisiblehand-product-and-team-forward-gains-stake/)); it then passed to **CNET / Red Ventures** and was **rebranded to "CNET Shopping."** No Chrome Web Store listing carries the "InvisibleHand" name today, the old extension ID `lghjfnfolmcikomdjmoiemllfnlmmoko` now serves **CNET Shopping** ([chromewebstore.google.com/detail/cnet-shopping/lghjfnfolmcikomdjmoiemllfnlmmoko](https://chromewebstore.google.com/detail/cnet-shopping/lghjfnfolmcikomdjmoiemllfnlmmoko)).
- The successor extension is still maintained (CNET Shopping v14.25, last updated ~2 weeks before the 2026-06 snapshot, per chrome-stats) **but**: shrinking user base (~4 to 5K daily by mid-2025, original create date 2009-04-07), was still on **Manifest V2** (Google MV2 sunset risk), and reviewers report a non-dismissable cashback popup driving uninstalls.
- Net: per the refresh protocol's matrix invariants the **InvisibleHand tool is a tombstone**, the prior matrix's "diminished, Skimlinks-owned, minimal updates" diagnosis resolved into a full rebrand. Do not present "InvisibleHand" as a live tool.
- ⚠ **Heterogeneous re-check note:** the InvisibleHand→**CNET Shopping** successor mapping rests on the old extension ID `lghjfnfolmcikomdjmoiemllfnlmmoko` now resolving to CNET Shopping (cited above); an independent cross-family check could **not** locate an official migration *announcement*, so treat the precise successor identity as best-available evidence, not a confirmed fact. The actionable conclusion, **no live "InvisibleHand" tool → AVOID**, holds regardless.

## Why include a doc for an avoid/dead tool
Older guides and the user's memory may still say "InvisibleHand." The skill must **map it forward**: tell the user it's now CNET Shopping (Red Ventures), and that even the successor is a weaker pick than the domain defaults (privacy/all-sites permission, MV2 sunset risk, shrinking base, intrusive cashback popup). Steer to **Capital One Shopping + Karma**.

## Install
**Do not install under the InvisibleHand name (it doesn't exist).** If the user insists on the successor, it is CNET Shopping in the Chrome / Edge / Firefox stores, but recommend the domain defaults instead.

## Auth / keys
N/A.

## Usage, call examples
N/A. **The skill should never positively recommend "InvisibleHand."** If asked, surface the rebrand + the healthier replacements (`reference/domains/browser-extensions.md`).

## General experience & gotchas (踩坑)
- **Name-mapping trap**, "InvisibleHand" search hits land on CNET Shopping; don't assume continuity of quality across the rebrand.
- **Manifest V2 risk**, the successor lagged on the MV3 migration; MV2 extensions face removal as Google completes the sunset.
- **Same last-click affiliate mechanic**, checkout link rewrite, same double-counting caveat as the rest of the domain.

## Failure signals & fallback
Use **Capital One Shopping** + **Karma** (or **Coupert**), see `reference/domains/browser-extensions.md`.

## Last verified: 2026-06
