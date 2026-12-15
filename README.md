# provider-data-governance

How I check provider data quality, as code you can run.

I've spent 13 years in data governance and data quality at managed care health plans. A lot of that time went into provider data: NPIs, taxonomy codes, licenses, locations, phone numbers, network dates. This repo shows how I write the rules for that data and how I judge whether a rule set is actually governed.

Two scripts do the work:

- `scripts/run_dq_rules.py` runs a rule catalog against a provider extract and reports pass rates.
- `scripts/review_rules.py` scores the catalog itself. Is each rule owned, traceable to a policy, thresholded and monitored? Does the catalog cover what a provider data program needs?

## Why provider data matters

A member opens the plan's directory to find a doctor. The phone number is wrong, or the office moved, or the doctor stopped taking new patients two years ago. That member doesn't get care, or gets a surprise bill. Bad provider data breaks claims, credentialing and network reporting too. The directory is just where members see it first.

It's a known problem. One CMS review of Medicare Advantage directories (2018) found about 49% of provider locations had at least one error. So the rules have teeth now. Federal and state laws require plans to verify directory data on a schedule (every 90 days under the No Surprises Act for group health plans and issuers) and to post changes quickly. `references/regulatory_drivers.md` lists the main ones, with status dates and what still needs confirming.

## How I write a rule

A few habits I keep:

1. **One plain sentence that says what good looks like.** If a business person can't read it and agree, it isn't done.
2. **Checkable on one provider record.** If I can't point at a row and say pass or fail, it's a goal, not a rule.
3. **Dimension is a column, not a folder.** Every rule carries its dimension (completeness, validity, and so on) so I can roll results up any way I need.
4. **Leave lineage to the platform.** Where the data came from and how it moved belongs in the catalog or lineage tool, not crammed into rule text.
5. **Critique first, then recommend.** When I review someone's rule, I say what's wrong with it and write the version I'd use.

Here's what that looks like on three common attributes. All values are made up.

### NPI

- **As written:** "NPI should be valid."
- **Critique:** Valid how? Format, check digit and "active in NPPES" are three different checks with three different sources.
- **Recommended:** Every provider record has a 10-digit NPI that starts with 1 or 2 and passes the check digit (Luhn, with the 80840 prefix).
- **Test it:** `1993999998` passes. `1993999999` fails on the check digit.
- **Note:** A good check digit doesn't mean the NPI is active. That's a separate rule against NPPES, and it can't run on an extract alone.

### Taxonomy

- **As written:** "Taxonomy must be populated and correct."
- **Critique:** Two rules in one sentence. "Correct" has no test.
- **Recommended:** (a) Primary taxonomy is 10 characters ending in X. (b) It exists in the current NUCC code set.
- **Test it:** `207Q00000X` passes (a). `207Q0000X` fails, it's 9 characters. A made-up code like `999900000X` passes (a) and should fail (b).
- **Note:** Format checks only confirm shape. If a catalog stops at (a), the review calls that out.

### License

- **As written:** "Licenses are monitored."
- **Critique:** Monitored by whom, against what date? Nothing to check on a record.
- **Recommended:** An active provider's state license expiry date is on or after the review date.
- **Test it:** License `TEST123456`, expiry `2026-10-31`, reviewed as of `2026-11-10`: fail.
- **Note:** License status at the state board is a separate, outside-source check. Expiry alerts at 90, 60 and 30 days are a process, not a rule.

## Rules by dimension

The full list is in `references/provider_rule_library.md`. One example per dimension:

| Dimension | Example rule | Runs on the extract? |
|---|---|---|
| Completeness | Directory-eligible provider has location phone, specialty, accepting-new-patients and last-verified date | Yes |
| Validity | NPI is 10 digits and passes the check digit | Yes |
| Uniqueness | One NPI maps to one active provider record | Yes |
| Consistency | Network effective date is on or before termination date | Yes |
| Accuracy | Location, phone and accepting-new-patients confirmed by outreach | No, needs outreach |
| Timeliness | Last verified within 90 days | Yes |
| Integrity | Every participation row points to an existing provider, location and contract | Needs related tables |
| Reasonability | A bulk change touching an unusual share of the roster pauses the load | Needs load history |
| Conformity | Phones in one consistent format; standard state and language codes | Yes |

Rules that need NPPES, a state board, exclusion lists, claims or outreach get reported as "not executed", with a note on how to measure them.

## How to run it

Python 3, standard library only. No installs. Tested on Python 3.12.

```
python3 scripts/run_dq_rules.py --catalog assets/sample_rule_catalog.csv --data assets/sample_providers.csv --as-of 2026-11-10 --out results.json
python3 scripts/review_rules.py --catalog assets/sample_rule_catalog.csv --results results.json --as-of 2026-11-10 --out review.md --json review.json
```

The first command prints a pass/fail table and writes `results.json`. The second writes the review. With `--as-of 2026-11-10`, `review.md` matches `assets/sample_review.md` exactly.

By default, failing rows show row numbers only, never field values. Real provider extracts can hold license numbers, DEA numbers and other sensitive fields. `--include-values` exists for safe test data.

To use your own catalog, start from `assets/sample_rule_catalog.csv`. Column names and check types are listed in `references/maturity_rubric.md`. Expected rule areas live in `references/expected_coverage.json`; edit them to fit your organization.

## Sample output

From the run above (excerpt):

```
rule_id   check                       eval  fail  pass %  target  result
PRV-001   npi_luhn                      20     1    95.0   100.0  BELOW TARGET
PRV-003   taxonomy_format               20     1    95.0    99.9  BELOW TARGET
PRV-005   not_null                      20     1    95.0    95.0  MEETS
PRV-007   date_not_expired              20     1    95.0   100.0  BELOW TARGET
PRV-012   -                                                       not_executable: no check_type in catalog
```

And the top of the review:

```
**Overall rating: Level 2 (Managed)**. Mean rule score 88/100.
- Rating note: capped at Level 2: only 32% of expected provider rule areas covered.
- Coverage of expected provider rule areas: 9/28 (32%), with 19 gaps and 1 weakly covered.
- Rules with owner and steward: 10/13 (77%).
- Measured on data: 11 rules executed, 10 below target.
```

That's the point I like to make with it. The rules that exist are mostly well written (mean 88). But the catalog covers less than a third of what a provider program needs, so the program rates Level 2. Good rules, not enough of them.

The review also flags things like this:

- PRV-012 "Provider data quality: Provider data should be good." Scores 23. No attribute, no owner, no source to compare against.
- PRV-002 and PRV-011 both check NPI uniqueness. Consolidate or say how they differ.

## Governance maturity

The review scores governance, not data. A rule can score 100 and still fail its target. Each rule gets up to 100 points:

| Criterion | Points |
|---|---:|
| Definition clarity | 10 |
| Dimension | 10 |
| Entity and attribute | 5 |
| Policy traceability | 15 |
| Owner and steward | 15 |
| Threshold and severity | 15 |
| Measurement (frequency, checkable logic) | 10 |
| Remediation and escalation | 10 |
| Implementation status | 5 |
| Reviewed in the last 12 months | 5 |

Scores map to five levels: 1 Initial (under 40), 2 Managed (40-59), 3 Defined (60-74), 4 Measured (75-89), 5 Optimized (90+).

The program rating starts from the mean score, then gets capped. Under 50% coverage of expected rule areas caps it at Level 2, under 70% at Level 3. Under 50% of rules with both an owner and a steward caps it at Level 2. A tidy catalog that skips half the regulatory rule areas isn't a mature program.

The rubric is my own. It's informed by themes in David Loshin's data quality writing (rules traced to policy, stewardship, SLAs, metrics), but it is not a published Loshin model. Details and attribution notes are in `references/maturity_rubric.md`.

## Caveats

- Coverage matching is keyword-based. Treat a GAP as a prompt to look, not a verdict.
- Regulatory notes reflect research as of November 2026. Confirm against primary sources before putting them in policy. This isn't legal advice.

All data here is made up. NPIs pass the check digit but were checked against the public
NPI registry and match no one. License numbers start with `TEST`, DEA numbers start
with `Z`, tax IDs start with `00` (a prefix the IRS doesn't issue), and phone numbers
are all (555) 555-xxxx, the range set aside for fiction.

Alex
