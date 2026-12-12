"""Does practice setting explain the low-markup signal? Case-control samples: 2019 (with current CMS directory group size) + 2020-2023 (facility share only)."""
import pandas as pd, numpy as np, json, glob, statsmodels.api as sm
from sklearn.metrics import roc_auc_score
fs = sorted(glob.glob('data/national_20*_setting_sample.psv'))
s = pd.concat([pd.read_csv(f, sep='|', dtype={'et': str}) for f in fs], ignore_index=True)
s = s.dropna(subset=['zlv', 'zlm', 'zres', 'fac'])
res = {'years': sorted(s.year.unique().tolist()), 'cases': int(s.lab.sum()), 'controls': int((s.lab == 0).sum())}
s['office'] = 1 - s.fac
res['median_facility_share'] = {'cases': round(float(s[s.lab == 1].fac.median()), 3), 'controls': round(float(s[s.lab == 0].fac.median()), 3)}
res['auc_office_share'] = round(float(roc_auc_score(s.lab, s.office)), 3)
res['corr_markup_facshare_controls'] = round(float(s[s.lab == 0][['zlm', 'fac']].corr().iloc[0, 1]), 3)
s['fac_b'] = pd.cut(s.fac, [-.01, .05, .5, 1.01], labels=['office (<5% facility)', 'mixed', 'facility (>50%)'])
res['low_markup_auc_by_setting'] = {str(k): [round(float(roc_auc_score(g.lab, -g.zlm)), 3), int(g.lab.sum())] for k, g in s.groupby('fac_b', observed=True) if g.lab.sum() >= 10}
res['cases_by_setting'] = s[s.lab == 1].fac_b.value_counts().to_dict()
res['controls_by_setting_share'] = s[s.lab == 0].fac_b.value_counts(normalize=True).round(3).to_dict()
def logit(cols, d):
    X = pd.concat([d[cols], pd.get_dummies(d.year, prefix='y', drop_first=True).astype(float)], axis=1)
    m = sm.Logit(d.lab, sm.add_constant(X)).fit(disp=0); ci = m.conf_int()
    return {c: [round(float(np.exp(m.params[c])), 2), round(float(np.exp(ci.loc[c, 0])), 2), round(float(np.exp(ci.loc[c, 1])), 2)] for c in cols}
s['office10'] = s.office * 10   # per 10 percentage points... keep as share
res['or_without_setting'] = logit(['zlv', 'zlm', 'zres'], s)
res['or_with_office_share'] = logit(['zlv', 'zlm', 'zres', 'office'], s)
# 2019 group size from current directory
d19 = s[s.year == 2019].copy()
d19['in_dir'] = d19.mem.notna()
res['2019_in_directory'] = {'cases': round(float(d19[d19.lab == 1].in_dir.mean()), 3), 'controls': round(float(d19[d19.lab == 0].in_dir.mean()), 3), 'cases_n': int(d19.lab.sum())}
g = d19[d19.in_dir].copy()
g['solo_small'] = (g.mem <= 5).astype(float); g['log_mem'] = np.log1p(g.mem)
res['2019_in_dir_cases'] = int(g.lab.sum())
if g.lab.sum() >= 10:
    res['2019_small_practice_share'] = {'cases': round(float(g[g.lab == 1].solo_small.mean()), 3), 'controls': round(float(g[g.lab == 0].solo_small.mean()), 3)}
    res['2019_corr_markup_logmem_controls'] = round(float(g[g.lab == 0][['zlm', 'log_mem']].corr().iloc[0, 1]), 3)
    X = sm.add_constant(g[['zlv', 'zlm', 'zres', 'log_mem']]); m = sm.Logit(g.lab, X).fit(disp=0); ci = m.conf_int()
    res['2019_or_with_group_size'] = {c: [round(float(np.exp(m.params[c])), 2), round(float(np.exp(ci.loc[c, 0])), 2), round(float(np.exp(ci.loc[c, 1])), 2)] for c in ['zlv', 'zlm', 'zres', 'log_mem']}
json.dump(res, open('results/setting_results.json', 'w'), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))