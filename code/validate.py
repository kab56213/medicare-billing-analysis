"""Do high-billing outliers show up on the OIG exclusion list later? VA, billing years 2019-2024."""
import numpy as np, pandas as pd, json
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from sklearn.metrics import roc_auc_score

R = 'data/'; O = 'results/'
cols = ['Rndrng_NPI','Rndrng_Prvdr_Ent_Cd','Rndrng_Prvdr_Type','Rndrng_Prvdr_RUCA','Med_Tot_Benes','Med_Tot_Srvcs',
        'Med_Sbmtd_Chrg','Med_Mdcr_Alowd_Amt','Tot_HCPCS_Cds','Bene_Avg_Age','Bene_Dual_Cnt','Bene_Ndual_Cnt','Bene_Avg_Risk_Scre']
h = pd.read_csv(R+'va_2019_2023_provider.csv', dtype={'Rndrng_NPI': str})
p24 = pd.read_csv(R+'va_2024_provider.csv', dtype={'Rndrng_NPI': str}, low_memory=False)[cols].assign(year=2024)
d = pd.concat([h, p24], ignore_index=True)
d = d[(d.Rndrng_Prvdr_Ent_Cd == 'I') & (d.Med_Tot_Benes >= 11) & (d.Med_Mdcr_Alowd_Amt > 0)].copy()
d['spend_pb'] = d.Med_Mdcr_Alowd_Amt/d.Med_Tot_Benes
d['srv_pb'] = d.Med_Tot_Srvcs/d.Med_Tot_Benes
d['allowed_ps'] = d.Med_Mdcr_Alowd_Amt/d.Med_Tot_Srvcs
d['markup'] = d.Med_Sbmtd_Chrg/d.Med_Mdcr_Alowd_Amt
d['codes'] = d.Tot_HCPCS_Cds
d['dual'] = d.Bene_Dual_Cnt/(d.Bene_Dual_Cnt+d.Bene_Ndual_Cnt)
d['rural'] = (d.Rndrng_Prvdr_RUCA >= 4).astype(float)
d['grp'] = d.Rndrng_Prvdr_Type + '|' + d.year.astype(str)
n = d.grp.map(d.grp.value_counts()); d = d[n >= 40].copy()
for c in ['spend_pb','srv_pb','allowed_ps','markup','codes','Bene_Avg_Risk_Scre']:
    d['l_'+c] = np.log(d[c].clip(lower=1e-6))
pat = ['l_Bene_Avg_Risk_Scre','Bene_Avg_Age','dual','rural']
d = d.dropna(subset=pat).copy()
W = lambda cs: d[cs] - d.groupby('grp')[cs].transform('mean')
Xp, y = W(pat), W(['l_spend_pb'])['l_spend_pb']
d['resid'] = y - LinearRegression().fit(Xp, y).predict(Xp)
feat = ['l_srv_pb','l_allowed_ps','l_markup','l_codes','resid']
Z = pd.DataFrame(index=d.index)
for c in feat:
    g = d.groupby('grp')[c]; med = g.transform('median')
    Z[c] = ((d[c]-med)/(g.transform(lambda s: (s-s.median()).abs().median()*1.4826)+1e-9)).clip(-10, 10)
d['iso'] = np.nan
for yr, idx in d.groupby('year').groups.items():
    m = IsolationForest(n_estimators=400, contamination='auto', random_state=0).fit(Z.loc[idx])
    d.loc[idx, 'iso'] = -m.score_samples(Z.loc[idx])
for c in feat: d['z_'+c] = Z[c]
d['excess'] = Z.resid                     # high-side only: unexplained spend per patient
d['iso_rank'] = d.groupby('year').iso.rank(pct=True)
d['excess_rank'] = d.groupby('year').excess.rank(pct=True)

leie = pd.read_csv(R+'leie_npi_or_va_2026-10.csv', dtype=str)
leie = leie[leie.NPI.ne('0')].drop_duplicates('NPI')[['NPI','EXCLTYPE','EXCLDATE']]
d = d.merge(leie, left_on='Rndrng_NPI', right_on='NPI', how='left')
ey = pd.to_numeric(d.EXCLDATE.str[:4], errors='coerce')
d['label'] = ((ey > d.year) & (ey <= d.year+3)).astype(int)     # excluded 1-3 years after this billing year
fraud = {'1128a1','1128a3','1128b7','1128a2','1128b1','1128b2'}
d['label_fraud'] = (d.label.eq(1) & d.EXCLTYPE.isin(fraud)).astype(int)
yrs = d[d.year <= 2023]                     # years with at least one full follow-up year
res = {'provider_years': int(len(yrs)), 'providers': int(yrs.Rndrng_NPI.nunique()),
       'positive_provider_years': int(yrs.label.sum()), 'positive_providers': int(yrs[yrs.label==1].Rndrng_NPI.nunique()),
       'positive_providers_fraud_type': int(yrs[yrs.label_fraud==1].Rndrng_NPI.nunique()),
       'excl_types': yrs[yrs.label==1].drop_duplicates('Rndrng_NPI').EXCLTYPE.value_counts().to_dict()}
for s in ['iso','excess']:
    res['auc_'+s] = float(roc_auc_score(yrs.label, yrs[s]))
    if yrs.label_fraud.sum() >= 3: res['auc_fraud_'+s] = float(roc_auc_score(yrs.label_fraud, yrs[s]))
    for k in [.02, .05, .10]:
        top = yrs[s+'_rank'] >= 1-k
        res[f'{s}_top{int(k*100)}pct_rate'] = float(yrs[top].label.mean())
        res[f'{s}_top{int(k*100)}pct_captured'] = int(yrs[top].label.sum())
res['base_rate'] = float(yrs.label.mean())
# bootstrap CI for AUC (excess), resampling providers
rng = np.random.default_rng(0); ids = yrs.Rndrng_NPI.unique(); grp = yrs.groupby('Rndrng_NPI').indices; aucs = []
for _ in range(300):
    pick = rng.choice(ids, len(ids)); ix = np.concatenate([grp[i] for i in pick]); s = yrs.iloc[ix]
    if s.label.sum() > 0: aucs.append(roc_auc_score(s.label, s.excess));
res['auc_excess_95ci'] = [float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))]
aucs = []
for _ in range(300):
    pick = rng.choice(ids, len(ids)); ix = np.concatenate([grp[i] for i in pick]); s = yrs.iloc[ix]
    if s.label.sum() > 0: aucs.append(roc_auc_score(s.label, s.iso))
res['auc_iso_95ci'] = [float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))]
# which features differ for later-excluded providers (median z)
res['median_z_excluded_vs_not'] = {c: [round(float(yrs[yrs.label==1]['z_'+c].median()),3), round(float(yrs[yrs.label==0]['z_'+c].median()),3)] for c in feat}
json.dump(res, open(O+'validation.json','w'), indent=1)
print(json.dumps(res, indent=1))