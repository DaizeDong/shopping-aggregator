# Philosophy

shopping-aggregator answers one buyer question: where to buy, and whether to buy now, at the
price the buyer would really pay. It optimizes for a ranking the buyer can act on at checkout.
It refuses to trade evidence for coverage or speed: an offer it cannot verify is reported as
unverified or as a coverage gap, never ranked as if it were known.

[SKILL.md](skills/shopping-aggregator/SKILL.md) holds the operative rules and guardrail IDs.
This file holds why each rule exists and the alternative it rejects. A change to a principle
edits both files in the same commit.

## Principles

### Rank by Landed Cost, Not Sticker Price

**Rule.** Rank every offer at what it charges at checkout: sticker plus shipping, tax and duty,
less discounts tested in the cart, on the purchase path whose own discount stack charges the
least (guardrails #3 and #16). Delayed cashback sits beside the total, never inside it.

**Why.** A sticker ranking with a shipping note beside it orders offers by a number nobody pays.
Cashback can fail after checkout through eligibility, attribution, exclusions or payout terms,
so subtracting it would promise money the buyer may never see.

**Rejects.** Sticker-price ranking with cost notes beside it; netting expected cashback or store
credit into the headline price.

### Evidence Fields Belong to the Unit

**Rule.** Every price in the [evidence unit](skills/shopping-aggregator/reference/evidence-schema.md)
carries `snapshot_ts`, `stock_state`, `variant_key`, `seller_tier`, `evidence_grade` and
`landed_cost`. Only E1 reads rank, and the top recommendation needs two independent E1 reads of
the same variant (#5b).

**Why.** Buy Box prices rotate within hours, an out-of-stock price is not an offer, retailer
domains host third-party sellers, and two variants are two products. As required fields, a
missing value shows up when units are reduced; a reminder to timestamp prices does not.

**Rejects.** Free-prose worker output; a retailer domain taken as proof of first-party sale;
averaging disagreeing snapshots instead of reading a third time (#7).

### The Collector Is Never Its Own Verifier

**Rule.** A fresh verifier that has not seen the original read re-opens every offer behind a
ranked claim and confirms price, variant, stock, seller, timestamp and grade. A fresh reviewer
reverse-searches the cheapest option for scam, counterfeit and condition risks (#8).

**Why.** The worker that fetched a price is the one least likely to notice it misread it. A
fresh context separates collection from verification, but it does not prove a different
backend, so the report states the independence actually achieved
([review guidance](skills/shopping-aggregator/reference/codex-crossval.md)).

**Rejects.** Worker self-checks; a second model's recalled prices counted as evidence (they are
E3 leads at most).

### Degrade Visibly

**Rule.** Every fallback is disclosed inline (#6), every unreached in-scope channel is a coverage
gap with a typed reason (#9), a marketplace zero needs a passing control query (#11), and a dead
or distrusted source becomes an `⚠ Avoid` tombstone instead of disappearing.

**Why.** A report that silently drops a channel looks more complete than one that names the gap,
and is worse. The typed reason separates "one login away" from "no login helps", which decides
whether the next run should ask for a login or the next refresh should look for a new route.
A tombstone such as Honey's tells a buyer who meets the tool elsewhere that it was judged, not
overlooked.

**Rejects.** Omitting unreached channels; recording a gated search's empty shell as "nobody sells
this"; backfilling a gap with another channel's numbers; deleting dead tools from the matrix.

### The Source Matrix Only Moves Forward

**Rule.** A [refresh](skills/shopping-aggregator/reference/refresh-protocol.md) adds or corrects
coverage and cites every cost, install command and activity date. It does not shrink domains,
top picks or guardrail IDs without a stated reason, and `tools/verify_matrix.py` compares source
coverage against the git baseline.

**Why.** Extensions lose affiliate networks, APIs close and repositories go quiet, so a matrix left
alone decays; a careless refresh can delete coverage as easily as it fixes it.

**Rejects.** Rewriting shards from scratch on each refresh; undated or uncited tool claims; a
`last_verified` date bumped without a real check.

### Thin Layer, Delegate the Heavy Work

**Rule.** Live reads, price history and side research go to tools on the host (Playwright,
BigGo, Keepa, other skills). The skill adds intent parsing, landed cost, seller and evidence
grading, coupon tests and the time axis.

**Why.** Scrapers, MCP servers and research skills change faster than this repository could
track. Reusing them keeps maintenance on the shopping layer, which is the part nothing else
provides.

**Rejects.** A built-in scraper, a custom MCP server, or a general research engine whose triggers
collide with market-intel.

### The Buyer Authenticates and Decides

**Rule.** The agent never enters credentials or codes, reads only product content after a login,
and places a retail order only on an explicit per-action instruction at a retailer the selected
profile allows. Lodging and flights are handed off before any booking.

**Why.** A session is the buyer's account and exposes personal data; an order spends the buyer's
money. Both need the buyer's own act, and a timeout is neither consent nor refusal.

**Rejects.** Unattended or speculative purchases; logging in with a pasted credential; guardrails
that a profile field could switch off.

### Buyer Facts Have One Private Home

**Rule.** A buyer's standing facts live only in the fields
[the config schema](skills/shopping-aggregator/reference/config.md) defines, in a config root
inside a private companion repository. Run observations and order actions go through
`scripts/ledger.py` to that root, with no fallback into this repository. A profile never holds
identity, contact or payment data.

**Why.** Copies kept in agent memory, script defaults or notes escape validation and do not move
when the buyer changes, so one person's order could be filed under another's profile. A public
fallback path would publish what someone bought and where it ships.

**Rejects.** Script defaults for buyer facts; writing observations into the repository when no
config root resolves (the run reports them in its reply instead).

### Load Only What a Step Needs

**Rule.** SKILL.md holds the steps and guardrails every run needs. Domain shards, tool docs and
procedures load only under the step that names them.

**Why.** SKILL.md loads on every invocation, so narrative there costs every run. A paragraph
belongs in SKILL.md only if the skill stops being correct without it.

**Rejects.** Restating reference content in SKILL.md; merging the per-tool docs into one file to
cut the file count, which would raise what each run loads.

## Boundaries

- Consumer buy decisions only. Seller-side research, sourcing, market sizing, SEO and social
  sentiment go to [market-intel](https://github.com/DaizeDong/market-intel).
- One comparison per request. Recurring alerts belong to an existing price tracker or a
  scheduler, not to a monitor mode inside the skill.
- No cashback redemption: buyers manage their own portal and extension accounts.
- Not an end-to-end shopping assistant; a buyer who wants one is pointed to the assistants in
  the [AI shopping assistants](skills/shopping-aggregator/reference/domains/ai-shopping-assistants.md)
  shard.
- Rental cars, rail, cruises and package tours need a separate workflow.

## Checking a Change

Before accepting a change to the workflow, the matrix or a guardrail, ask:

1. Does it fix the framing that produced the failure, or patch one symptom?
2. Is the behavior carried by the workflow's structure (a required field, a step), or only by a
   sentence asking for it?
3. Could coverage shrink without anyone seeing it?
4. Does it reuse a host tool, or rebuild one?
5. Will any degradation be visible in the report?
