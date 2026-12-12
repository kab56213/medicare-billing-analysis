# Medicare Billing Anomaly Analysis

**Applied research at Beakr · Kwame Amponsem Bremang · December 2026**

Exploratory healthcare analytics investigating differences in Medicare billing among comparable providers and associations between billing patterns and subsequent HHS-OIG exclusions.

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
