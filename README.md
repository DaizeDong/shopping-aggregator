# shopping-aggregator

<!-- generated:languages -->
**English** | [简体中文](README_CN.md)
<!-- /generated:languages -->

A price comparison skill for Claude Code that helps shoppers find the lowest verified checkout total across stores.

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v3.1.0](https://img.shields.io/badge/Version-v3.1.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v3](https://img.shields.io/badge/Config%20Schema-v3-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

Ask where to buy a particular model or whether to wait for a sale. The skill checks the same variant at each store, adds shipping, tax and duty, and counts discounts that work in the cart. You get a dated ranking with stock and seller details. It shows delayed cashback separately, flags unknown costs and lists stores it could not check. For buy-or-wait decisions, it looks for price history.

Each buyer's market, memberships and checkout permissions live in a PRIVATE companion
repository, so the same skill can buy for several people without mixing their profiles or
ledgers. The workflow and its guardrails are in
[SKILL.md](skills/shopping-aggregator/SKILL.md); every setting, its default and how to set it
are in [CONFIG.md](CONFIG.md), generated from [config.schema.json](config.schema.json).

It is not:

- A seller-side or market-research tool. Category research, FBA and wholesale sourcing,
  SEO and social sentiment belong to [market-intel](https://github.com/DaizeDong/market-intel).
- A shopping engine, an MCP server or a price-alert service. It orchestrates existing
  sources and runs one comparison at a time; for recurring alerts it recommends an
  existing tracker.
- An unattended buyer. It never authenticates for you, never orders without a per-action
  instruction, never redeems cashback for you, and hands lodging and flights off before
  any booking.

## Alternatives

<!-- generated:comparison -->
| Project | When to Use It | What You Get |
|---|---|---|
| **[shopping-aggregator](skills/shopping-aggregator/SKILL.md)** | Compare checkout totals for the same product, or compare hotel rates and airfares | Ranked offers with seller, stock, cart-tested discounts and gaps in coverage |
| [Claude the Price Hunter](https://github.com/gustavohsouza/claude-the-price-hunter#what-it-does) | Find the same product on Brazilian marketplaces by text or photo | Totals after shipping, taxes and coupons, with carts prepared for the cheapest and fastest options |
| [Firecrawl Shop](https://github.com/firecrawl/skills/blob/main/skills/workflows/firecrawl-shop/SKILL.md) | Choose a product within a budget using retailer pages and reviews | A sourced recommendation comparing models, sellers, prices and review findings |
| [maishou](https://github.com/aahl/skills/blob/main/skills/maishou/SKILL.md) | Search Chinese marketplaces such as Taobao, JD.com and Pinduoduo by keyword | Prices and coupons, with a detail lookup for the purchase link |
| [PriceWin Price Comparison](https://github.com/Price-Win/pricewin-skills-hub/blob/main/skills/pricewin-price-comparison/SKILL.md) | Compare hotel rates for specific dates through the PriceWin MCP server | Rates by booking site, with cancellation deadlines for OpenTravel rate plans |
| [claude-buy-skill](https://github.com/kirvahe/claude-buy-skill#features) | Research products by name, photo or description using a Spain store preset | Unit prices and price history, with separate modes for research, adding to cart and checkout |

Project documentation checked on 2026-12-06.

- With the synthetic quote evaluated at 12:00 UTC on 2030-01-02, the airfare calculator returned USD 140.00 for a USD 100 fare, USD 10 tax, USD 20 checked baggage and USD 10 seat selection. (2026-12-06, [evidence](skills/shopping-aggregator/reference/domains/air-travel.md#reproduce-the-sample-total))
- Claude Code 2.1.337 installed and enabled this plugin from a local checkout in a fresh configuration with `claude plugin install shopping-aggregator --marketplace ./`. (2026-12-06, [marketplace.json](.claude-plugin/marketplace.json))
<!-- /generated:comparison -->

## Install

The first command runs inside Claude Code 2.1.275 or later. Run the second in a terminal to install with the skills CLI.

<!-- generated:install -->
```text
/plugin install shopping-aggregator --marketplace DaizeDong/shopping-aggregator
```

```bash
npx skills add DaizeDong/shopping-aggregator
```
<!-- /generated:install -->

For a price comparison, give the agent a browser or a retailer data source it can read. It can ask for your destination and preferences as needed. Saved profiles, order records and agent checkout require a private companion.

To configure one, run the commands below from a clone of this repository. You need Python, `jsonschema>=4.17` and a local fleet-guards checkout whose path is set in the `fleet.guards` Git configuration. Use an empty private repository you have cloned as `<clone>`.

```bash
pip install "jsonschema>=4.17"
pip install -e "$(git config --get fleet.guards)"
python skills/shopping-aggregator/scripts/config_cli.py init --config-dir <clone>
python skills/shopping-aggregator/scripts/config_cli.py doctor --config-dir <clone>  # lists each value to set
python skills/shopping-aggregator/scripts/verify_config.py --config-dir <clone>   # READY once the profile is filled
```

See [layout.json](layout.json) for the companion directory structure.

## Limits

- Results depend on the sources connected on the host; a missing source becomes a stated
  coverage gap, not a guess.
- Tool notes and data tables are dated leads. Every run re-verifies the prices, terms and
  duty rules it relies on, so a note can be out of date without the answer being wrong,
  but a stale note can cost a run extra reads.
- Logged-in channels need you to sign in during a run; a declined or unattended login is
  reported as a typed gap.
- Purchases are retail only, at retailers where the selected profile allows agent checkout.

## Documentation

<!-- generated:docs -->
- [CONFIG.md](CONFIG.md)
- [PHILOSOPHY.md](PHILOSOPHY.md)
- [ROADMAP.md](ROADMAP.md)
<!-- /generated:docs -->

## Acknowledgements and Citation

Built with [skill-smith](https://github.com/DaizeDong/skill-smith) (MIT); shopping-aggregator keeps its own [LICENSE](LICENSE). To cite shopping-aggregator, use [CITATION.cff](CITATION.cff) ("Cite this repository" on GitHub).

## License

MIT, see [LICENSE](LICENSE).
