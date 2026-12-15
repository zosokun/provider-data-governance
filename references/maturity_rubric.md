# Rule maturity rubric and Loshin-informed concepts

## What the score measures

`scripts/review_rules.py` scores how well each rule is governed. It does not measure data quality; `run_dq_rules.py` does that. A rule can be fully governed and still fail its target.

### Per-rule score (100 points)

| Criterion | Points | Full credit when |
|---|---:|---|
| Definition clarity | 10 | Name present and description at least 25 characters |
| Dimension | 10 | One of the nine recognized dimensions |
| Entity and attribute | 5 | Both named |
| Policy traceability | 15 | `policy_reference` names a policy, regulation or business driver |
| Owner and steward | 15 | Both named (half credit for one) |
| Threshold and severity | 15 | Both set (about half for one) |
| Measurement | 10 | Frequency (5) and machine-checkable logic, `check_type` or source of truth (5) |
| Remediation and escalation | 10 | Both defined (half for one) |
| Implementation status | 5 | Implemented, active, automated or monitored (2 for planned or draft) |
| Review freshness | 5 | `last_reviewed` within 12 months (2 if older) |

Extra gap flag: accuracy rules with no `source_of_truth`, because accuracy cannot be measured without a reference to compare against.

### Levels

| Score | Level | Name | Typical state |
|---|---|---|---|
| 90 to 100 | 5 | Optimized | Fully specified, owned, measured, reviewed on schedule |
| 75 to 89 | 4 | Measured | Thresholds, owners and monitoring in place; minor gaps |
| 60 to 74 | 3 | Defined | Documented and mostly traceable; ownership or remediation incomplete |
| 40 to 59 | 2 | Managed | Technically implemented; weak governance around it |
| under 40 | 1 | Initial | Ad hoc, vague or unowned |

### Program rating gates

The program rating starts from the mean rule score, then is capped:

- Capped at Level 2 when fewer than 50% of expected provider rule areas are covered.
- Capped at Level 3 when fewer than 70% are covered.
- Capped at Level 2 when fewer than 50% of rules have both an owner and a steward.

The reasoning: a tidy catalog that omits half the regulatory-driven rule areas is not a mature program, however well each rule is written.

## Where this comes from

The rubric is this project's own. It is informed by themes in David Loshin's data quality and governance writing. It is **not** a published Loshin maturity model, and the dimension list is the commonly used set, not his taxonomy.

Themes and where they appear in the rubric:

| Loshin theme | Source (verified in research) | Rubric element |
|---|---|---|
| Derive data rules from business and regulatory policy | TDWI interview, 2011 | Policy traceability |
| Governance operating model: executive, tactical and operational tiers, designed before staffing or tools | Data Roundtable post, 2015 | Owner and steward; escalation |
| Stewards investigate root causes and change processes | TDWI interview, 2011 | Remediation and escalation |
| Data requirements analysis and data quality SLAs | The Practitioner's Guide to Data Quality Improvement (2010), chapter list | SLA and threshold columns |
| Metrics, monitoring and scorecards | Same book, chapter list | Threshold, frequency, measured results |
| Assess maturity, compare with business needs, close the gaps | TDWI interview, 2011; "Data Quality Maturity" chapter | Program level and recommended actions |
| Cost of poor data quality ties flaws to business impact | "ROI for Data Quality", TDAN 2003 | Severity and driver columns |
| Master data succeeds through stakeholder ownership more than technology | Master Data Management (2008) | Ownership gate |

Attribution cautions found in the research:

- Do not cite "Data Governance for the Executive" as Loshin's; it is by Jim Orr.
- No Loshin book on data monetization was found.
- His exact list of data quality dimensions could not be confirmed from a primary source. Check the Practitioner's Guide dimensions chapter before labeling any taxonomy as his.
- Primary Loshin sources reviewed run from 2001 to 2018; nothing on AI-era governance was found.

## Dimensions used

Completeness, validity, uniqueness, consistency, accuracy, timeliness, integrity (referential), reasonability, conformity. Aliases accepted: referential integrity, currency, freshness, format, reasonableness.

## Catalog columns

Required for a useful review: `rule_id`, `rule_name`, `description`, `dimension`, `entity`, `attribute`.
Governance columns: `severity`, `threshold_pct`, `owner`, `steward`, `policy_reference`, `source_of_truth`, `frequency`, `remediation`, `escalation`, `sla_days`, `status`, `last_reviewed`.
Execution columns: `check_type`, `params` (JSON).

### Executable check types

`not_null`, `npi_luhn`, `dea_checksum`, `taxonomy_format`, `phone_nanp`, `tin_format`, `regex` (`{"pattern": "..."}`), `allowed_values` (`{"values": [...]}`), `date_not_older_than_days` (`{"days": 90}`), `date_not_expired`, `date_order` (`{"end_column": "..."}`), `unique` (optional `{"columns": [...]}` for composite keys). Add `"fail_on_null": true` to treat blanks as failures for checks other than `not_null`.
