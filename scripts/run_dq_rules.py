#!/usr/bin/env python3
"""Run data quality rules from a rule catalog against a provider CSV extract.

Standard library only. Rules are executed when the catalog row has a
`check_type`; rows without one are reported as "not executable" (they are still
reviewed by review_rules.py).

Usage:
  python3 run_dq_rules.py --catalog rules.csv --data providers.csv \
      --as-of 2026-11-10 --out results.json [--include-values]

By default failing-row samples contain row numbers only, never field values,
because provider extracts can contain PII.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d")
MAX_SAMPLES = 5


def parse_date(v):
    v = (v or "").strip()
    for f in DATE_FORMATS:
        try:
            return datetime.strptime(v, f).date()
        except ValueError:
            continue
    return None


def is_null(v):
    return v is None or str(v).strip() == ""


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def npi_ok(v):
    """10 digits, first digit 1 or 2, Luhn valid with the 80840 prefix."""
    v = str(v).strip()
    if not re.fullmatch(r"\d{10}", v) or v[0] not in "12":
        return False
    return luhn_ok("80840" + v)


def dea_ok(v):
    """Two letters + 7 digits; (d1+d3+d5) + 2*(d2+d4+d6) ends in d7."""
    v = str(v).strip().upper()
    if not re.fullmatch(r"[A-Z]{2}\d{7}", v):
        return False
    d = [int(c) for c in v[2:]]
    total = (d[0] + d[2] + d[4]) + 2 * (d[1] + d[3] + d[5])
    return total % 10 == d[6]


def taxonomy_format_ok(v):
    """Format only (10 chars, ends in X). Code-set membership needs the NUCC list."""
    return bool(re.fullmatch(r"[0-9]{3}[0-9A-Z]{6}X", str(v).strip().upper()))


def phone_ok(v):
    digits = re.sub(r"\D", "", str(v))
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10 or digits[0] in "01":
        return False
    if digits[3:6] == "555" and digits[6:8] == "01":
        return False
    if len(set(digits)) == 1:
        return False
    return True


def tin_ok(v):
    digits = re.sub(r"\D", "", str(v))
    return len(digits) == 9 and len(set(digits)) > 1 and digits[:2] != "00"


# Each check: (value, params, as_of, row) -> True / False.
# Null handling is done by the caller: null -> not applicable, except for not_null.
def c_not_null(v, p, as_of, row):
    return not is_null(v)


def c_npi(v, p, as_of, row):
    return npi_ok(v)


def c_dea(v, p, as_of, row):
    return dea_ok(v)


def c_taxonomy(v, p, as_of, row):
    return taxonomy_format_ok(v)


def c_phone(v, p, as_of, row):
    return phone_ok(v)


def c_tin(v, p, as_of, row):
    return tin_ok(v)


def c_regex(v, p, as_of, row):
    return re.fullmatch(p["pattern"], str(v).strip()) is not None


def c_allowed(v, p, as_of, row):
    allowed = {str(x).strip().lower() for x in p["values"]}
    return str(v).strip().lower() in allowed


def c_not_older(v, p, as_of, row):
    d = parse_date(v)
    return d is not None and d <= as_of and (as_of - d) <= timedelta(days=int(p["days"]))


def c_not_expired(v, p, as_of, row):
    d = parse_date(v)
    return d is not None and d >= as_of


def c_date_order(v, p, as_of, row):
    start = parse_date(v)
    end_raw = row.get(p["end_column"], "")
    if is_null(end_raw):
        return True  # open-ended is acceptable
    end = parse_date(end_raw)
    return start is not None and end is not None and start <= end


CHECKS = {
    "not_null": c_not_null,
    "npi_luhn": c_npi,
    "dea_checksum": c_dea,
    "taxonomy_format": c_taxonomy,
    "phone_nanp": c_phone,
    "tin_format": c_tin,
    "regex": c_regex,
    "allowed_values": c_allowed,
    "date_not_older_than_days": c_not_older,
    "date_not_expired": c_not_expired,
    "date_order": c_date_order,
}
SPECIAL = {"unique"}


def load_catalog(path):
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data["rules"] if isinstance(data, dict) else data
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in rows]


def load_data(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = [{(k or "").strip(): (v or "") for k, v in r.items()} for r in reader]
        cols = [(c or "").strip() for c in (reader.fieldnames or [])]
    return rows, cols


def to_float(v):
    try:
        return float(str(v).strip().rstrip("%"))
    except (TypeError, ValueError):
        return None


def run_rule(rule, rows, columns, as_of, include_values):
    rid = rule.get("rule_id", "?")
    ct = (rule.get("check_type") or "").strip().lower()
    base = {"rule_id": rid, "check_type": ct or None}
    if not ct:
        return {**base, "status": "not_executable", "reason": "no check_type in catalog"}
    if ct not in CHECKS and ct not in SPECIAL:
        return {**base, "status": "error", "reason": f"unknown check_type '{ct}'"}
    try:
        params = json.loads(rule.get("params") or "{}") if isinstance(rule.get("params"), str) or rule.get("params") is None else dict(rule["params"])
    except json.JSONDecodeError as e:
        return {**base, "status": "error", "reason": f"params is not valid JSON: {e}"}

    attr = (rule.get("attribute") or "").strip()
    needed = [attr] if attr else []
    if ct == "date_order":
        needed.append(params.get("end_column", ""))
    if ct == "unique" and params.get("columns"):
        needed = list(params["columns"])
    missing = [c for c in needed if c not in columns]
    if not needed or missing:
        return {**base, "status": "skipped", "reason": f"column(s) not in data: {missing or ['<none specified>']}"}

    passed = failed = na = 0
    failing_rows = []

    if ct == "unique":
        cols = params.get("columns") or [attr]
        keys = {}
        for i, row in enumerate(rows):
            key = tuple(row.get(c, "").strip().lower() for c in cols)
            keys[i] = None if any(k == "" for k in key) else key
        counts = Counter(k for k in keys.values() if k is not None)
        for i, k in keys.items():
            if k is None:
                na += 1
            elif counts[k] > 1:
                failed += 1
                failing_rows.append(i)
            else:
                passed += 1
    else:
        fn = CHECKS[ct]
        fail_on_null = bool(params.get("fail_on_null"))
        for i, row in enumerate(rows):
            v = row.get(attr, "")
            if is_null(v) and ct != "not_null":
                if fail_on_null:
                    failed += 1
                    failing_rows.append(i)
                else:
                    na += 1
                continue
            try:
                ok = fn(v, params, as_of, row)
            except (KeyError, ValueError, TypeError):
                ok = False
            if ok:
                passed += 1
            else:
                failed += 1
                failing_rows.append(i)

    evaluated = passed + failed
    pass_rate = round(100.0 * passed / evaluated, 2) if evaluated else None
    threshold = to_float(rule.get("threshold_pct"))
    meets = None if (threshold is None or pass_rate is None) else pass_rate >= threshold

    samples = []
    for i in failing_rows[:MAX_SAMPLES]:
        s = {"row": i + 2}  # +2: header is line 1
        if include_values:
            s["value"] = str(rows[i].get(attr, ""))[:40]
        samples.append(s)

    return {
        **base,
        "status": "executed",
        "attribute": attr,
        "evaluated": evaluated,
        "passed": passed,
        "failed": failed,
        "not_applicable": na,
        "pass_rate": pass_rate,
        "threshold_pct": threshold,
        "meets_threshold": meets,
        "severity": rule.get("severity", ""),
        "sample_failures": samples,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalog", required=True, help="rule catalog (.csv or .json)")
    ap.add_argument("--data", required=True, help="provider data extract (.csv)")
    ap.add_argument("--as-of", help="reference date YYYY-MM-DD (default: today)")
    ap.add_argument("--out", help="write JSON results here")
    ap.add_argument("--include-values", action="store_true", help="include failing field values in samples (may expose PII)")
    args = ap.parse_args()

    as_of = parse_date(args.as_of) if args.as_of else date.today()
    if as_of is None:
        sys.exit("--as-of must be YYYY-MM-DD")

    rules = load_catalog(args.catalog)
    rows, columns = load_data(args.data)
    results = [run_rule(r, rows, columns, as_of, args.include_values) for r in rules]

    summary = Counter(r["status"] for r in results)
    ex = [r for r in results if r["status"] == "executed"]
    out = {
        "as_of": as_of.isoformat(),
        "rows_in_data": len(rows),
        "rules_in_catalog": len(rules),
        "status_counts": dict(summary),
        "results": results,
    }
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)

    print(f"As of {as_of}  |  {len(rows)} data rows  |  {len(rules)} rules  |  {dict(summary)}")
    print(f"{'rule_id':<10}{'check':<26}{'eval':>6}{'fail':>6}{'pass %':>8}{'target':>8}  result")
    for r in results:
        if r["status"] != "executed":
            print(f"{r['rule_id']:<10}{(r.get('check_type') or '-'):<26}{'':>6}{'':>6}{'':>8}{'':>8}  {r['status']}: {r.get('reason','')}")
            continue
        verdict = {True: "MEETS", False: "BELOW TARGET", None: "no target"}[r["meets_threshold"]]
        pr = "-" if r["pass_rate"] is None else f"{r['pass_rate']:.1f}"
        tg = "-" if r["threshold_pct"] is None else f"{r['threshold_pct']:.1f}"
        print(f"{r['rule_id']:<10}{r['check_type']:<26}{r['evaluated']:>6}{r['failed']:>6}{pr:>8}{tg:>8}  {verdict}")
    if args.out:
        print(f"\nResults written to {args.out}")


if __name__ == "__main__":
    main()
