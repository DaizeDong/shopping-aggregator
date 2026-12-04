# Configuration

Everything shopping-aggregator reads from its private companion. The schema is [config.schema.json](config.schema.json); the blocks below are generated from it, the storage contract and the migrations, and the prose around them covers workflows.

To upgrade a companion after a release, run `python skills/shopping-aggregator/scripts/config_cli.py migrate`, read the plan, then rerun it with `--apply` and commit in the companion.

A companion is one buyer: `config/profile.json` says who is buying (market, ship-to ZIP, memberships, checkout permissions, purchase defaults), `config/registry.json` which optional sources are set up, and `config/forwarders/<name>.json` one private rate table per parcel forwarder the profile names. A file holds only what its owner chose; everything left out takes the default shown below. `config_cli.py show` prints the effective view in your own terminal, and `config_cli.py doctor` says what is still missing. Run DATA (the observation and purchase ledgers and the cache) lives in the same companion under `data/` and is defined in [reference/ledgers.md](skills/shopping-aggregator/reference/ledgers.md).

The scripts need `jsonschema>=4.17` and the `fleet_guards` package (install it from a fleet-guards checkout with `pip install -e "$(git config --get fleet.guards)"`). The skill's own doctor, `python skills/shopping-aggregator/scripts/verify_config.py`, loads the configuration and then checks the companion's layout, ignore rules, ledgers and environment.

## What a Profile Never Holds

A profile holds what changes a price or a route, not who the person is: no street address, phone number, email address, date of birth, card, account or routing number, credential, balance, passport or license number. Every object is closed, so the only free keys are preference categories, and ordinary category words stay usable there, including ones that contain a sensitive word (rolling-pin, passport-cover, credit-card, no-store-card). The profile check refuses such data in two ways:

- **By shape, in every value and every key**: email addresses; digit runs of nine or more digits once separators are removed (phone, card, account and routing numbers); street addresses (a house number, a name and a street suffix, the suffix after the number in some countries, and PO boxes); long mixed letter-and-digit runs that look like tokens or cookies; and a preference that is only a date.
- **By name**: keys whose words, read together, label a credential or an identity number (password, PIN, CVV, SSN, IBAN, routing number, passport number, card or account number, API key, date of birth). A category that merely contains such a word is not refused.

A balance or a date of birth written as plain words cannot be recognised by its shape, so never put one in free text. Every report names the field path of a refusal and never the value; a key that is itself unsafe to print appears as `<key>`. The card's billing address, which checkout automation outside this skill needs, is the declared secret `billing_address`, never a profile field.

`purchase_defaults` holds only the answers the guardrails leave to the buyer. Stacking every eligible discount, clipping coupons, checking each discount line on the final page and asking before any other commitment are the purchase rules in SKILL.md, the same for every buyer, so the schema has no field that could turn them off. An instruction in the current conversation overrides a default for that run only and does not edit the file.

## Checkout Permissions

An `accounts` entry applies to exactly its host. `checkout` says who may submit an order there: `agent` (the agent may drive checkout after an explicit instruction), `owner-browser` (the retailer blocks automation, so the agent prepares the cart and the owner submits it in their own browser) or `none` (no orders through this account, neither submitted nor prepared). A retailer without an entry, or a run whose configuration does not load, is treated as `owner-browser`. A checkout runner the owner supplies (the `amazon_checkout_runner` asset) is used only when `registry /tools` lists it installed and the account says `agent`.

## Forwarder Tables

A forwarder's rate table has no public source, so it stays private next to the profile that uses it, in one shape for every forwarder so a landed-cost step reads any table the same way. The profile names the forwarder in `/forwarders/*/name`, and its table is `config/forwarders/<name>.json`. The table alone says whether rates are duty-inclusive. The forwarder check requires a table for every named forwarder, every class zone to be one of `zones`, and a profile zone, when set, to be the one whose prefixes contain the ship-to ZIP.

## Several Buyers

Each buyer has a companion of their own. Another person's usually lives in the `people` node, `<companion>/data/people/<id>/`, created with `config_cli.py init --config-dir <companion>/data/people/<id>` and filled with `set`. Select it for a whole run by passing `--config-dir <that path>` to every `scripts/` command, because environment variables do not carry between an agent's tool calls, and by setting `SHOPPING_AGGREGATOR_CONFIG=<that path>` in the same command line as every `tools/` command, which follow only the environment. `verify_config.py --all` checks every companion in the `people` node too and fails when two share a `profile_id`. `SHOPPING_AGGREGATOR_DATA_DIR` is retired and stops every command while it is set, as does a set-but-empty or set-but-missing `SHOPPING_AGGREGATOR_CONFIG`. Every report names the `profile_id` it used, and a purchase row whose `profile_id` differs from the selected companion's is refused.

## Changing a Profile

Run `git -C <companion> pull --rebase` first, then change one value with `config_cli.py set profile <pointer> <value>` (or `unset` to return to the default), run the doctor, and commit and push in the companion. The agent changes a profile only when its owner states a new fact ("I cancelled that membership", "I moved"), sets `confirmed_on` or `effective_from` to the date it was stated, and never infers a change from a page it read.

## First Setup

<!-- generated:config-setup -->
Discovery: `--config-dir`, then `SHOPPING_AGGREGATOR_CONFIG`, then `SHOPPING_AGGREGATOR_DATA_DIR` when it ends in `data`, then a proven sibling `shopping-aggregator-config`.

```bash
python skills/shopping-aggregator/scripts/config_cli.py init --config-dir <private-clone>
python skills/shopping-aggregator/scripts/config_cli.py set profile /profile_id <value>
python skills/shopping-aggregator/scripts/config_cli.py set profile /label <value>
python skills/shopping-aggregator/scripts/config_cli.py set profile /market/country <value>
python skills/shopping-aggregator/scripts/config_cli.py set profile /market/currency <value>
python skills/shopping-aggregator/scripts/config_cli.py set profile /market/locale <value>
python skills/shopping-aggregator/scripts/config_cli.py set profile /ship_to/zip <value>
python skills/shopping-aggregator/scripts/config_cli.py set profile /ship_to/effective_from <value>
python skills/shopping-aggregator/scripts/config_cli.py set profile /purchase_defaults/subscriptions <value>
python skills/shopping-aggregator/scripts/config_cli.py doctor
```
<!-- /generated:config-setup -->

## Documents

<!-- generated:config-documents -->
| Document | Path | Shape | Activity |
|---|---|---|---|
| `profile` | `config/profile.json` | single | always active |
| `registry` | `config/registry.json` | single | always active |
| `forwarders` | `config/forwarders/*.json` | collection, one file per item | always active |
<!-- /generated:config-documents -->

## Fields

<!-- generated:config-fields -->
### `profile`

| Pointer | Type | Default | Scope | Override | Description |
|---|---|---|---|---|---|
| `/profile_id` | string | required | per-user |  | Stable id of this buyer; every purchase row carries it and every report header names it. |
| `/label` | string | required | per-user |  | Short label for reports, not a legal name. |
| `/market` | group | always active | | | The buying market. |
| `/market/country` | string | required | per-user |  | ISO 3166-1 alpha-2 code; selects the domain set and the BigGo region. |
| `/market/currency` | string | required | per-user |  | ISO 4217 code the report converts into. |
| `/market/locale` | string | required | per-user |  | Page language and number format, such as en-US. |
| `/ship_to` | group | always active | | | The destination; never a street address. |
| `/ship_to/zip` | string | required | per-user |  | Postal code for store-zoned prices, local stock and tax; in a US market 12345 or 12345-6789. |
| `/ship_to/state` | string or null | `null` | per-user |  | Region code; in a US market the two-letter state, required there, which selects the row of data/us-sales-tax.json. Null means no region. |
| `/ship_to/city` | string or null | `null` | per-user |  | City for pickup and local-store reads; null means not given. |
| `/ship_to/effective_from` | string | required | per-user |  | Date this destination became current. |
| `/memberships` | array of object | `[]` | per-user |  | Paid programs held; a member-only price counts only through one of these. |
| `/memberships/*/program` | string | required | per-user |  | Program id. |
| `/memberships/*/tier` | string or null | `null` | per-user |  | Tier id; null when the program has one tier. |
| `/memberships/*/perks` | array of string | `[]` | per-user |  | Perk ids such as free-shipping, member-price or cash-back. |
| `/memberships/*/cash_back_pct` | number or null | `null` | per-user |  | Cash-back rate in percent; null when none. |
| `/memberships/*/confirmed_on` | string | required | per-user |  | Date the membership was last confirmed; a report relying on an older one says so. |
| `/not_held` | array of string | `[]` | per-user |  | Programs confirmed not held, so member-only prices become conditional rows. |
| `/store_credit` | array of string | `[]` | per-user |  | Kinds of stored value on the buyer's accounts, such as a gift card; never an amount. |
| `/purchase_defaults` | group | always active | | | The answers the guardrails leave to the buyer; an instruction in the conversation overrides them for one run. |
| `/purchase_defaults/subscriptions` | string: `"accept-fee-free"`, `"ask"`, `"decline"` | required | per-user |  | When the cheapest stack is a subscription cancellable without fee: buy it on announcement, ask first, or leave subscriptions out. |
| `/purchase_defaults/subscription_interval` | string | `"page-default"` | per-user |  | Interval used when the buyer names none: page-default (the page's own) or N-days, N-weeks, N-months. |
| `/risk` | group | always active | | | Cutoffs for seller trust and research depth. |
| `/risk/marketplace_min_rating_pct` | number | `95` | per-user |  | Lowest marketplace seller rating, in percent, that a ranked offer may have (SKILL.md Step 6). |
| `/risk/marketplace_min_ratings` | integer | `500` | per-user |  | Fewest seller ratings a ranked marketplace offer may have (SKILL.md Step 6). |
| `/risk/deep_depth_usd` | number | `500` | per-user |  | Ticket size in USD that earns deep research depth (SKILL.md Step 2). |
| `/accounts` | array of object | `[]` | per-user |  | Retailer accounts and who may submit an order there; a retailer without an entry is treated as owner-browser. |
| `/accounts/*/retailer` | string | required | per-user |  | Lowercase retailer host, such as example.com. |
| `/accounts/*/checkout` | string: `"agent"`, `"owner-browser"`, `"none"` | required | per-user |  | Who may submit an order: agent (after an explicit instruction), owner-browser (the agent prepares the cart) or none. |
| `/accounts/*/session` | string or null | `null` | per-user |  | Session-store group as <store>:<group>; cookies stay in that store and never enter the companion. |
| `/accounts/*/identity` | string or null | `null` | per-user |  | Label for which of the person's identities owns the account, never the address itself. |
| `/home_stores` | array of object | `[]` | per-user |  | Store ids for zoned prices and pickup. |
| `/home_stores/*/retailer` | string | required | per-user |  | Retailer host. |
| `/home_stores/*/store` | string | required | per-user |  | The retailer's store id. |
| `/travel` | group | always active | | | Defaults for flights and hotels; a null field is asked for in the run. |
| `/travel/home_airports` | array of string | `[]` | per-user |  | IATA codes of the airports a trip may start from. |
| `/travel/cabin` | string or null: `"economy"`, `"premium-economy"`, `"business"`, `"first"`, `null` | `null` | per-user |  | Default cabin; null means ask. |
| `/travel/checked_bags` | integer or null | `null` | per-user |  | Checked bags priced into a fare; null means ask. |
| `/travel/payment_currency` | string or null | `null` | per-user |  | ISO 4217 currency the traveler pays in; null means the market currency. |
| `/travel/hotel_adults` | integer or null | `null` | per-user |  | Adults per hotel room; null means ask. |
| `/off_limits` | array of string | `[]` | per-user |  | Platforms the agent must not automate while logged in. |
| `/forwarders` | array of object | `[]` | per-user |  | Parcel forwarders the buyer uses; each needs a rate table in config/forwarders/<name>.json. |
| `/forwarders/*/name` | string | required | per-user |  | Forwarder name; its rate table is config/forwarders/<name>.json. |
| `/forwarders/*/zone` | string or null | `null` | per-user |  | Zone of the ship-to ZIP in that table; it must be the zone whose prefixes contain the ZIP. Null means the run derives it. |
| `/preferences` | object | `{}` | per-user |  | Buying preferences (sizes, scent, firmness) in words, keyed by a kebab-case category of at most 40 characters; a bare date is refused. |

- `/profile_id`: Synthetic example: `"buyer-a"`.
- `/label`: Synthetic example: `"Synthetic buyer buyer-a"`.
- `/market/country`: Synthetic example: `"US"`.
- `/market/currency`: Synthetic example: `"USD"`.
- `/market/locale`: Synthetic example: `"en-US"`.
- `/ship_to/zip`: Synthetic example: `"10001"`.
- `/ship_to/state`: Synthetic example: `"NY"`.
- `/ship_to/city`: Synthetic example: `"New York"`.
- `/ship_to/effective_from`: Synthetic example: `"2000-01-01"`.
- `/memberships/*/program`: Synthetic example: `"example-club"`.
- `/memberships/*/perks`: Synthetic example: `["free-shipping", "member-price"]`.
- `/memberships/*/confirmed_on`: Synthetic example: `"2000-01-01"`.
- `/not_held`: Synthetic example: `["example-club"]`.
- `/store_credit`: Synthetic example: `["gift-card"]`.
- `/purchase_defaults/subscriptions`: It has no default so that nobody's commitment policy is chosen for them. Synthetic example: `"ask"`.
- `/accounts/*/retailer`: Synthetic example: `"example-retailer.com"`.
- `/accounts/*/checkout`: Synthetic example: `"owner-browser"`.
- `/accounts/*/session`: Synthetic example: `"session-store:example"`.
- `/home_stores/*/retailer`: Synthetic example: `"example-retailer.com"`.
- `/home_stores/*/store`: Synthetic example: `"store-0001"`.
- `/travel/home_airports`: Synthetic example: `["JFK", "EWR"]`.
- `/off_limits`: Synthetic example: `["example-social-market"]`.
- `/forwarders/*/name`: Synthetic example: `"example-forwarder"`.
- `/forwarders/*/zone`: Synthetic example: `"1"`.
- `/preferences`: Synthetic example: `{"example-category": "Synthetic preference text."}`.

### `registry`

| Pointer | Type | Default | Scope | Override | Description |
|---|---|---|---|---|---|
| `/tools` | array of object | `[]` | per-machine |  | Installed or tried sources (MCP servers, REST and python-lib tools); an absent tool is a coverage gap, not a guess. |
| `/tools/*/slug` | string | required | per-machine |  | Tool slug; its credentials, when it needs any, are KEY=VALUE lines in the companion's secrets/tools.env. |
| `/tools/*/installed` | boolean | required | per-machine |  | Whether the tool works on this machine. |
| `/tools/*/transport` | string or null: `"stdio"`, `"http"`, `"sse"`, `"rest"`, `"python-lib"`, `null` | `null` | per-machine |  | How the tool is reached; null when not recorded. |
| `/tools/*/notes` | string or null | `null` | per-machine |  | Free text about setup or limits; never a credential. |

- `/tools/*/slug`: Synthetic example: `"biggo-mcp"`.
- `/tools/*/installed`: Synthetic example: `true`.
- `/tools/*/transport`: Synthetic example: `"stdio"`.
- `/tools/*/notes`: Synthetic example: `"Synthetic note."`.

### `forwarders`

Each file `config/forwarders/*.json` is one item; the file name is its key.

| Pointer | Type | Default | Scope | Override | Description |
|---|---|---|---|---|---|
| `/currency` | string | required | shared |  | ISO 4217 currency of every rate. |
| `/duty_inclusive` | boolean | required | shared |  | Duties and import taxes are inside the rate, so the duty table is not applied on top. |
| `/zone_by` | string: `"zip-first-digit"` | required | shared |  | How a destination maps to a zone. |
| `/zones` | object | required | shared |  | Zone id to the postal-code prefixes it covers; at least one zone. |
| `/classes` | object | required | shared |  | Goods class (kebab-case) to zone id to weight tiers; every zone id must be one of zones. |
| `/volumetric_divisor_cm` | number or null | `null` | shared |  | Volumetric weight = L x W x H (cm) / divisor, billing the larger weight; null when the table has none. |
| `/min_billable_kg` | number or null | `null` | shared |  | Smallest billable weight; null when none. |
| `/notes` | string or null | `null` | shared |  | Surcharges, transit time, liability. |
| `/source` | string | required | shared |  | Where the table came from. |
| `/verified_date` | string | required | shared |  | When the table was last confirmed. |

- `/currency`: Synthetic example: `"USD"`.
- `/duty_inclusive`: Synthetic example: `true`.
- `/zone_by`: Synthetic example: `"zip-first-digit"`.
- `/zones`: Synthetic example: `{"1": ["0", "1"], "2": ["2", "3", "4"]}`.
- `/classes`: Synthetic example: `{"general": {"1": [{"min_kg": 0, "max_kg": null, "rate_per_kg": 1.0}], "2": [{"min_kg": 0, "max_kg": null, "rate_per_kg": 1.5}]}}`.
- `/source`: Synthetic example: `"Synthetic example generated by tools/make_fixtures.py"`.
- `/verified_date`: Synthetic example: `"2000-01-01"`.
<!-- /generated:config-fields -->

## Assets

<!-- generated:config-assets -->
| Asset | Path | Format | Required | Description |
|---|---|---|---|---|
| `amazon_checkout_runner` | `config/runners/amazon_buy.py` | text | no | Owner-supplied script that drives Amazon checkout in a real browser when the automation browser is refused; used only when registry /tools lists it installed and the profile's amazon.com account allows agent checkout. |
<!-- /generated:config-assets -->

## Secrets

<!-- generated:config-secrets -->
Resolved only inside a run, first present source first; never printed.

| Secret | Sources in Order | Description |
|---|---|---|
| `billing_address` | `node:billing-address` | The address the payment card is registered at, read only by an external checkout tool; no script of this skill resolves it. |
<!-- /generated:config-secrets -->

## Environment

<!-- generated:config-env -->
| Variable | Type | Description |
|---|---|---|
| `CLAUDE_MACHINE_ID` | string | This machine's fixed id; names its lane in each per-machine ledger. Ledger writes refuse while it is unset. |
| `CLAUDE_MACHINE_ROLE` | string | secondary marks the machine that must not cause outside side effects; unset means primary. |
<!-- /generated:config-env -->

## Versions

<!-- generated:config-versions -->
- Schema 1 (transform): Adopt config.schema.json: profile.json and registry.json move to config/, each forwarder rate table to config/forwarders/<name>.json, and the people/ README is retired.
- Schema 2 (transform): Move each per-machine ledger lane to data/observations/<machine>.jsonl or data/purchases/<machine>.jsonl; a lane not named by a machine id becomes the legacy lane.
- Schema 3 (layout): Adopt layout.json: unreconciled rows and storage receipts move to data/archive/, the checkout runner to config/runners/, tool credentials to secrets/tools.env, the activity cache and write staging leave the companion, and placeholder files go.
<!-- /generated:config-versions -->
