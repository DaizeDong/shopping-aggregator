"""Cross-field config checks and the run-ledger row schemas.

config.schema.json at the repository root defines every config field: type, pattern, default and
requiredness. The loader (scripts/skill_config.py) validates against it and then runs the two
checks declared there, check_profile and check_forwarders, which hold the rules a JSON Schema
cannot state: identity, contact and payment data refused by shape and by key name, the US ZIP and
state rules, preference keys, and forwarder tables that agree with the profile. The ledger rows
are DATA, not config; their validators are here because the writer (scripts/ledger.py), the
doctor (scripts/verify_config.py) and tools/verify_matrix.py share them.

Messages never include the offending value, and a path names a key only when the key itself is
safe to print. Validators never raise on malformed input.
"""
import datetime
import json
import math
import re
import types

MAX_DEPTH = 32
KEBAB = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
COUNTRY = re.compile(r"[A-Z]{2}")
ZONE_ID = re.compile(r"[A-Za-z0-9-]{1,10}")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
TIMESTAMP = re.compile(r"(\d{4}-\d{2}-\d{2})(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2}))?")
INTERVAL = re.compile(r"[1-9]\d{0,2}-(?:day|week|month)s?")

# A profile holds what changes a price or a route, never who the person is. Every object in it has
# a closed set of fields, so the only free keys are preference categories, and ordinary category
# words must stay usable there: rolling-pin, passport-cover, victorias-secret, credit-card,
# no-store-card. A key name is refused only when its words, read together, label a credential or
# an identity number; contact, payment and address DATA is caught by its shape wherever it
# appears, in values and in keys alike.
CREDENTIAL_WORDS = {"password", "passwd", "pwd", "passcode", "cvv", "cvc", "ssn", "iban", "dob",
                    "birthdate", "credential", "credentials"}           # never a shopping category
LABEL_WORDS = {"pin", "secret", "token", "passport", "routing", "auth"}  # a label only when alone
QUALIFIER_WORDS = {"my", "the", "bank", "atm", "debit", "credit", "visa", "amex", "mastercard",
                   "primary", "secondary", "backup", "login", "online", "api", "access", "user",
                   "account", "card", "gift", "social", "security", "date", "of", "id", "driver",
                   "drivers", "tax"}
NUMBER_WORDS = {"number", "num", "no", "code", "key"}
NUMBERED_THINGS = {"card", "account", "security", "id", "api", "access"}
EMAIL_VALUE = re.compile(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}")
NUMBER_RUN = re.compile(r"\d[\d\s().+/-]*\d")
# Unambiguous suffixes match whatever the case; suffixes that are also common words (way, loop,
# square, circle) only after a capitalized street name, so "2 pack any way works" stays a preference.
_STREET_NAME = r"(?:[A-Za-z0-9.'-]+\s+){1,3}"
_CAPITALIZED_NAME = r"(?:[A-Z][A-Za-z0-9.'-]*\s+){1,3}"
_NUMBER = r"\b(?:\d{1,6}[A-Za-z]?,?|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
STREET_VALUE = re.compile(
    _NUMBER + _STREET_NAME + r"(?:st|street|ave|avenue|rd|road|blvd|boulevard|dr|drive|ln|lane|ct|"
    r"court|pl|place|pkwy|parkway|ter|terrace|hwy|highway)\b", re.I)
STREET_CAPITALIZED = re.compile(
    r"(?i:" + _NUMBER + r")" + _CAPITALIZED_NAME + r"(?:Way|Circle|Cir|Plaza|Plz|Square|Sq|Trail|Trl|Loop|"
    r"Path|Pike|Row|Run|Walk|Alley|Crescent|Cres|Point|Ridge|Heights|Hts|Park|Gardens|Grove|Close|Mews|"
    r"Bend|Cove|Crossing|Xing|Route|Rte|Expressway|Turnpike|Tpke)\b")
STREET_NUMBER_AFTER = re.compile(
    r"\b" + _CAPITALIZED_NAME + r"(?:Street|St|Road|Rd|Avenue|Ave|Way|Strasse|Straße|Gasse|Weg)\.?\s+\d{1,5}\b")
PO_BOX = re.compile(r"\bP\.?\s*O\.?\s*Box\s+\d+", re.I)
US_ZIP = re.compile(r"\d{5}(?:-\d{4})?")
SECRET_VALUE = re.compile(r"(?=[A-Za-z0-9_+/=-]*\d)(?=[A-Za-z0-9_+/=-]*[A-Za-z])[A-Za-z0-9_+/=-]{32,}")
DATE_ONLY = re.compile(r"\s*(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})\s*")
SAFE_KEY = re.compile(r"[A-Za-z0-9_-]{1,40}")

ZONE_BY = {"zip-first-digit"}

LIVE_RUN_REQUIRED = {"ts", "domain", "source", "outcome", "detail", "user_correction"}
OUTCOMES = {"created", "verified", "unverifiable", "dead", "fallback_used", "price_mismatch",
            "coupon_fake", "coverage_gap"}
GAP_REASONS = {"session-gated-declined", "session-gated-unattended", "structurally-unreachable",
               "tool-outage", "not-attempted"}

PURCHASE_REQUIRED = {"ts", "profile_id", "retailer", "order_ref", "item", "path", "quantity",
                     "charged_total", "status"}
PURCHASE_FIELDS = PURCHASE_REQUIRED | {"variant_key", "items_total", "tax", "discounts", "paid_with",
                                       "replaced_by", "subscription", "notes"}
PURCHASE_PATHS = {"one-time", "subscription", "multi-pack"}
PURCHASE_STATUS = {"placed", "cancelled", "replaced", "returned"}
PAID_WITH = {"store-credit", "card", "mixed", "other"}
DISCOUNT_MARKS = {"cart_tested", "unverified", "expired_failed", "paid_later"}


class JSONFormatError(ValueError):
    """A JSON format error whose message contains no input values."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise JSONFormatError("duplicate object key")
        result[key] = value
    return result


def _reject_constant(_value):
    raise JSONFormatError("nonstandard JSON numeric constant")


def loads_strict(text):
    """Parse JSON refusing duplicate keys and NaN/Infinity, which the stdlib accepts silently."""
    return json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_constant)


def load_strict_json(path):
    """Load a config file strictly. Raises OSError, ValueError (incl. decode errors) or RecursionError."""
    with open(path, "r", encoding="utf-8-sig") as stream:
        return loads_strict(stream.read())


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _string(value, pattern=None):
    """A non-blank string, fully matching pattern when one is given."""
    if not isinstance(value, str) or not value.strip():
        return False
    return pattern is None or pattern.fullmatch(value) is not None


def _member(value, options):
    return isinstance(value, str) and value in options


def valid_date(value):
    if not _string(value, DATE):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def valid_timestamp(value):
    match = TIMESTAMP.fullmatch(value) if isinstance(value, str) else None
    if not match or not valid_date(match.group(1)):
        return False
    if len(value) == 10:
        return True
    try:
        datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True



def _value_problem(text):
    if EMAIL_VALUE.search(text):
        return "looks like an email address; store a label instead"
    for run in NUMBER_RUN.finditer(text):
        if sum(ch.isdigit() for ch in run.group(0)) >= 9:
            return "looks like a phone, card, account or routing number; never store it here"
    if (STREET_VALUE.search(text) or STREET_CAPITALIZED.search(text) or STREET_NUMBER_AFTER.search(text)
            or PO_BOX.search(text)):
        return "looks like a street address or PO box; keep only ZIP, state and city"
    if SECRET_VALUE.search(text):
        return "looks like a credential, token or cookie; never store it here"
    return None


def _key_problem(key):
    if _value_problem(key):
        return "a field name may not carry personal data"
    if names_a_credential(key):
        return "names a credential or identity number; a profile never holds one"
    return None


def names_a_credential(key):
    """Whether a key's words, read together, label a credential or an identity number."""
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", key).lower()
    tokens = [token for token in re.split(r"[^a-z0-9]+", spaced) if token]
    words = set(tokens)
    rest = words - QUALIFIER_WORDS - NUMBER_WORDS
    if words & CREDENTIAL_WORDS:                                  # wifi-password, cvv, ssn
        return True
    if rest and rest <= LABEL_WORDS:                              # pin, atm-pin, passport-number
        return True
    if rest == {"birth"} and "date" in words:                     # date-of-birth
        return True
    if rest == {"license"} and words & NUMBER_WORDS:              # drivers-license-number
        return True
    return not rest and bool(words & NUMBER_WORDS) and bool(words & NUMBERED_THINGS)  # card-number


def key_label(key):
    """How a key appears in a report: itself when that is safe to print, else a placeholder."""
    if isinstance(key, str) and SAFE_KEY.fullmatch(key) and _value_problem(key) is None:
        return key
    return "<key>"


def _join(path, key):
    label = key_label(key)
    return "%s.%s" % (path, label) if path else label


def _scan_private(node, path, problems, depth=0, skip=lambda path: False):
    """Refuse identity, contact and payment data anywhere in the tree, by key and by value shape.

    skip(path) exempts a value whose own field validates its shape more precisely: a ZIP+4 is nine
    digits, and a table path may be long; neither is a phone number or a token.
    """
    if depth > MAX_DEPTH:
        problems.append((path or "document", "nested too deeply"))
        return
    if isinstance(node, dict):
        for key, value in node.items():
            child = _join(path, key)
            reason = _key_problem(key) if isinstance(key, str) else "field names must be strings"
            if reason:
                problems.append((child, reason))
            _scan_private(value, child, problems, depth + 1, skip)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _scan_private(value, "%s[%d]" % (path, index), problems, depth + 1, skip)
    elif isinstance(node, str) and not skip(path):
        reason = _value_problem(node)
        if reason:
            problems.append((path, "value " + reason))


def _closed(obj, fields, prefix, problems):
    for key in obj:
        if key not in fields:
            problems.append((_join(prefix, key), "unknown field; add it to the schema first"))



def plain(value):
    """A frozen loader view (mapping proxies and tuples) as ordinary dicts and lists."""
    if isinstance(value, (dict, types.MappingProxyType)):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value


PROFILE = "config/profile.json"
TABLES = "config/forwarders/*.json"


def check_profile(view):
    """(view) -> [message]: the profile rules config.schema.json cannot state."""
    profile = plain(view).get("profile") or {}
    problems = []
    _scan_private(profile, "", problems, skip=lambda path: path == "ship_to.zip")
    market, ship = profile.get("market") or {}, profile.get("ship_to") or {}
    if market.get("country") == "US":
        if not _string(ship.get("zip"), US_ZIP):
            problems.append(("ship_to.zip", "in a US market a ZIP is 12345 or 12345-6789"))
        if not _string(ship.get("state"), COUNTRY):
            problems.append(("ship_to.state", "required two-letter state code for a US market"))
    if not valid_date(ship.get("effective_from")):
        problems.append(("ship_to.effective_from", "not a calendar date"))
    for index, item in enumerate(profile.get("memberships") or []):
        if isinstance(item, dict) and not valid_date(item.get("confirmed_on")):
            problems.append(("memberships[%d].confirmed_on" % index, "not a calendar date"))
    for key, value in (profile.get("preferences") or {}).items():
        where = _join("preferences", key)
        if not _string(key, KEBAB) or len(key) > 40:
            problems.append((where, "a category is a kebab-case word of at most 40 characters"))
        if isinstance(value, str) and DATE_ONLY.fullmatch(value):
            problems.append((where, "a preference is words, not a date; personal dates never belong in a profile"))
    return ["%s %s: %s" % (PROFILE, field, message) for field, message in problems]


def check_forwarders(view):
    """(view) -> [message]: every profile forwarder has a table, and each table agrees with itself
    and with the profile's ship-to ZIP. Forwarder names print as `*`."""
    view = plain(view)
    profile, tables = view.get("profile") or {}, view.get("forwarders") or {}
    out = []
    for key, table in tables.items():
        problems = []
        if not _string(key, KEBAB):
            problems.append(("file name", "a forwarder table is named <kebab-case forwarder>.json"))
        _scan_private(table, "", problems)
        zones = table.get("zones") or {}
        if not zones:
            problems.append(("zones", "at least one zone"))
        for zone_id in zones:
            if not _string(zone_id, ZONE_ID):
                problems.append(("zones", "a zone id is 1 to 10 letters, digits or hyphens"))
        classes = table.get("classes") or {}
        if not classes:
            problems.append(("classes", "at least one goods class"))
        for cls, by_zone in classes.items():
            prefix = _join("classes", cls)
            if not _string(cls, KEBAB):
                problems.append((prefix, "a goods class is kebab-case"))
            for zone_id, tiers in (by_zone or {}).items():
                where = _join(prefix, zone_id)
                if zones and zone_id not in zones:
                    problems.append((where, "zone not defined in zones"))
                for index, tier in enumerate(tiers or []):
                    low, high = tier.get("min_kg"), tier.get("max_kg")
                    if _is_number(low) and _is_number(high) and high < low:
                        problems.append(("%s[%d].max_kg" % (where, index), "below min_kg"))
        if not valid_date(table.get("verified_date")):
            problems.append(("verified_date", "not a calendar date"))
        out += ["%s %s: %s" % (TABLES, field, message) for field, message in problems]
    zip_code = (profile.get("ship_to") or {}).get("zip")
    for index, item in enumerate(profile.get("forwarders") or []):
        where = "%s forwarders[%d]" % (PROFILE, index)
        table = tables.get(item.get("name"))
        if table is None:
            out.append("%s.name: no rate table; write config/forwarders/<name>.json" % where)
            continue
        zone, zones = item.get("zone"), table.get("zones") or {}
        if zone is None:
            continue
        if zone not in zones:
            out.append("%s.zone: not defined in its rate table" % where)
        elif table.get("zone_by") == "zip-first-digit" and _string(zip_code) and zip_code[:1] not in zones[zone]:
            out.append("%s.zone: not the zone of the ship-to ZIP" % where)
    return out


def live_run_problems(row):
    """Validate one live-runs.jsonl row. Returns (severity, field, message) triples.

    A missing or empty required field and a missing gap_reason block; an outcome outside the
    declared set only warns here, because old rows may carry one. The writer refuses both.
    """
    if not isinstance(row, dict):
        return [("block", "row", "expected a JSON object")]
    out = []
    missing = LIVE_RUN_REQUIRED - set(row)
    if missing:
        out.append(("block", ",".join(sorted(missing)), "missing keys"))
    for key in ("domain", "source", "outcome", "detail"):
        if key in row and not _string(row[key]):
            out.append(("block", key, "required non-empty string"))
    if "ts" in row and not valid_timestamp(row["ts"]):
        out.append(("block", "ts", "required ISO-8601 date or date-time"))
    if row.get("user_correction") is not None and not isinstance(row.get("user_correction"), str):
        out.append(("block", "user_correction", "expected null or a string"))
    if _string(row.get("outcome")) and not _member(row.get("outcome"), OUTCOMES):
        out.append(("warn", "outcome", "not in the declared set"))
    if row.get("outcome") == "coverage_gap" and not _member(row.get("gap_reason"), GAP_REASONS):
        out.append(("block", "gap_reason", "requires a valid gap_reason for coverage_gap "
                                           "(SKILL.md #9)"))
    return out


def purchase_problems(row):
    """Validate one purchases.jsonl row. Returns (field, message) pairs."""
    if not isinstance(row, dict):
        return [("row", "expected a JSON object")]
    out = []
    for key in sorted(PURCHASE_REQUIRED - set(row)):
        out.append((key, "required"))
    _closed(row, PURCHASE_FIELDS, "", out)
    if "ts" in row and not valid_timestamp(row["ts"]):
        out.append(("ts", "required ISO-8601 date or date-time"))
    if "profile_id" in row and not _string(row["profile_id"], KEBAB):
        out.append(("profile_id", "required kebab-case id"))
    for key in ("retailer", "order_ref", "item"):
        if key in row and not _string(row[key]):
            out.append((key, "required non-empty string"))
    if "variant_key" in row and not _string(row["variant_key"]):
        out.append(("variant_key", "expected non-empty string"))
    if "notes" in row and not isinstance(row["notes"], str):
        out.append(("notes", "expected string"))
    if "path" in row and not _member(row["path"], PURCHASE_PATHS):
        out.append(("path", "expected one-time, subscription or multi-pack"))
    if "status" in row and not _member(row["status"], PURCHASE_STATUS):
        out.append(("status", "expected placed, cancelled, replaced or returned"))
    if "quantity" in row and not (type(row["quantity"]) is int and row["quantity"] >= 1):
        out.append(("quantity", "expected a positive integer"))
    for key in ("items_total", "tax", "charged_total"):
        if key in row and not (_is_number(row[key]) and row[key] >= 0):
            out.append((key, "expected a non-negative number"))
    if "paid_with" in row and not _member(row["paid_with"], PAID_WITH):
        out.append(("paid_with", "expected store-credit, card, mixed or other"))
    discounts = row.get("discounts", [])
    if not isinstance(discounts, list):
        out.append(("discounts", "expected array"))
        discounts = []
    for index, item in enumerate(discounts):
        prefix = "discounts[%d]" % index
        if not isinstance(item, dict):
            out.append((prefix, "expected object"))
            continue
        _closed(item, {"type", "amount", "mark"}, prefix, out)
        if not _string(item.get("type")):
            out.append((prefix + ".type", "required"))
        if not (_is_number(item.get("amount")) and item["amount"] >= 0):
            out.append((prefix + ".amount", "required non-negative number"))
        if not _member(item.get("mark"), DISCOUNT_MARKS):
            out.append((prefix + ".mark", "expected cart_tested, unverified, expired_failed or paid_later"))
    sub = row.get("subscription")
    if row.get("path") == "subscription":
        if not isinstance(sub, dict):
            out.append(("subscription", "required for a subscription purchase"))
        else:
            _closed(sub, {"interval", "next_delivery"}, "subscription", out)
            if not _string(sub.get("interval"), INTERVAL):
                out.append(("subscription.interval", "expected an interval such as 6-weeks or 2-months"))
            if row.get("status") == "placed" or sub.get("next_delivery") is not None:
                if not valid_date(sub.get("next_delivery")):
                    out.append(("subscription.next_delivery", "required date YYYY-MM-DD while it is placed"))
    elif sub is not None:
        out.append(("subscription", "only a subscription purchase carries subscription terms"))
    if row.get("status") == "replaced":
        if not _string(row.get("replaced_by")) or row.get("replaced_by") == row.get("order_ref"):
            out.append(("replaced_by", "required, and different from order_ref, when status is replaced"))
    elif "replaced_by" in row:
        out.append(("replaced_by", "only a replaced order names its replacement"))
    return out
