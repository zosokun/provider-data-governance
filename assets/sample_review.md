# Provider data quality rules: governance maturity review

Reviewed 13 rules as of 2026-11-10.

## Summary

**Overall rating: Level 2 (Managed)**. Mean rule score 88/100.

- Rating note: capped at Level 2: only 32% of expected provider rule areas covered.
- Coverage of expected provider rule areas: 9/28 (32%), with 19 gaps and 1 weakly covered.
- Rules with owner and steward: 10/13 (77%).
- Rules traceable to a policy or regulation: 10/13 (77%).
- Rules with a target threshold: 12/13 (92%).
- Rules with remediation and escalation defined: 10/13 (77%).
- Rules in production monitoring: 11/13 (85%).
- Measured on data: 11 rules executed, 10 below target.

## Dimension coverage

| Dimension | Rules | Mean score |
|---|---:|---:|
| Completeness | 2 | 100 |
| Validity | 4 | 79 |
| Uniqueness | 2 | 100 |
| Consistency | 1 | 100 |
| Accuracy | 2 | 62 |
| Timeliness | 2 | 100 |
| Integrity | 0 | - |
| Reasonability | 0 | - |
| Conformity | 0 | - |

## Coverage against expected provider rule areas

| Area | Dimension | Status | Covered by | Driver |
|---|---|---|---|---|
| COV-02 NPI exists and is active in NPPES | validity | GAP | - | 45 CFR 162.410 (NPPES updates within 30 days) |
| COV-03 NPI type matches entity type | validity | GAP | - | Core identifier integrity |
| COV-05 State license number format and status verified against the licensing board (primary source) | validity | GAP | - | Credentialing primary-source verification |
| COV-07 Practice location address deliverable (USPS/CASS) | validity | GAP | - | Directory accuracy (location is the weakest attribute) |
| COV-09 TIN/EIN format | validity | GAP | - | Contracting and claims |
| COV-11 License and DEA record completeness | completeness | GAP | - | Credentialing |
| COV-13 Probabilistic duplicate provider detection (no NPI or NPI differs) | uniqueness | GAP | - | Master data integrity |
| COV-14 Duplicate practice locations under spelling variants | uniqueness | GAP | - | Directory accuracy |
| COV-15 Master vs NPPES vs CAQH agreement (delta report) | consistency | GAP | - | Directory accuracy; attestation |
| COV-16 Specialty supported by taxonomy or board certification | consistency | GAP | - | CMS MA directory rule (list a specialty only if practiced) |
| COV-17 Directory vs network filing (HSD) vs claims system vs print/API channels | consistency | GAP | - | CMS MA directory rule; cross-channel consistency |
| COV-18 Status logic (terminated providers have no active network rows; accepting-new vs panel closed) | consistency | GAP | - | Directory accuracy |
| COV-19 Outreach / call verification of location, phone, accepting-new-patients | accuracy | GAP | - | NSA 90-day verification; REAL Act accuracy audits |
| COV-20 Claims/encounter activity check for inactive ('ghost') providers | accuracy | GAP | - | OIG recommendation on inactive providers |
| COV-23 Provider-reported changes processed within SLA (2 business days NSA; 30 days MA/Medicaid) | timeliness | GAP | - | NSA; 42 CFR 422.111(m); Medicaid managed care 30-day rule |
| COV-24 CAQH attestation within 120 days | timeliness | GAP | - | CAQH ProView re-attestation cycle |
| COV-27 Referential integrity (participation to provider/location/TIN/contract; termination cascade) | integrity | GAP | - | Master data integrity |
| COV-28 Reasonability (dates, panel size, locations per provider, bulk-change spikes) | reasonability | GAP | - | Early detection of load errors |
| COV-29 Standard formats for names, addresses, phones and code sets | conformity | GAP | - | FHIR R4 / PDex Plan-Net directory output |
| COV-06 DEA number format and checksum | validity | Weak | PRV-008 | Prescriber credentialing |
| COV-01 NPI format and check digit | validity | Covered | PRV-001 | Core identifier integrity |
| COV-04 Taxonomy code valid against current NUCC set | validity | Covered | PRV-003 | NUCC code set (twice-yearly releases) |
| COV-08 Phone number valid | validity | Covered | PRV-009 | Directory accuracy |
| COV-10 Directory-required fields populated (specialty, location phone, accepting new patients, last verified date) | completeness | Covered | PRV-004, PRV-005 | CMS MA directory rule (42 CFR 422.111); REAL Health Providers Act standardized fields |
| COV-12 One NPI maps to one provider golden record | uniqueness | Covered | PRV-002, PRV-011 | Master data integrity |
| COV-21 Exclusion screening (OIG LEIE, SAM.gov, state Medicaid lists) at least monthly, with hits adjudicated | accuracy | Covered | PRV-013 | Federal program integrity; NCQA credentialing (verify cadence against current NCQA standards) |
| COV-22 Provider data verified within 90 days | timeliness | Covered | PRV-006 | No Surprises Act (PHSA 2799A-5); REAL Health Providers Act |
| COV-25 License / DEA / board certification expiry alerts | timeliness | Covered | PRV-007 | Credentialing; NCQA |

## Rule scorecard

Scores rate how well each rule is governed (defined, owned, traceable, thresholded, remediated). They do not rate the data. A rule can be Level 5 and still fail its target; see Measured results.

| Rule | Name | Dimension | Score | Level | Main gaps |
|---|---|---|---:|---|---|
| PRV-012 | Provider data quality | accuracy | 23 | 1 Initial | entity or attribute missing; no traceability to a policy, regulation or business driver; no owner or steward |
| PRV-008 | DEA checksum | validity | 57 | 2 Managed | no traceability to a policy, regulation or business driver; no owner or steward; no remediation or escalation path |
| PRV-009 | Phone number valid | validity | 60 | 3 Defined | no traceability to a policy, regulation or business driver; owner or steward missing; no remediation or escalation path |
| PRV-001 | NPI format and check digit | validity | 100 | 5 Optimized | measured pass rate 95.0% is below target 100.0% |
| PRV-002 | NPI unique per provider | uniqueness | 100 | 5 Optimized | measured pass rate 90.0% is below target 100.0% |
| PRV-003 | Taxonomy code format | validity | 100 | 5 Optimized | measured pass rate 95.0% is below target 99.9% |
| PRV-004 | Location phone populated | completeness | 100 | 5 Optimized | measured pass rate 95.0% is below target 99.0% |
| PRV-005 | Accepting new patients populated | completeness | 100 | 5 Optimized | none |
| PRV-006 | Verified within 90 days | timeliness | 100 | 5 Optimized | measured pass rate 90.0% is below target 100.0% |
| PRV-007 | License not expired | timeliness | 100 | 5 Optimized | measured pass rate 95.0% is below target 100.0% |
| PRV-010 | Network dates in order | consistency | 100 | 5 Optimized | measured pass rate 95.0% is below target 100.0% |
| PRV-011 | Duplicate NPI check | uniqueness | 100 | 5 Optimized | measured pass rate 90.0% is below target 100.0% |
| PRV-013 | Monthly exclusion screening | accuracy | 100 | 5 Optimized | none |

## Measured results

| Rule | Check | Evaluated | Failed | Pass % | Target % | Result |
|---|---|---:|---:|---:|---:|---|
| PRV-001 | npi_luhn | 20 | 1 | 95.0 | 100.0 | Below target |
| PRV-002 | unique | 20 | 2 | 90.0 | 100.0 | Below target |
| PRV-003 | taxonomy_format | 20 | 1 | 95.0 | 99.9 | Below target |
| PRV-004 | not_null | 20 | 1 | 95.0 | 99.0 | Below target |
| PRV-005 | not_null | 20 | 1 | 95.0 | 95.0 | Meets |
| PRV-006 | date_not_older_than_days | 20 | 2 | 90.0 | 100.0 | Below target |
| PRV-007 | date_not_expired | 20 | 1 | 95.0 | 100.0 | Below target |
| PRV-008 | dea_checksum | 20 | 1 | 95.0 | 99.0 | Below target |
| PRV-009 | phone_nanp | 19 | 1 | 94.7 | 98.0 | Below target |
| PRV-010 | date_order | 20 | 1 | 95.0 | 100.0 | Below target |
| PRV-011 | unique | 20 | 2 | 90.0 | 100.0 | Below target |

Not executed (2): PRV-012, PRV-013. These need a `check_type` or live source access (NPPES, LEIE, claims, outreach) to be measured.

## Findings

- Possible overlapping rules (PRV-002, PRV-011): same dimension (uniqueness), attribute (npi) and check (unique). Confirm they differ by population or severity, or consolidate.
- No owner or steward on 2 rules (PRV-008, PRV-012). Unowned rules do not get remediated.
- 3 rules cannot be traced to a policy, regulation or business driver (PRV-008, PRV-009, PRV-012). Tie each to a driver or retire it.
- Accuracy rules without a named source of truth: PRV-012. Accuracy cannot be measured without one.
- Measured below target: PRV-001 (95.0% vs 100.0%), PRV-002 (90.0% vs 100.0%), PRV-003 (95.0% vs 99.9%), PRV-004 (95.0% vs 99.0%), PRV-006 (90.0% vs 100.0%), PRV-007 (95.0% vs 100.0%), PRV-008 (95.0% vs 99.0%), PRV-009 (94.74% vs 98.0%), PRV-010 (95.0% vs 100.0%), PRV-011 (90.0% vs 100.0%).
- Format-only checks are not code-set checks: a taxonomy or DEA rule that checks pattern alone passes retired or unassigned values. Confirm validity rules also test membership in the current reference set.

## Recommended actions

1. **Close regulatory-driver gaps first:** COV-02 NPI exists and is active in NPPES; COV-16 Specialty supported by taxonomy or board certification; COV-17 Directory vs network filing (HSD) vs claims system vs print/API channels; COV-19 Outreach / call verification of location, phone, accepting-new-patients; COV-20 Claims/encounter activity check for inactive ('ghost') providers; COV-23 Provider-reported changes processed within SLA (2 business days NSA; 30 days MA/Medicaid).
2. **Assign an owner and a steward to every rule.** Ownership comes before threshold tuning.
3. **Set a threshold and severity per rule**, separating errors (reject or quarantine) from warnings (steward queue).
4. **Define remediation and escalation paths**, including an SLA for how fast a steward must act on a breach.
5. **Strengthen weakly governed rules:** COV-06 DEA number format and checksum.
6. **Fill the remaining coverage gaps** in the table above, starting with the dimensions that have no rules.
7. **Re-review quarterly** and after each NUCC release, regulatory change or directory audit.

## Method and caveats

- Rule scores use a 100-point rubric: definition clarity 10, dimension 10, entity and attribute 5, policy traceability 15, owner and steward 15, threshold and severity 15, measurement 10, remediation and escalation 10, implementation status 5, review freshness 5.
- Levels: 1 Initial (under 40), 2 Managed (40-59), 3 Defined (60-74), 4 Measured (75-89), 5 Optimized (90+). The program rating is capped when expected-area coverage or ownership is low.
- The rubric is this project's own, informed by themes in David Loshin's data quality work (policy-to-rule traceability, stewardship, SLAs, metrics, maturity). It is not a published Loshin maturity model.
- Coverage matching is keyword-based. Treat GAP and Weak as prompts for review, not final verdicts.
- Regulatory references reflect research as of November 2026 and need confirming against primary sources before they go into policy.
