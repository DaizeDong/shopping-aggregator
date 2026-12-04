# shopping-aggregator

<!-- generated:languages -->
**English** | [简体中文](README_CN.md)
<!-- /generated:languages -->

Compare consumer purchases by what you would actually pay at checkout, with every price
read live, dated and verified, and buy on your explicit instruction.

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v3.0.2](https://img.shields.io/badge/Version-v3.0.2-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v3](https://img.shields.io/badge/Config%20Schema-v3-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## What It Is

shopping-aggregator is a Claude Code skill for consumer buying decisions: where to buy a
product, whether a price is a good deal, whether to wait for a sale, and which flight or
hotel rate is really cheapest. It routes a buy intent to the shopping domains in its
[source index](skills/shopping-aggregator/reference/sources-index.md) (US retail, Taobao
and JD, cross-border, coupons and extensions, travel and more), delegates live reads and
price history to the tools already on your host (Playwright, BigGo, Keepa and others), and
adds the shopping layer: matching the exact variant, ranking by landed cost after verified
discounts, grading seller and evidence, testing coupons in the cart, and listing every
channel it could not reach.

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

## Install

<!-- generated:install -->
```text
/plugin install github:DaizeDong/shopping-aggregator
```
<!-- /generated:install -->

The skill's scripts need `jsonschema>=4.17` and the `fleet_guards` package from a local
fleet-guards checkout. Create an empty PRIVATE repository for your companion, clone it, then:

```bash
pip install "jsonschema>=4.17"
pip install -e "$(git config --get fleet.guards)"
python skills/shopping-aggregator/scripts/config_cli.py init --config-dir <clone>
python skills/shopping-aggregator/scripts/config_cli.py doctor --config-dir <clone>  # lists each value to set
python skills/shopping-aggregator/scripts/verify_config.py --config-dir <clone>   # READY once the profile is filled
```

Without a companion the skill still compares prices and asks for the buyer facts it
needs, but it never submits an order itself. The companion's layout is declared in
[layout.json](layout.json), one tree with a description on every node.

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
