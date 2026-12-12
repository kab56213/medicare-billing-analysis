"""National check, 2019-2023 billing years: which billing features precede OIG exclusion 1-3 years later.
Full-population AUCs and top-k captures were computed in the browser over ~3.4M provider-years (out/national_by_year.json).
Here: a case-control sample (all later-excluded provider-years + 12,000 random non-excluded per year) for a multivariable model."""
import pandas as pd, numpy as np, json
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
s = pd.read_csv('data/national_case_control_sample.psv', sep='|', dtype={'et': str})
s = s[(s.lab == 1) | (s.ey == 0)]          # cases vs never-excluded controls
F = ['zlv', 'zlp', 'zlm', 'zlc', 'zres']
names = {'zlv': 'services per patient', 'zlp': 'payment per service', 'zlm': 'charge markup', 'zlc': 'distinct codes billed', 'zres': 'unexplained spend per patient'}
ny = json.load(open('results/national_by_year.json'))
res = {'provider_years_scored': sum(v['n'] for v in ny.values()),
       'later_excluded_provider_years': sum(v['pos'] for v in ny.values()),
       'later_excluded_fraud_type': sum(v['posF'] for v in ny.values())}
w = {y: v['pos'] for y, v in ny.items()}
res['auc_weighted_mean'] = {names.get('z'+k, k): round(sum(ny[y]['auc'][k]*w[y] for y in ny)/sum(w.values()), 3) for k in ['lv', 'lp', 'lm', 'lc', 'res', 'comb']}
res['auc_fraud_weighted_mean'] = {names.get('z'+k, k): round(sum(ny[y]['aucF'][k]*ny[y]['posF'] for y in ny)/res['later_excluded_fraud_type'], 3) for k in ['lv', 'lp', 'lm', 'lc', 'res', 'comb']}
for key in ['zres', 'zlv', 'comb']:
    res['top_capture_'+key] = {k: f"{sum(ny[y]['top'][key][k] for y in ny)} of {res['later_excluded_provider_years']}" for k in ['0.01', '0.02', '0.05', '0.1']}
# multivariable logistic (standardized z inputs), year dummies
X = pd.concat([s[F], pd.get_dummies(s.year, prefix='y', drop_first=True).astype(float)], axis=1)
try:
    import statsmodels.api as sm
    m = sm.Logit(s.lab, sm.add_constant(X)).fit(disp=0)
    ci = m.conf_int()
    res['odds_ratio_per_1_robust_sd'] = {names[f]: [round(float(np.exp(m.params[f])), 2), round(float(np.exp(ci.loc[f, 0])), 2), round(float(np.exp(ci.loc[f, 1])), 2)] for f in F}
except ImportError:
    m = LogisticRegression(max_iter=2000).fit(X, s.lab)
    res['odds_ratio_per_1_robust_sd'] = {names[f]: round(float(np.exp(c)), 2) for f, c in zip(F, m.coef_[0][:5])}
# cross-validated AUC of the combined model vs single best feature
from sklearn.model_selection import cross_val_predict, StratifiedKFold
p = cross_val_predict(LogisticRegression(max_iter=2000), s[F], s.lab, cv=StratifiedKFold(5, shuffle=True, random_state=0), method='predict_proba')[:, 1]
res['cv_auc_combined_model'] = round(float(roc_auc_score(s.lab, p)), 3)
res['sample_auc_single'] = {names[f]: round(float(roc_auc_score(s.lab, s[f])), 3) for f in F}
res['sample_auc_low_markup'] = round(float(roc_auc_score(s.lab, -s.zlm)), 3)
# by exclusion type
cases = s[s.lab == 1]
res['case_types'] = cases.et.value_counts().head(8).to_dict()
res['case_median_z'] = {names[f]: round(float(cases[f].median()), 2) for f in F}
res['top_specialties_cases'] = cases.spec.value_counts().head(8).to_dict()
json.dump(res, open('results/national_results.json', 'w'), indent=1)
print(json.dumps(res, indent=1))