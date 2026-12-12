# Medicare Billing Anomaly Analysis

**Applied research at Beakr · Kwame Amponsem Bremang · December 2026**

Exploratory healthcare analytics investigating differences in Medicare billing among comparable providers and associations between billing patterns and subsequent HHS-OIG exclusions.

[![Source checks](https://github.com/kab56213/medicare-billing-analysis/actions/workflows/checks.yml/badge.svg)](https://github.com/kab56213/medicare-billing-analysis/actions/workflows/checks.yml)

[Read full report](report/REPORT.md) · [Explore aggregate results](results/README.md) · [Reproduction notes](report/METHODOLOGY_NOTES.md)

## Research highlights

| Metric | Reported result |
|---|---:|
| National provider-years, 2019–2023 | 3,438,674 |
| Later-excluded provider-years | 758 |
| Within-specialty spending variance associated with service volume (Virginia, 2024) | 73% |
| Within-specialty variation explained by measured patient factors | 3.4% |
| Combined model cross-validated ROC-AUC | ~0.66 |
| Top 1% enrichment for combined volume/residual score | 6.6× |

These are reported study results, not independently reproduced here. Volume and patient-adjustment findings are from the Virginia analysis, not the national cohort.

![Selected archived research findings](report/findings.svg)

## Methods

- Service-code and setting-adjusted price comparisons.
- Log-scale spending decomposition and within-specialty regression.
- Median/MAD robust standardization and Isolation Forest anomaly detection.
- Retrospective NPI linkage to subsequent OIG exclusions.
- National case-control logistic regression, ROC-AUC and top-percentile capture analysis.
- Provider-level bootstrap confidence intervals for the Virginia validation.

## Data sources

- [CMS Medicare Physician & Other Practitioners](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners)
- [HHS-OIG List of Excluded Individuals/Entities](https://oig.hhs.gov/exclusions/exclusions_list.asp)

## Interpretation and limitations

The analysis identifies modest associations, not individual fraud determinations or causal effects. Exclusions include reasons other than fraud; the active exclusion snapshot omits reinstated providers. Claims summaries omit modifiers and suppress small cells. Patient case mix is only coarsely measured. Row-level cross-validation may allow repeated providers across folds; future work should use provider-grouped and temporal validation. No named provider rankings or linked provider-level outputs are published here.

## Tools

Python, pandas, NumPy, scikit-learn, statsmodels, JavaScript.

## Author

Kwame Amponsem Bremang — Applied Researcher, Beakr.

[GitHub portfolio](https://github.com/kab56213)

## Analytical workflow

```mermaid
flowchart TD
 A[CMS provider and service summaries] --> B[Filter and construct billing features]
 B --> C[Specialty and geographic peer groups]
 C --> D[Patient-profile regression and robust scores]
 D --> E[Isolation Forest and spending residuals]
 F[HHS-OIG exclusion snapshot] --> G[Later-exclusion labels]
 E --> H[ROC-AUC and top-k evaluation]
 G --> H
 H --> I[Aggregate research results]
```

## Repository guide

- [Full research report](report/REPORT.md)
- [Virginia billing analysis](code/analyze.py)
- [Longitudinal validation](code/validate.py)
- [National statistical analysis](code/national.py)
- [Practice-setting analysis](code/setting.py)
- [National data acquisition and scoring](code/national_browser_job.js)
- [Data availability](data/README.md)
- [All six archived numerical result files](results/README.md)
- [Methodology and limitations](report/METHODOLOGY_NOTES.md)
- [Findings visualization](report/findings.svg)
- [Source checks](.github/workflows/checks.yml)

## Running the analysis

Install Python 3.10+ and run `python -m pip install -r requirements.txt`. Obtain the prepared input datasets described in the data documentation. From the repository root, run `python code/analyze.py`, `python code/validate.py`, `python code/national.py`, and `python code/setting.py` as the relevant inputs become available. The national browser script describes its own acquisition workflow. Full reproduction requires the original historical snapshots and intermediate files; it has not been independently verified.

## Verification status

All supplied aggregate result files are included, with one exclusion-linked detail row removed from the Virginia results. The source-check workflow validates Python and JavaScript syntax and parses archived JSON; it does not rerun the statistical models. Missing historical datasets and preparation scripts are documented rather than reconstructed from guesses. The original software license is retained.
