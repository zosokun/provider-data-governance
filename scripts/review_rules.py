#!/usr/bin/env python3
"""Review a data quality rule catalog for governance maturity (provider domain).

Standard library only.

Usage:
  python3 review_rules.py --catalog rules.csv [--results results.json] \
      [--coverage ../references/expected_coverage.json] [--as-of 2026-11-10] \
      --out review.md [--json review.json]

Scores every rule on a 100-point rubric (see references/maturity_rubric.md),
checks coverage against the expected provider-rule areas, flags overlaps and
governance gaps, and, when run results are supplied, folds in measured pass rates.
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime

DIMENSIONS = ["completeness", "validity", "uniqueness", "consistency", "accuracy",
              "timeliness", "integrity", "reasonability", "conformity"]
ALIASES = {
    "referential integrity": "integrity", "integrity/referential": "integrity",
    "referential": "integrity", "uniqueness/duplication": "uniqueness",
    "currency": "timeliness", "freshness": "timeliness", "format": "conformity",
    "reasonableness": "reasonability",
}
LEVELS = [(90, 5, "Optimized"), (75, 4, "Measured"), (60, 3, "Defined"), (40, 2, "Managed"), (0, 1, "Initial")]
ACTIVE_STATUS = {"implemented", "active", "automated", "monitored", "production", "live"}
PLANNED_STATUS = {"planned", "draft", "proposed", "in progress", "in development", "manual"}
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d")


def parse_date(v):
    v = (v or "").strip()
    for f in DATE_FORMATS:
        try:
            return datetime.strptime(v, f).date()
        except ValueError:
            continue
    return None


def norm_dim(v):
    v = (v or "").strip().lower()
    return ALIASES.get(v, v)


def level_for(score):
    for floor, lvl, name in LEVELS:
        if score >= floor:
            return lvl, name
    return 1, "Initial"


def load_catalog(path):
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rules = data["rules"] if isinstance(data, dict) else data
        return [{(k or "").lower(): ("" if v is None else str(v)).strip() for k, v in r.items()} for r in rules]
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def score_rule(r, as_of):
    """Return (score, gaps). Weights total 100."""
    s, gaps = 0, []

    name, desc = r.get("rule_name", ""), r.get("description", "")
    if name and len(desc) >= 25:
        s += 10
    elif name or desc:
        s += 5
        gaps.append("description missing or too thin to be testable")
    else:
        gaps.append("no name or description")

    dim = norm_dim(r.get("dimension"))
    if dim in DIMENSIONS:
        s += 10
    else:
        gaps.append("dimension missing or not a recognized dimension")

    ent, attr = r.get("entity", ""), r.get("attribute", "")
    if ent and attr:
        s += 5
    elif ent or attr:
        s += 3
        gaps.append("entity or attribute missing")
    else:
        gaps.append("entity and attribute missing")

    if r.get("policy_reference"):
        s += 15
    else:
        gaps.append("no traceability to a policy, regulation or business driver")

    owner, steward = r.get("owner", ""), r.get("steward", "")
    if owner and steward:
        s += 15
    elif owner or steward:
        s += 8
        gaps.append("owner or steward missing")
    else:
        gaps.append("no owner or steward")

    thr, sev = r.get("threshold_pct", ""), r.get("severity", "")
    if thr and sev:
        s += 15
    elif thr or sev:
        s += 7
        gaps.append("threshold or severity missing")
    else:
        gaps.append("no threshold or severity")

    meas = 0
    if r.get("frequency"):
        meas += 5
    else:
        gaps.append("no measurement frequency")
    if r.get("check_type") or r.get("logic") or r.get("source_of_truth"):
        meas += 5
    else:
        gaps.append("no machine-checkable logic or source of truth")
    s += meas

    rem, esc = r.get("remediation", ""), r.get("escalation", "")
    if rem and esc:
        s += 10
    elif rem or esc:
        s += 5
        gaps.append("remediation or escalation path missing")
    else:
        gaps.append("no remediation or escalation path")

    st = r.get("status", "").lower()
    if st in ACTIVE_STATUS:
        s += 5
    elif st in PLANNED_STATUS:
        s += 2
        gaps.append(f"status is '{st}', not yet in production monitoring")
    else:
        gaps.append("implementation status unknown")

    lr = parse_date(r.get("last_reviewed"))
    if lr and (as_of - lr).days <= 365:
        s += 5
    elif lr:
        s += 2
        gaps.append(f"last reviewed {lr.isoformat()} (over 12 months ago)")
    else:
        gaps.append("no last-reviewed date")

    if dim == "accuracy" and not r.get("source_of_truth"):
        gaps.append("accuracy rule without a named source of truth")

    return s, gaps


def rule_text(r):
    return " ".join(r.get(k, "") for k in ("rule_name", "description", "attribute", "entity", "check_type")).lower()


def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    default_cov = os.path.join(here, "..", "references", "expected_coverage.json")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--results", help="JSON from run_dq_rules.py")
    ap.add_argument("--coverage", default=default_cov)
    ap.add_argument("--as-of", help="YYYY-MM-DD (default: today)")
    ap.add_argument("--out", help="markdown report path (default: stdout)")
    ap.add_argument("--json", help="also write machine-readable review JSON")
    args = ap.parse_args()

    as_of = parse_date(args.as_of) if args.as_of else date.today()
    rules = load_catalog(args.catalog)
    if not rules:
        sys.exit("Catalog is empty.")
    with open(args.coverage, encoding="utf-8") as f:
        areas = json.load(f)["areas"]
    results = {}
    if args.results:
        with open(args.results, encoding="utf-8") as f:
            for r in json.load(f)["results"]:
                results[r["rule_id"]] = r

    # ---- per-rule scoring
    scored = []
    for r in rules:
        sc, gaps = score_rule(r, as_of)
        lvl, lname = level_for(sc)
        res = results.get(r.get("rule_id", ""))
        if res and res.get("status") == "executed" and res.get("meets_threshold") is False:
            gaps.append(f"measured pass rate {res['pass_rate']}% is below target {res['threshold_pct']}%")
        scored.append({"rule": r, "score": sc, "level": lvl, "level_name": lname, "gaps": gaps,
                       "dimension": norm_dim(r.get("dimension")), "result": res})

    n = len(scored)
    mean = sum(x["score"] for x in scored) / n

    # ---- coverage vs expected areas
    cov_rows = []
    for a in areas:
        cands = [x for x in scored if x["dimension"] == a["dimension"]
                 and any(k in rule_text(x["rule"]) for k in a["keywords"])]
        if not cands:
            status, by, best = "GAP", "", 0
        else:
            top = max(cands, key=lambda x: x["score"])
            best = top["score"]
            status = "Covered" if best >= 60 else "Weak"
            by = ", ".join(x["rule"].get("rule_id", "?") for x in cands[:4])
        cov_rows.append({**a, "status": status, "covered_by": by, "best_score": best})
    covered = sum(1 for c in cov_rows if c["status"] != "GAP")
    coverage_pct = 100.0 * covered / len(cov_rows)
    gaps_n = sum(1 for c in cov_rows if c["status"] == "GAP")
    weak_n = sum(1 for c in cov_rows if c["status"] == "Weak")

    # ---- governance indicators
    with_owner = sum(1 for x in scored if x["rule"].get("owner") and x["rule"].get("steward"))
    with_policy = sum(1 for x in scored if x["rule"].get("policy_reference"))
    with_thr = sum(1 for x in scored if x["rule"].get("threshold_pct"))
    with_rem = sum(1 for x in scored if x["rule"].get("remediation") and x["rule"].get("escalation"))
    active = sum(1 for x in scored if x["rule"].get("status", "").lower() in ACTIVE_STATUS)
    pct = lambda k: 100.0 * k / n

    # ---- program level with gates
    lvl, lname = level_for(mean)
    caps = []
    if coverage_pct < 50 and lvl > 2:
        lvl, caps = 2, caps + [f"capped at Level 2: only {coverage_pct:.0f}% of expected provider rule areas covered"]
    elif coverage_pct < 70 and lvl > 3:
        lvl, caps = 3, caps + [f"capped at Level 3: only {coverage_pct:.0f}% of expected provider rule areas covered"]
    if pct(with_owner) < 50 and lvl > 2:
        lvl, caps = 2, caps + [f"capped at Level 2: only {pct(with_owner):.0f}% of rules have both an owner and a steward"]
    lname = {1: "Initial", 2: "Managed", 3: "Defined", 4: "Measured", 5: "Optimized"}[lvl]

    # ---- overlaps
    groups = defaultdict(list)
    for x in scored:
        r = x["rule"]
        key = (x["dimension"], r.get("attribute", "").lower(), (r.get("check_type") or "").lower())
        if r.get("attribute") and r.get("check_type"):
            groups[key].append(r.get("rule_id", "?"))
    overlaps = [(k, v) for k, v in groups.items() if len(v) > 1]

    # ---- dimension table
    dim_stats = {}
    for d in DIMENSIONS:
        xs = [x for x in scored if x["dimension"] == d]
        dim_stats[d] = (len(xs), (sum(x["score"] for x in xs) / len(xs)) if xs else None)
    unknown_dim = [x for x in scored if x["dimension"] not in DIMENSIONS]

    # ---- measured results summary
    executed = [x for x in scored if x["result"] and x["result"].get("status") == "executed"]
    below = [x for x in executed if x["result"].get("meets_threshold") is False]

    # ---- build report
    L = []
    L.append("# Provider data quality rules: governance maturity review\n")
    L.append(f"Reviewed {n} rules as of {as_of.isoformat()}.\n")
    L.append("## Summary\n")
    L.append(f"**Overall rating: Level {lvl} ({lname})**. Mean rule score {mean:.0f}/100.\n")
    for c in caps:
        L.append(f"- Rating note: {c}.")
    L.append(f"- Coverage of expected provider rule areas: {covered}/{len(cov_rows)} ({coverage_pct:.0f}%), with {gaps_n} gaps and {weak_n} weakly covered.")
    L.append(f"- Rules with owner and steward: {with_owner}/{n} ({pct(with_owner):.0f}%).")
    L.append(f"- Rules traceable to a policy or regulation: {with_policy}/{n} ({pct(with_policy):.0f}%).")
    L.append(f"- Rules with a target threshold: {with_thr}/{n} ({pct(with_thr):.0f}%).")
    L.append(f"- Rules with remediation and escalation defined: {with_rem}/{n} ({pct(with_rem):.0f}%).")
    L.append(f"- Rules in production monitoring: {active}/{n} ({pct(active):.0f}%).")
    if executed:
        L.append(f"- Measured on data: {len(executed)} rules executed, {len(below)} below target.")
    L.append("")

    L.append("## Dimension coverage\n")
    L.append("| Dimension | Rules | Mean score |")
    L.append("|---|---:|---:|")
    for d in DIMENSIONS:
        c, m = dim_stats[d]
        L.append(f"| {d.capitalize()} | {c} | {'-' if m is None else f'{m:.0f}'} |")
    if unknown_dim:
        L.append(f"\nRules with a missing or unrecognized dimension: {', '.join(x['rule'].get('rule_id','?') for x in unknown_dim)}.")
    L.append("")

    L.append("## Coverage against expected provider rule areas\n")
    L.append("| Area | Dimension | Status | Covered by | Driver |")
    L.append("|---|---|---|---|---|")
    order = {"GAP": 0, "Weak": 1, "Covered": 2}
    for c in sorted(cov_rows, key=lambda c: (order[c["status"]], c["id"])):
        L.append(f"| {esc(c['id'])} {esc(c['area'])} | {c['dimension']} | {c['status']} | {esc(c['covered_by'] or '-')} | {esc(c['driver'])} |")
    L.append("")

    L.append("## Rule scorecard\n")
    L.append("Scores rate how well each rule is governed (defined, owned, traceable, thresholded, remediated). They do not rate the data. A rule can be Level 5 and still fail its target; see Measured results.\n")
    L.append("| Rule | Name | Dimension | Score | Level | Main gaps |")
    L.append("|---|---|---|---:|---|---|")
    for x in sorted(scored, key=lambda x: x["score"]):
        r = x["rule"]
        top = "; ".join(x["gaps"][:3]) or "none"
        L.append(f"| {esc(r.get('rule_id','?'))} | {esc(r.get('rule_name',''))} | {x['dimension'] or '-'} | {x['score']} | {x['level']} {x['level_name']} | {esc(top)} |")
    L.append("")

    if executed:
        L.append("## Measured results\n")
        L.append("| Rule | Check | Evaluated | Failed | Pass % | Target % | Result |")
        L.append("|---|---|---:|---:|---:|---:|---|")
        for x in executed:
            res = x["result"]
            verdict = {True: "Meets", False: "Below target", None: "No target"}[res["meets_threshold"]]
            pr = "-" if res["pass_rate"] is None else f"{res['pass_rate']:.1f}"
            tg = "-" if res["threshold_pct"] is None else f"{res['threshold_pct']:.1f}"
            L.append(f"| {esc(x['rule'].get('rule_id'))} | {res['check_type']} | {res['evaluated']} | {res['failed']} | {pr} | {tg} | {verdict} |")
        not_run = [x for x in scored if not x["result"] or x["result"].get("status") != "executed"]
        if not_run:
            L.append(f"\nNot executed ({len(not_run)}): {', '.join(x['rule'].get('rule_id','?') for x in not_run)}. These need a `check_type` or live source access (NPPES, LEIE, claims, outreach) to be measured.")
        L.append("")

    L.append("## Findings\n")
    findings = []
    if overlaps:
        for (dim, attr, ct), ids in overlaps:
            findings.append(f"Possible overlapping rules ({', '.join(ids)}): same dimension ({dim}), attribute ({attr}) and check ({ct}). Confirm they differ by population or severity, or consolidate.")
    no_owner = [x["rule"].get("rule_id", "?") for x in scored if not x["rule"].get("owner") and not x["rule"].get("steward")]
    if no_owner:
        findings.append(f"No owner or steward on {len(no_owner)} rules ({', '.join(no_owner[:10])}{'...' if len(no_owner) > 10 else ''}). Unowned rules do not get remediated.")
    no_pol = [x["rule"].get("rule_id", "?") for x in scored if not x["rule"].get("policy_reference")]
    if no_pol:
        findings.append(f"{len(no_pol)} rules cannot be traced to a policy, regulation or business driver ({', '.join(no_pol[:10])}{'...' if len(no_pol) > 10 else ''}). Tie each to a driver or retire it.")
    acc_no_src = [x["rule"].get("rule_id", "?") for x in scored if x["dimension"] == "accuracy" and not x["rule"].get("source_of_truth")]
    if acc_no_src:
        findings.append(f"Accuracy rules without a named source of truth: {', '.join(acc_no_src)}. Accuracy cannot be measured without one.")
    if below:
        findings.append("Measured below target: " + ", ".join(f"{x['rule'].get('rule_id')} ({x['result']['pass_rate']}% vs {x['result']['threshold_pct']}%)" for x in below) + ".")
    findings.append(f"Format-only checks are not code-set checks: a taxonomy or DEA rule that checks pattern alone passes retired or unassigned values. Confirm validity rules also test membership in the current reference set." if any("taxonomy" in rule_text(x["rule"]) for x in scored) else "")
    for f_ in [f for f in findings if f]:
        L.append(f"- {f_}")
    L.append("")

    L.append("## Recommended actions\n")
    acts = []
    gap_list = [c for c in cov_rows if c["status"] == "GAP"]
    reg_gaps = [c for c in gap_list if any(w in c["driver"] for w in ("CMS", "NSA", "No Surprises", "REAL", "NCQA", "CFR", "OIG"))]
    if reg_gaps:
        acts.append("**Close regulatory-driver gaps first:** " + "; ".join(f"{c['id']} {c['area']}" for c in reg_gaps[:6]) + ".")
    if with_owner < n:
        acts.append("**Assign an owner and a steward to every rule.** Ownership comes before threshold tuning.")
    if with_thr < n:
        acts.append("**Set a threshold and severity per rule**, separating errors (reject or quarantine) from warnings (steward queue).")
    if with_rem < n:
        acts.append("**Define remediation and escalation paths**, including an SLA for how fast a steward must act on a breach.")
    weak_list = [c for c in cov_rows if c["status"] == "Weak"]
    if weak_list:
        acts.append("**Strengthen weakly governed rules:** " + "; ".join(f"{c['id']} {c['area']}" for c in weak_list[:6]) + ".")
    if gap_list:
        acts.append("**Fill the remaining coverage gaps** in the table above, starting with the dimensions that have no rules.")
    if not executed:
        acts.append("**Run the executable rules against a data extract** (scripts/run_dq_rules.py) so ratings reflect measured quality, not just documentation.")
    acts.append("**Re-review quarterly** and after each NUCC release, regulatory change or directory audit.")
    for i, a in enumerate(acts, 1):
        L.append(f"{i}. {a}")
    L.append("")

    L.append("## Method and caveats\n")
    L.append("- Rule scores use a 100-point rubric: definition clarity 10, dimension 10, entity and attribute 5, policy traceability 15, owner and steward 15, threshold and severity 15, measurement 10, remediation and escalation 10, implementation status 5, review freshness 5.")
    L.append("- Levels: 1 Initial (under 40), 2 Managed (40-59), 3 Defined (60-74), 4 Measured (75-89), 5 Optimized (90+). The program rating is capped when expected-area coverage or ownership is low.")
    L.append("- The rubric is this project's own, informed by themes in David Loshin's data quality work (policy-to-rule traceability, stewardship, SLAs, metrics, maturity). It is not a published Loshin maturity model.")
    L.append("- Coverage matching is keyword-based. Treat GAP and Weak as prompts for review, not final verdicts.")
    L.append("- Regulatory references reflect research as of November 2026 and need confirming against primary sources before they go into policy.")
    L.append("")
    report = "\n".join(L)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Review written to {args.out}  (Level {lvl} {lname}, mean {mean:.0f}, coverage {coverage_pct:.0f}%)")
    else:
        print(report)

    if args.json:
        payload = {
            "as_of": as_of.isoformat(), "rules": n, "mean_score": round(mean, 1),
            "program_level": lvl, "program_level_name": lname, "caps": caps,
            "coverage_pct": round(coverage_pct, 1), "coverage": cov_rows,
            "rule_scores": [{"rule_id": x["rule"].get("rule_id"), "score": x["score"], "level": x["level"], "gaps": x["gaps"]} for x in scored],
        }
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)


if __name__ == "__main__":
    main()
