# Reproducibility and interpretation notes

These notes accompany the original report and archived outputs; they do not change the original analysis.

- The October 2026 active LEIE snapshot may omit reinstated providers. Exclusion is an imperfect proxy for billing misconduct. Recent billing cohorts may have incomplete three-year follow-up.
- National cross-validation uses stratified random provider-year rows, not grouped provider IDs. Repeat providers across folds could inflate performance. Use grouped and temporal holdouts in a future revision.
- Browser case-control sampling uses Math.random() with replacement, so the exact sample is not reproducible without the original sample. Reported AUCs are from different evaluation populations (annual full-population versus sampled cross-validation).
- The Virginia decomposition uses specialty medians for centering each log variable separately; covariance shares total about 99.6%, not exactly 100%. Interpret 73% and 27% as rounded approximate shares, not a causal decomposition.
- The original report discusses some national supplementary checks (including office-visit coding and participation) for which separate acquisition code or outputs are not included in the archive.
- The original practice-setting result covers 2019 only. A historical group-affiliation archive would be needed for a group-size analysis; current directory membership is affected by exclusion.
- The archived Virginia results contain a single exclusion-linked record without a name or NPI; the public package removes that row-level detail while retaining the aggregate count.
- Syntax checks are not statistical validation. Raw source data are not included, and the analysis has not been independently rerun during repository preparation.
