# Why Some Virginia Medicare Providers Bill More

Dec 9, 2026 · @kwame

## Summary

Virginia providers who bill Medicare more than their peers mostly do more per patient, not charge more per service. Analyzing 2024 claims for 25,642 Virginia providers found:

- **Payment for the same service is nearly flat.** 56% of services were paid within 5% of the state average for that code and setting. Providers' own list prices vary far more: the median provider charges 2.8× what Medicare allows.
- **Volume drives the gap.** Within a specialty, spend per patient differs about 3.4× from the 10th to the 90th percentile, and 73% of that spread comes from services per patient.
- **Sicker patients don't explain it.** Patient risk, age, Medicaid dual eligibility and rural location explain 3% of the variation.
- **159 providers stand out on the high side** after adjusting for specialty and patients, mostly on volume or service mix.
- **Volume predicts later exclusion nationally.** Virginia alone has only 11 later-excluded providers, too few to test. Across 3.4 million US provider-years, high services per patient, high unexplained spending, low markup and a narrow code set each precede OIG exclusion. A simple volume score's top 1% holds later-excluded providers at 6.6× the base rate.

## Data

The analysis uses calendar-year 2024 Medicare Part B claims summaries for Virginia, the newest year CMS has released, plus the HHS-OIG exclusion list.

| Dataset | Source | What one row is | Virginia rows |
| --- | --- | --- | --- |
| [Physician & Other Practitioners, by Provider and Service](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider-and-service) | CMS | One provider × billing code × setting (office or facility): services, patients, average charge, allowed amount, payment | 278,254 |
| [Physician & Other Practitioners, by Provider](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider) | CMS | One provider: totals plus patient profile (average risk score, age, dual Medicaid eligibility, chronic conditions) | 32,889 |
| [List of Excluded Individuals/Entities (LEIE)](https://oig.hhs.gov/exclusions/exclusions_list.asp) | HHS-OIG | One active exclusion: NPI, type, date | 10,498 kept (those with an NPI or a Virginia address), October 2026 file |

CMS suppresses any provider-code row with fewer than 11 patients, so the code-level file covers most but not all of a provider's billing. The analysis keeps individual providers (not organizations) and medical services (not drugs).

For the exclusion check, the by-provider file was also pulled for 2019–2023 (28,379 to 31,662 Virginia providers a year), so billing could be compared with exclusions dated one to three years later.

## Method

1. **Same code, same setting.** For each billing code and setting, compute the statewide average allowed amount per service. Each provider's *price index* is what Medicare allowed them divided by what the same services would cost at state-average rates.
2. **Spend per patient, split in two.** Within each specialty, a provider's allowed amount per patient = services per patient × allowed amount per service. Taking logs makes this exact and additive, so the spread in spending splits into a volume share and a price-and-mix share.
3. **Patient adjustment.** Within each specialty, regress log spend per patient on the patients' average CMS risk score, average age, share dually eligible for Medicaid, and a rural flag (RUCA code 4 or higher). The residual is spending the patient profile does not explain.
4. **Outliers.** An Isolation Forest (500 trees, top 2% flagged) runs on robust within-specialty z-scores of five features: services per patient, service mix, price index, charge markup and the residual. Each flagged provider's main driver is the feature with the largest |z|.
5. **Check.** Match flagged providers by NPI to the exclusion list, counting only exclusions dated after the billing year.

## Findings

### Medicare pays nearly the same for the same service; providers' charges do not

56% of all services were paid within 5% of the state average for the same code and setting. For a mid-level office visit (code 99214, 12,269 providers), the allowed amount ran $94.90 to $138.66 from the 10th to the 90th percentile, while providers' own submitted charges ran $161 to $335. The median provider charges 2.8× what Medicare allows; the 90th percentile charges 6.8×. A high bill mostly reflects the provider's list price, which Medicare does not pay.

### Where the price for a code does differ, payment rules explain it

Nurse practitioners and physician assistants are paid a median 89% of the state rate for the same code, in line with Medicare's 85% rate for these providers. Several PAs show a price index near 0.14, which matches the assistant-at-surgery rate (16% × 85% = 13.6%). Code modifiers like this are not in the public file, so part of the price variation is unobservable here.

### The real spread is how much each provider does per patient

Within a specialty, the 90th-percentile provider spends a median 3.4× as much per patient as the 10th-percentile provider.

| Source of the spread in spend per patient | Share |
| --- | --- |
| Services per patient (volume) | 73% |
| Allowed amount per service (price and mix) | 27% |

### Patient profile explains almost none of it

Risk score, age, dual eligibility and rural location together explain 3.4% of within-specialty variation. Of the remaining unexplained spending, services per patient alone accounts for 56%, a costlier service mix 10%, and price per code 3%. Among 7,406 providers with 50+ established office visits, the median bills 69% of them at the two highest levels (99214 or 99215). That share barely tracks patient risk (correlation 0.18).

### Outliers

The Isolation Forest flagged 326 of 16,270 scored providers. 159 of them sit on the high-spending side. Their main drivers: volume (56), service mix (41), price per code (38), unexplained spend (19), charge markup (5). The specialties with the most high-side flags are anesthesiology (21), PAs (18), chiropractic (13) and pathology (11). Some of these reflect how a specialty counts units (anesthesia time units, pathology components) rather than unusual behavior. A flag is a reason to look closer, not evidence of wrongdoing. Full scores are in `provider_scores.csv`.

## Validation against the exclusion list

Unexplained spend per patient points in the right direction, but Virginia has too few later-excluded providers to prove it. Billing years 2019–2023 give 84,109 provider-years (28,793 providers). Only 11 providers were excluded within 1–3 years after a year they billed: 5 for program-related crimes (1128a1), 4 for license revocation (1128b4), 1 for patient abuse (1128a2), 1 for a controlled-substance conviction (1128a4).

| Score | AUC (all later exclusions) | 95% CI | AUC (fraud and abuse types, 6 providers) | Later-excluded caught in top 5% |
| --- | --- | --- | --- | --- |
| Unexplained spend per patient (residual) | 0.65 | 0.47–0.83 | 0.77 | 3 of 16 provider-years |
| Isolation Forest | 0.62 | 0.44–0.75 | 0.55 | 1 of 16 |

An AUC of 0.5 is a coin flip. Both confidence intervals include 0.5, so neither score is reliably better than chance here. Even so, the top 5% by unexplained spend holds later-excluded providers at 3.7× the base rate. Later-excluded providers had a median z-score of +0.75 on services per patient and +0.83 on unexplained spend, against 0 for everyone else. Their price per service and markup were slightly below average. That fits the main finding: problem billing shows up as volume, not price.

The Isolation Forest does worse than the simple residual because it also flags providers who bill unusually *little*, and those are rarely excluded.

## National check: which billing features come before exclusion

Across the whole country, high volume per patient and unexplained spending clearly come before OIG exclusion. The same scores were computed for every US individual provider, comparing each with peers of the same specialty in the same state, for billing years 2019–2023. That is 3,438,674 provider-years, of which 758 belong to providers excluded 1–3 years later (387 of them for fraud, kickbacks or patient abuse).

| Billing feature (within specialty and state) | AUC, all later exclusions | AUC, fraud and abuse types | Odds ratio per 1 robust SD (95% CI) |
| --- | --- | --- | --- |
| Services per patient | 0.62 | 0.64 | 1.16 (1.10–1.23) |
| Unexplained spend per patient | 0.61 | 0.63 | 1.15 (1.08–1.23) |
| Charge markup (higher) | 0.38 | 0.38 | 0.83 (0.79–0.88) |
| Distinct codes billed | 0.46 | 0.47 | 0.88 (0.84–0.91) |
| Payment per service | 0.47 | 0.46 | 0.93 (0.87–0.98) |

AUCs are weighted means over the five years. Odds ratios come from one logistic model with all five features plus year, fit on every later-excluded provider-year and 60,000 random never-excluded ones.

Three features carry the signal:

- **More services per patient** and **more spending than the patient profile predicts** both raise the odds.
- **A low markup** is also a warning sign: later-excluded providers list prices closer to what Medicare pays (median z −0.49). Ranked by low markup alone, the AUC is 0.62.
- **A narrower set of billing codes** points the same way.

Price per service barely matters. All five together reach a cross-validated AUC of 0.66.

Ranking providers by the average of the volume and unexplained-spend z-scores, the top 1% holds 50 of the 758 later-excluded provider-years (6.6× the base rate). The top 5% holds 128 (3.4×) and the top 10% holds 198 (2.6×). Most cases are family practice (149), internal medicine (122) and nurse practitioners (64).

### Upcoding office visits does not come before exclusion

Billing a high share of top-level office visits does not predict later exclusion. For each provider with 50 or more established office visits (codes 99212–99215), the share billed at level 4 or 5 was compared with peers of the same specialty and state, 2019–2023. Across 454 later-excluded provider-years with enough visits, the AUC was 0.46, between 0.45 and 0.49 in every year. If anything, later-excluded providers bill slightly *fewer* top-level visits than their peers. The exclusion list mostly catches billing for services that are extra or never happened, not visits coded one level too high.

### Low markup is not about provider type or participation

The low-markup signal holds within every group tested.

| Group | Later-excluded provider-years | AUC of low markup |
| --- | --- | --- |
| All providers | 758 | 0.62 |
| Physicians and other non-NPP types | 657 | 0.63 |
| Nurse practitioners, PAs, CRNAs, nurse specialists and midwives | 101 | 0.60 |

Medicare participation does not explain it either: 99.9% of scored providers participate, and no later-excluded provider was non-participating. The likeliest remaining explanation is practice setting. Hospital systems set high list prices, while independent offices often bill close to Medicare's rates; if exclusions fall more on independent practices, low markup would track that. The public data has no field for practice setting, so this stays a hypothesis.

### Practice setting: office-based providers, and low markup on top of that

Providers later excluded work almost entirely in their own offices. This test uses billing year 2019 only (148 later-excluded providers against 14,729 random peers). For each provider, the share of services billed in a facility setting (hospital, nursing home) instead of an office was measured from the by-provider-and-service file. CMS's servers began refusing requests partway through 2020, so later years are not included.

| Setting (share of services in a facility) | Share of later-excluded providers | Share of all other providers |
| --- | --- | --- |
| Office only (under 5%) | 62% | 39% |
| Mixed (5–50%) | 13% | 13% |
| Mainly facility (over 50%) | 25% | 48% |

The median facility share was 0% for later-excluded providers and 42% for everyone else. In a model with volume, markup and unexplained spend, a provider working only in an office instead of only in facilities has 2.7× the odds of later exclusion (95% CI 1.8–4.0).

Practice setting does not explain the low-markup signal. Markup rises only slightly with facility share (correlation 0.17). Its odds ratio barely moves when setting is added: 0.82 to 0.84 per robust SD (CI 0.74–0.96). Among office-only providers, low markup still separates later-excluded providers with an AUC of 0.64. Low markup is a warning sign of its own.

Group size could not be tested. None of the 148 later-excluded providers appear in CMS's current Doctors and Clinicians directory, which drops providers once they are excluded. A test would need an archived copy of the directory from before the exclusions.

## Limitations and next steps

- **Modest separation.** Even nationally, the best single score reaches an AUC of about 0.62, and 0.66 for all five features together. These scores can rank where to look first; they cannot single out who is billing improperly.
- **Exclusions are not all fraud.** License revocations and patient-abuse convictions sit on the same list. The LEIE also drops reinstated providers, so older cases are undercounted.
- **Hidden billing detail.** The public file has no modifiers, so assistant-at-surgery, professional-component and multiple-procedure payment cuts look like low prices. Anesthesia time units inflate 'services per patient' for anesthesiologists and CRNAs.
- **Suppressed rows.** CMS hides provider-code rows with fewer than 11 patients, so low-volume codes are missing from the price and mix measures.
- **Patient risk is coarse.** One average risk score per provider cannot capture case mix within a specialty, such as a cardiologist who does procedures against one who sees patients in clinic.
- **Outliers are leads, not findings.** A high score means a provider's billing pattern differs from peers. It does not show wrongdoing.

Next: (1) split broad specialties into sub-groups by their top codes, (2) link providers to practice settings (for example through CMS's provider enrollment and group affiliation files) to test the low-markup hypothesis, (3) add features for services that are easy to bill without a visit, such as add-on codes and supplies.