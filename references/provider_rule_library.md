# Provider-domain data quality rule library

Reference catalog of implementable rules for provider master data (individual providers, organizations, practice locations, network participation). Use it to propose missing rules, to sanity-check a client's catalog, and to write rule logic.

Severity: **E** = error (reject or quarantine), **W** = warning (route to steward queue).
"Ext." marks rules that need an outside source (NPPES, state boards, LEIE, claims, outreach), so they cannot run on the extract alone.

## Core entities and attributes

- **Individual provider (NPI Type 1):** NPI, legal name, taxonomy codes, specialties, state licenses (state, number, status, issue/expiry), DEA, board certification, languages, telehealth, CAQH ID, Medicare/Medicaid IDs, sanction/exclusion status. DOB, gender and SSN are restricted PII.
- **Organization / facility (NPI Type 2):** NPI, legal name and DBA, TIN/EIN, organization taxonomy, facility license, CLIA, CCN, parent/subpart relationships.
- **Practice location:** standardized address, suite, geocode, phone, hours, accessibility, accepting-new-patients, age ranges served, telehealth-only flag, location type.
- **Relationships:** provider to organization, provider to location, provider to TIN, provider to network/product (effective/termination, tier), panel status, PCP assignment.

Location is the weakest attribute in practice: one industry brief attributes roughly 70% of directory inaccuracies to provider location, and claims data tends to carry billing rather than service addresses.

## Rules by dimension

### Completeness
- **C1 (E)** Individual provider requires NPI, legal name, at least one taxonomy, one active practice location, and one license (or a documented exemption for non-licensed types).
- **C2 (E)** Directory-eligible provider requires location phone, specialty, accepting-new-patients (Y/N, not null), network effective date and last-verified date. Termination date required when a termination is known.
- **C3 (E)** Organization requires NPI, legal name, TIN, taxonomy and a service location.
- **C4 (W)** Languages, accessibility and telehealth flags: track fill rate (standardized-directory fields under the REAL Health Providers Act).
- **C5 (E)** License record requires state, number, type, status, expiry. Prescribers need DEA number, schedules, expiry.
- **C6 (W)** Medicaid ID per state for Medicaid-contracted providers.

### Validity
- **V1 (E)** NPI: 10 digits, not all zeros, first digit 1 or 2.
- **V2 (E)** NPI check digit: prepend 80840, run Luhn over the 15-digit string. Worked example: 1993999998 is valid.
- **V3 (E, Ext.)** NPI exists in NPPES and is not deactivated. Warn when the NPPES last-update date exceeds a set age.
- **V4 (E, Ext.)** NPI type matches entity: Type 1 for individuals, Type 2 for organizations (use the NPPES entity type code).
- **V5 (E)** Taxonomy: 10 characters ending in X, present in the current NUCC set (including codes inside the implementation window), no retired codes on new records, exactly one primary per NPI. Reload the set at each NUCC release (July release effective October 1; January release effective April 1). Format-only is not enough.
- **V6 (E)** TIN/EIN: 9 digits, valid IRS prefix, not all identical digits.
- **V7 (E, Ext.)** State license: valid state code, number matches that state's format, status Active, expiry not before the verification date.
- **V8 (E)** DEA: two letters plus 7 digits; (d1+d3+d5) + 2×(d2+d4+d6) ends in d7; second letter matches the prescriber's last-name initial (or 9 for some institutions).
- **V9 (E, Ext.)** Address passes CASS/USPS standardization and is deliverable; ZIP matches city and state; flag P.O. boxes and commercial mail-receiving agencies used as practice locations.
- **V10 (E)** Phone: 10-digit NANP, valid area code, not a 555-01XX test number or placeholder.
- **V11 (E)** Dates: effective before termination; license issue before expiry; no future-dated verification timestamps.
- **V12 (W)** Controlled vocabularies for language (ISO 639), specialty, state.

### Uniqueness
- **U1 (E)** One NPI maps to one active provider golden record.
- **U2 (W)** Probabilistic duplicate detection when NPI is missing or differs: normalized last name, first name (nickname table), DOB, license number. Above the upper threshold auto-merge; the middle band goes to steward review.
- **U3 (E)** One license per (state, type, number); one DEA per provider.
- **U4 (W)** Same location listed twice under spelling variants (standardized address plus suite).
- **U5 (E)** No duplicate participation row for the same (provider, location, TIN, product, effective date).
- **U6 (W)** Same NPI under several TINs is legitimate; flag for confirmation.

### Consistency
- **K1 (E)** Name, taxonomy and primary address agree across master, NPPES and CAQH; produce a delta report; never auto-overwrite attested data with NPPES.
- **K2 (E)** Specialty and taxonomy are a permitted pair; specialty is backed by taxonomy or board certification. Non-physician practitioners must not be labeled PCPs.
- **K3 (E)** License state is consistent with where the provider practices (telehealth and compact licenses are legitimate exceptions).
- **K4 (E)** Accepting-new-patients cannot coexist with a closed panel; a terminated provider cannot have an active network row.
- **K5 (W)** Directory agrees with the network filing (HSD tables).
- **K6 (W)** Web directory, API and print directory agree. Published research on five insurers found address consistency of 17 to 28% and phone consistency of 16 to 27% across channels.
- **K7 (W)** A location phone shared by many unrelated providers beyond a threshold is flagged. For group practices, list individuals only where they routinely see patients.

### Accuracy
- **A1** Compare against sources by attribute: NPPES and state boards for identity and license; outreach or secret-shopper calls for location, phone and accepting-new-patients.
- **A2 (Ext.)** Outreach script check: confirm provider name, location, specialty, accepting status and plan participation; record outcome, date and verifier.
- **A3 (Ext.)** Ghost-provider check using claims or encounters: no activity at a location for N months (6 to 12 suggested; N is a judgment call) is flagged.
- **A4 (Ext.)** Exclusion screening against LEIE, SAM.gov and state Medicaid lists. A name-only match is a possible match; confirm with SSN/EIN before action.
- **A5 (Ext.)** Statistically sampled accuracy audits to estimate the true error rate per attribute.

### Timeliness
- **T1** Last-verified within 90 days for individuals (statute allows 12 months for hospitals or other facilities HHS deems appropriate under the REAL Act).
- **T2** Provider-reported changes processed within 2 business days (No Surprises Act).
- **T3** Directory updates within 30 calendar days of learning of a change (Medicare Advantage, 42 CFR 422.111(m); Medicaid managed care since July 1, 2025).
- **T4** Providers confirmed out of network removed within 5 business days (REAL Act, from contract year 2028).
- **T5** CAQH attestation within 120 days.
- **T6** Exclusion screening monthly, after OIG's mid-month LEIE refresh. Confirm the cadence against current NCQA standards.
- **T7** License, DEA and board-certification expiry alerts at 90, 60, 30 days; escalate or suspend at expiry.
- **T8** NPPES delta pull monthly or weekly; compare changes and deactivations.
- **T9** Reload the NUCC taxonomy set ahead of each effective date.
- **T10** Credentialing primary-source verification age within the current NCQA window (reported as tightened in July 2025; confirm in NCQA's own documents).

### Integrity / referential
- **R1** Every participation row references an existing provider, location, TIN/organization and contract.
- **R2** Every provider-location row references a valid active location; retire orphaned locations.
- **R3** Every affiliation references an existing organization; detect parent/subpart cycles.
- **R4** Taxonomy, specialty, state and language values exist in reference tables.
- **R5** Termination cascades to participation, PCP assignments and panel rows; reconcile with claims-system provider files and the HSD filing.
- **R6** Every directory-listed contracted provider has an approved credentialing decision.

### Reasonability
- **Z1** Provider age roughly 24 to 90; graduation before license issue.
- **Z2** Provider with locations in more than N states or more than N locations goes to review.
- **Z3** Panel size above realistic capacity for the specialty is flagged.
- **Z4** Billed services inconsistent with the listed specialty.
- **Z5** Bulk-change spike above a percent of the roster pauses the load.
- **Z6** Locations too far apart for the same day-of-week schedule.
- **Z7** Contradictions such as an individual provider with an organization taxonomy.

### Conformity
- **F1** Names: standardized casing; no titles in name fields; no trailing credentials in the last-name field.
- **F2** Addresses: USPS Publication 28 abbreviations, consistent casing, ZIP+4 where available.
- **F3** Phones: E.164 or one consistent display format.
- **F4** Codes: NUCC taxonomy, ISO 3166-2 states, ISO 639 languages, consistent Y/N flags.
- **F5** Output formats: FHIR R4 using the PDex Plan-Net implementation guide for the Provider Directory API.

## Typical KPIs and targets

Targets are common practice or recommendations unless marked as regulatory.

| KPI | Suggested target |
|---|---|
| Directory accuracy, record level (sampled, source-validated) | Vendors cite 85% as a floor (not confirmed in a primary source); aim for 95%+ on key fields |
| Verification currency (verified within 90 days) | 100% (regulatory floor) |
| Change latency (2 business days; terminations removed within 5 business days from 2028) | 99%+ and 100% |
| NPI validity (format, check digit, active in NPPES) | 100% for the error rule; 99.5%+ in the source feed |
| Taxonomy validity | 99.9%+ |
| License currency | No expired license in the directory |
| Exclusion screening coverage | 100% monthly; adjudicate hits within 5 business days |
| Duplicate rate | Under 0.5% exact duplicates |
| Address deliverability | 98%+ |
| Required-field completeness | 99%+ |
| Ghost-provider rate | Under 5% (published findings range from 9% to 28%) |
| CAQH attestation currency | 95%+ |

Industry findings useful for context: a CMS review of Medicare Advantage directories found about 49% of provider locations had at least one inaccuracy; an earlier review found more than 45% of locations incorrect; an OIG review of Medicaid managed care maternal-health providers found 9% of listed providers out-of-network and 22 to 41% with inaccurate contact information. Report KPIs by attribute, specialty and network, because errors cluster in location and behavioral health.
