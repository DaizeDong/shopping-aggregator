#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_fixtures -- every FIXTURE in this repository is generated, because a real record cannot be.

The examples a fresh clone ships (the config-root shapes, the observation ledger shape and the
flight-quote shape) are the files most likely to receive a pasted real record: the nearest
realistic example is always the operator's own. So they are OUTPUT of the tables below, never
edited by hand. fleet-guards `data_boundary.py` re-runs this generator with `--out` and requires
every declared FIXTURE to be byte-identical to what it produces; a pasted real row stops matching.

    python tools/make_fixtures.py              regenerate in place
    python tools/make_fixtures.py --out DIR    write to DIR (used by data_boundary.py)

Stdlib only. Deterministic: no clock, no randomness, no environment. Same tables -> same bytes.
"""
import argparse
import json
import os
import sys

# Invented or mass-market items only; never something because someone actually bought it.
REFERENCE_SKUS = {
    "headphones":  "Sony WH-1000XM5",
    "multicooker": "Instant Pot Duo 6qt",
}

# The repository's declared placeholder ZIP. An example never ships to a real address.
SYNTHETIC_ZIP = "10001"

SKILL_DIR = os.path.join("skills", "shopping-aggregator")
CONFIG_DIR = os.path.join(SKILL_DIR, "config")
LIVE_RUNS = os.path.join(SKILL_DIR, "metrics", "live-runs.jsonl.example")
FLIGHT_QUOTE = os.path.join(SKILL_DIR, "scripts", "flight-quote-fixture.json")


def repo_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def live_run_examples():
    """Generate the public observation schema using invented source events only."""
    base = {"ts": "2000-01-01T00:00:00Z", "domain": "example-domain", "source": "example-source",
            "user_correction": None}
    return [{**base, "outcome": "verified", "detail": "Synthetic source check."},
            {**base, "outcome": "dead", "detail": "Synthetic retired source."},
            {**base, "outcome": "coverage_gap", "gap_reason": "session-gated-unattended",
             "detail": "Synthetic login handoff received no operator response."}]


def render_live_run_examples():
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in live_run_examples())


def profile_example(profile_id="buyer-a", zip_code=SYNTHETIC_ZIP):
    """A complete, conforming synthetic profile."""
    return {
        "schema_version": 1,
        "profile_id": profile_id,
        "label": "Synthetic buyer %s" % profile_id,
        "market": {"country": "US", "currency": "USD", "locale": "en-US"},
        "ship_to": {"zip": zip_code, "state": "NY", "city": "New York", "effective_from": "2000-01-01"},
        "memberships": [
            {"program": "acme-plus", "tier": "standard", "perks": ["free-shipping", "cash-back"],
             "cash_back_pct": 2, "confirmed_on": "2000-01-01"},
            {"program": "acme-warehouse-club", "perks": ["member-price"], "confirmed_on": "2000-01-01"},
        ],
        "not_held": ["acme-store-card"],
        "store_credit": ["acme-gift-card"],
        "purchase_defaults": {"subscriptions": "accept-fee-free", "subscription_interval": "page-default"},
        "risk": {"marketplace_min_rating_pct": 95, "marketplace_min_ratings": 500, "deep_depth_usd": 500},
        "accounts": [
            {"retailer": "example-retailer.com", "session": "session-store:example", "checkout": "agent",
             "identity": "primary"},
            {"retailer": "example-warehouse.com", "checkout": "owner-browser"},
        ],
        "home_stores": [{"retailer": "example-retailer.com", "store": "store-0001"}],
        "travel": {"home_airports": ["AAA", "AAB"], "cabin": "economy", "checked_bags": 1,
                   "payment_currency": "USD", "hotel_adults": 2},
        "off_limits": ["example-social-market"],
        "forwarders": [{"name": "example-forwarder", "zone": "1", "duty_inclusive": True,
                        "rate_table": "reference/forwarder-example-forwarder.json"}],
        "preferences": {"example-category": "Synthetic preference text."},
    }


def registry_example():
    return {"schema_version": 1, "skill": "shopping-aggregator", "tools": [
        {"slug": "playwright-mcp", "installed": True, "transport": "stdio",
         "notes": "Browser reads; checkout may need a non-automation browser."},
        {"slug": "biggo-mcp", "installed": True, "transport": "stdio",
         "notes": "Region must match profile.market.country."},
        {"slug": "keepa", "installed": False, "transport": "rest"},
    ]}


def purchase_examples(profile_id="buyer-a"):
    """Three invented order actions, one per path; none mirrors any real order's shape."""
    base = {"profile_id": profile_id, "retailer": "example-retailer.com", "paid_with": "card"}
    return [
        {"ts": "2000-01-01T00:00:00Z", **base, "order_ref": "EX-0001", "item": REFERENCE_SKUS["headphones"],
         "variant_key": "example|headphones|black|new", "path": "one-time", "quantity": 1,
         "items_total": 300.0, "tax": 24.0, "discounts": [{"type": "code", "amount": 30.0, "mark": "cart_tested"}],
         "charged_total": 294.0, "status": "placed", "notes": "Synthetic row."},
        {"ts": "2000-01-02T00:00:00Z", **base, "order_ref": "EX-0002", "item": REFERENCE_SKUS["multicooker"],
         "variant_key": "example|multicooker|6qt|new", "path": "subscription", "quantity": 1,
         "items_total": 80.0, "tax": 0.0,
         "discounts": [{"type": "subscription", "amount": 12.0, "mark": "cart_tested"},
                       {"type": "portal", "amount": 2.0, "mark": "paid_later"}],
         "charged_total": 68.0, "status": "placed",
         "subscription": {"interval": "6-weeks", "next_delivery": "2000-02-13"}, "notes": "Synthetic row."},
        {"ts": "2000-01-03T00:00:00Z", **base, "order_ref": "EX-0003", "item": REFERENCE_SKUS["multicooker"],
         "variant_key": "example|multicooker|6qt|new|2-pack", "path": "multi-pack", "quantity": 1,
         "items_total": 150.0, "tax": 0.0, "discounts": [], "charged_total": 150.0, "status": "returned",
         "notes": "Synthetic row."},
    ]


def forwarder_table_example(name="example-forwarder"):
    """A synthetic forwarder rate table; the example profile's rate_table points at this shape."""
    def tiers(base):
        return [{"min_kg": 1, "max_kg": 10, "rate_per_kg": base},
                {"min_kg": 10, "max_kg": None, "rate_per_kg": base - 2}]
    return {
        "schema_version": 1,
        "name": name,
        "currency": "USD",
        "duty_inclusive": True,
        "zone_by": "zip-first-digit",
        "zones": {"1": ["0", "1", "2", "3", "4"], "2": ["5", "6", "7", "8", "9"]},
        "classes": {"general": {"1": tiers(10), "2": tiers(12)},
                    "sensitive": {"1": tiers(15), "2": tiers(17)}},
        "volumetric_divisor_cm": 6000,
        "min_billable_kg": 1,
        "notes": "Synthetic table. Billable weight is the larger of actual and volumetric weight.",
        "source": "Synthetic example generated by tools/make_fixtures.py",
        "verified_date": "2000-01-01",
    }


def render_config_examples():
    """Basename -> text for every config example, in a fixed order."""
    return {
        "profile.json.example": json.dumps(profile_example(), indent=2, ensure_ascii=False) + "\n",
        "forwarder-table.json.example": json.dumps(forwarder_table_example(), indent=2,
                                                   ensure_ascii=False) + "\n",
        "registry.json.example": json.dumps(registry_example(), indent=2, ensure_ascii=False) + "\n",
        "purchases.jsonl.example": "".join(json.dumps(row, ensure_ascii=False) + "\n"
                                           for row in purchase_examples()),
    }


def flight_quote():
    """Invented selected-source fields; example.com never proves a live airfare."""
    return {"synthetic": True, "variant_key": "example-flight-standard-one-bag", "currency": "USD",
            "terms": {key: {"status": "verified", "value": value} for key, value in
                      {"fare": "100", "tax": "10", "checked_bags": "20", "seat_selection": "10",
                       "cabin_bags": "0", "payment_fx": "0", "fare_brand": "Example Standard",
                       "refund_terms": "Example nonrefundable"}.items()},
            "sources": [{"source_url": "https://example.com/booking", "fetched_at": "2030-01-02T11:00:00+00:00",
                         "variant_key": "example-flight-standard-one-bag", "evidence_grade": "E1", "selected": True,
                         "transport_id": transport} for transport in ("synthetic-browser", "synthetic-api")]}


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    # newline="\n": never let Windows translate this to CRLF -- the bytes are the contract.
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser(description="Generate the synthetic FIXTURE files.")
    ap.add_argument("--out", help="write fixtures into this directory (default: regenerate in place)")
    a = ap.parse_args()
    files = {LIVE_RUNS: render_live_run_examples(),
             FLIGHT_QUOTE: json.dumps(flight_quote(), indent=2) + "\n"}
    files.update({os.path.join(CONFIG_DIR, name): text for name, text in render_config_examples().items()})
    for rel, text in files.items():
        write(os.path.join(a.out, os.path.basename(rel)) if a.out else os.path.join(repo_root(), rel), text)
    print("make_fixtures: wrote %d fixture(s)" % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
