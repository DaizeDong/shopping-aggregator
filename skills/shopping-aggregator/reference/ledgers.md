# shopping-aggregator, Ledgers and Storage

This document defines the run DATA a shopping run writes into the buyer's PRIVATE companion: the two
append-only ledgers under `data/`, the rebuildable cache, and how the companion is kept private.
Configuration (the profile, the source registry and forwarder rate tables) is defined in
[CONFIG.md](../../../CONFIG.md); every companion path is declared in
[storage.contract.json](../../../storage.contract.json).

## Ledgers

Both ledgers are append-only JSON Lines under `<companion>/data/`, and `scripts/ledger.py` is their only writer. Pass the row on standard input, read as UTF-8 whatever the console code page; `--row '<json>'` works only in POSIX shells, because Windows PowerShell 5 strips the quotes inside it. A row file, if you use one, must live outside this repository: the writer refuses one inside it, and a `row.json` at this repository's root is sealed.

```bash
python scripts/ledger.py append live-runs --row-file - --config-dir <companion> <<'EOF'
{"domain": "example-domain", "source": "example-source", "outcome": "verified", "detail": "...", "user_correction": null}
EOF
python scripts/ledger.py check --config-dir <companion>
```

In PowerShell, pipe the row: `'{"domain": ...}' | python scripts/ledger.py append live-runs --row-file - --config-dir <companion>`.

The writer stamps `ts` when the row has none (a `ts` that is present must be an ISO-8601 date or date-time), validates the row before opening anything and refuses even what the checker only warns about, checks that the destination is inside the companion's `data/` in a separate versioned companion outside this tool repository (path checks only, with no runtime visibility proof), and replaces the file atomically under a lock kept in that repository's git directory, so concurrent appends cannot drop each other's rows. It escapes the three characters that some readers treat as line breaks (U+2028, U+2029, U+0085), so every row stays one line. A row that is invalid is fixed and appended again; any other refusal is reported in the reply, and nothing is written anywhere else (SKILL.md Step 7). `check` reports invalid rows and exits 0 when no companion is initialized at all.

Both ledgers are directories of per-machine lanes: `scripts/ledger.py` appends to `<ledger>.d/<CLAUDE_MACHINE_ID>.jsonl` (for example `purchases.jsonl.d/node-a.jsonl`) and refuses the write when `CLAUDE_MACHINE_ID` is unset; `check`, the doctor and `tools/refresh_priority.py` read every lane. Two machines therefore never append to the same file.

A `data/metrics/live-runs.jsonl.d/` row requires `ts` (ISO-8601 date or date-time), `domain`, `source`, `outcome`, `detail` (non-empty strings) and `user_correction` (null or a string). `outcome` is one of `created`, `verified`, `unverifiable`, `dead`, `fallback_used`, `price_mismatch`, `coupon_fake`, `coverage_gap`: the writer refuses any other value, and `verify_matrix` only warns about one in an old row. A `coverage_gap` row requires a `gap_reason` from the [refresh protocol](refresh-protocol.md#feedback-loop). Example: [`live-runs.jsonl.example`](../metrics/live-runs.jsonl.example).

When a field becomes required after rows were written without it, the old rows are reconciled by hand against the private evidence and fixed in place. A row whose value cannot be recovered, because its own record does not state it, moves to `data/metrics/live-runs.legacy.jsonl` instead of being given a guessed value. That file is frozen: no tool reads or writes it, and a row goes back to `live-runs.jsonl` only once it has been reconciled.

A `data/purchases.jsonl.d/` row has a closed set of fields. Required: `ts`, `profile_id`, `retailer`, `order_ref`, `item`, `path` (`one-time`, `subscription`, `multi-pack`), `quantity` (a positive integer), `charged_total` and `status` (`placed`, `cancelled`, `replaced`, `returned`). Optional: `variant_key`, `items_total`, `tax`, `paid_with` (`store-credit`, `card`, `mixed`, `other`), `discounts[]` of `{type, amount, mark}` with `mark` one of `cart_tested`, `unverified`, `expired_failed`, `paid_later`, `subscription`, `replaced_by` and `notes`. Amounts are finite non-negative numbers. A subscription carries `subscription.interval` (`N-days`, `N-weeks` or `N-months`) and, while it is `placed`, `subscription.next_delivery`. Rows are events: a correction appends a `cancelled` row for the original order and a `placed` row for the replacement, and may then append a `replaced` row that links the original to it. Only a `replaced` row names a `replaced_by`, which differs from its own `order_ref`. The row must name the selected companion's profile `profile_id` itself: the writer never fills it in, so one person's order cannot be filed under another person's companion by a forgotten selection. Example: [`purchases.jsonl.example`](../metrics/purchases.jsonl.example).

## Storage and Secrets

A profile says where a person lives and what they pay for, so it belongs in a PRIVATE companion repository. The doctor checks the part a path can show: the companion is a versioned repository of its own, outside this tool repository; one that is not is NOT READY even when every field is right. Nothing at runtime queries remote visibility; the commit-time Guards hooks keep real data out of public remotes. The public tool repository never holds a real companion file: `.dataclass.json` seals the companion names (`config/`, `.skill-config.json`, `profile.json`, `registry.json`, `people/`, `data/`, `reference/`, `secrets/`, `row.json`) at this repository's root and declares a real-file twin next to every example, and fleet-guards `data_boundary.py` blocks them on commit and push. Below the root, `verify_matrix` (CONFIGROOT) refuses any tracked file named `profile.json`, `purchases.jsonl`, `row.json`, `.skill-config.json` or `forwarder-<name>.json`, and anything under a `people/` or `config/forwarders/` directory.

Generated ignore rules exclude `secrets/*` and credential files from accidental staging, and nothing under `data/`, because an ignored path under `data/` would never reach the companion's history; the doctor checks both, probing every path the writers create and every existing file under `data/`. Keep credentials out of version control with a separate backup, or deliberately track selected ones in the PRIVATE companion; an ignore rule does not stop an explicit `git add`. A credential committed there stays in that history, so rotating it means replacing the credential itself. No tool here echoes a secret value.

`secrets/billing-address.json` is the declared secret `billing_address` ([CONFIG.md](../../../CONFIG.md)), tracked deliberately in the PRIVATE companion. It is a JSON object with the closed set of string fields `first`, `last`, `street1`, `street2`, `city`, `state`, `zip`, `country` and `phone`: the address the payment card is registered at, which is not necessarily the ship-to. No script of this skill reads it. Its reader is a separate checkout tool (gpu-stock-monitor `astral5090-autocart.py`), which finds the companion through `SHOPPING_AGGREGATOR_CONFIG` only and stops when the variable or the file is missing. A profile never holds this address.

## Storage Lifecycle

[`storage.contract.json`](../../../storage.contract.json) maps the companion paths to retention decisions and references this document for their schemas. `scripts/verify_config.py` rejects undeclared top-level entries as well as invalid configuration. PRIVATE storage and Git history do not imply indefinite retention.

Each `people/<id>/` companion is a complete companion of its own with its own stamp, following this same contract when it is selected with `--config-dir`.

The data store (`scripts/data_store.py`) refuses any destination outside the selected
companion's `data/`, inside Git metadata or a nested repository, or reached through a
filesystem alias. Atomic writes stage in the declared `data/.write-staging/*.tmp`
namespace (also under each person) and then replace the target.

The online matrix discards cache keys for repositories no longer referenced, malformed or failed observations, future timestamps, and observations older than seven days before writing the refreshed cache. An inactive `data/cache/` can be removed and rebuilt. Offline verification does not touch it.

Retain live observations and purchases. Keep a legacy ledger only while it has unique facts or corrections awaiting schema reconciliation; preserve those facts and a migration receipt before retiring it. Do not relabel unsupported old outcomes as fresh successful observations. Compact lifecycle decisions may be stored in `data/retention/*.json`; they are not a raw-output archive.

The shared storage checker is provided by skill-smith at `skills/skill-smith/scripts/storage_contract.py`; do not copy it into this repository.
