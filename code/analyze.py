"""Why do some Virginia Medicare providers bill more for the same services? (CY2024 data)
Inputs: CMS Physician & Other Practitioners by Provider and Service / by Provider (VA, 2024),
HHS-OIG LEIE (Oct 2026 file, rows with NPI or VA address).
"""
import numpy as np, pandas as pd, json
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

R = 'data/'
O = 'results/'
import os; os.makedirs(O, exist_ok=True)
res = {}

ps = pd.read_csv(R+'va_2024_provider_service.csv', dtype={'Rndrng_NPI': str, 'HCPCS_Cd': str})
pv = pd.read_csv(R+'va_2024_provider.csv', dtype={'Rndrng_NPI': str}, low_memory=False)
desc = pd.read_csv(R+'hcpcs_desc.csv', dtype=str).set_index('HCPCS_Cd')['HCPCS_Desc']
leie = pd.read_csv(R+'leie_npi_or_va_2026-10.csv', dtype=str)

pv = pv[pv.Rndrng_Prvdr_Ent_Cd == 'I'].copy()          # individuals only
ps = ps[ps.Rndrng_NPI.isin(pv.Rndrng_NPI) & (ps.HCPCS_Drug_Ind == 'N')].copy()
ps = ps.merge(pv[['Rndrng_NPI', 'Rndrng_Prvdr_Type']], on='Rndrng_NPI')
NPP = {'Nurse Practitioner', 'Physician Assistant', 'Clinical Nurse Specialist', 'Certified Nurse Midwife'}

# ---------- Part 1: same code, same setting, different payment ----------
ps['allowed_tot'] = ps.Tot_Srvcs * ps.Avg_Mdcr_Alowd_Amt
ps['charge_tot'] = ps.Tot_Srvcs * ps.Avg_Sbmtd_Chrg
g = ps.groupby(['HCPCS_Cd', 'Place_Of_Srvc'])
ref = (g.allowed_tot.sum() / g.Tot_Srvcs.sum()).rename('p_ref')
ps = ps.join(ref, on=['HCPCS_Cd', 'Place_Of_Srvc'])
ps['price_ratio'] = ps.Avg_Mdcr_Alowd_Amt / ps.p_ref
ps['markup'] = ps.Avg_Sbmtd_Chrg / ps.Avg_Mdcr_Alowd_Amt
ps['npp'] = ps.Rndrng_Prvdr_Type.isin(NPP)
w = ps.Tot_Srvcs
within5 = ((ps.price_ratio - 1).abs() <= .05)
res['part1'] = {
  'rows': int(len(ps)),
  'share_services_paid_within_5pct_of_state_avg': float((w*within5).sum()/w.sum()),
  'npp_median_price_ratio': float(ps.loc[ps.npp, 'price_ratio'].median()),
  'physician_median_price_ratio': float(ps.loc[~ps.npp, 'price_ratio'].median()),
  'markup_p10_p50_p90': [float(x) for x in ps.markup.quantile([.1, .5, .9])],
}
# variation in payment vs in charges for the most common office visit
e = ps[(ps.HCPCS_Cd == '99214') & (ps.Place_Of_Srvc == 'O')]
res['part1']['99214_office'] = {
  'providers': int(len(e)),
  'allowed_p10_p50_p90': [round(float(x), 2) for x in e.Avg_Mdcr_Alowd_Amt.quantile([.1, .5, .9])],
  'charge_p10_p50_p90': [round(float(x), 2) for x in e.Avg_Sbmtd_Chrg.quantile([.1, .5, .9])],
}
# what explains price ratio deviations: NPP status alone
X = ps[['npp']].astype(float); y = np.log(ps.price_ratio.clip(.05, 20))
lr = LinearRegression().fit(X, y, sample_weight=w)
res['part1']['r2_log_price_ratio_on_npp'] = float(lr.score(X, y, sample_weight=w))

# ---------- Part 2: provider level, why spend per patient differs ----------
pv = pv[(pv.Med_Tot_Benes.fillna(0) >= 11) & (pv.Med_Mdcr_Alowd_Amt > 0)].copy()
pv['spend_pb'] = pv.Med_Mdcr_Alowd_Amt / pv.Med_Tot_Benes
pv['srv_pb'] = pv.Med_Tot_Srvcs / pv.Med_Tot_Benes
pv['allowed_ps'] = pv.Med_Mdcr_Alowd_Amt / pv.Med_Tot_Srvcs
pv['markup'] = pv.Med_Sbmtd_Chrg / pv.Med_Mdcr_Alowd_Amt
pv['dual_share'] = pv.Bene_Dual_Cnt / (pv.Bene_Dual_Cnt + pv.Bene_Ndual_Cnt)
pv['rural'] = (pv.Rndrng_Prvdr_RUCA >= 4).astype(float)

a = ps.groupby('Rndrng_NPI').agg(allowed=('allowed_tot', 'sum'), srv=('Tot_Srvcs', 'sum'))
a['ref_allowed'] = (ps.p_ref * ps.Tot_Srvcs).groupby(ps.Rndrng_NPI).sum()
a['price_index'] = a.allowed / a.ref_allowed               # pays more/less than state avg for the same codes
a['mix_value'] = a.ref_allowed / a.srv                       # avg state price of the services they bill
em = ps[ps.HCPCS_Cd.isin(['99212', '99213', '99214', '99215'])]
eh = em.assign(hi=em.HCPCS_Cd.isin(['99214', '99215'])*em.Tot_Srvcs).groupby('Rndrng_NPI').agg(hi=('hi', 'sum'), n=('Tot_Srvcs', 'sum'))
a['em_hi_share'] = (eh.hi/eh.n).where(eh.n >= 50)
pv = pv.join(a, on='Rndrng_NPI')

spec_n = pv.Rndrng_Prvdr_Type.value_counts()
pv = pv[pv.Rndrng_Prvdr_Type.isin(spec_n[spec_n >= 40].index) & pv.price_index.notna()].copy()
res['part2_providers'] = int(len(pv)); res['part2_specialties'] = int(pv.Rndrng_Prvdr_Type.nunique())

# exact log decomposition within specialty: log spend_pb = log srv_pb + log allowed_ps
for c in ['spend_pb', 'srv_pb', 'allowed_ps', 'mix_value', 'price_index', 'markup', 'Bene_Avg_Risk_Scre']:
    pv['l_'+c] = np.log(pv[c].clip(lower=1e-6))
for c in ['l_spend_pb', 'l_srv_pb', 'l_allowed_ps', 'l_mix_value', 'l_price_index', 'l_markup']:
    pv['d_'+c[2:]] = pv[c] - pv.groupby('Rndrng_Prvdr_Type')[c].transform('median')
v = pv.d_spend_pb.var()
res['part2_variance_share_within_specialty'] = {
  'volume (services per patient)': float(pv.d_spend_pb.cov(pv.d_srv_pb)/v),
  'payment per service': float(pv.d_spend_pb.cov(pv.d_allowed_ps)/v),
}
res['part2_spread'] = {'median_ratio_p90_to_p10_spend_per_patient_within_specialty':
    float(pv.groupby('Rndrng_Prvdr_Type').spend_pb.apply(lambda s: s.quantile(.9)/s.quantile(.1)).median())}

# how much does patient mix explain? within-specialty regression
pat = ['l_Bene_Avg_Risk_Scre', 'Bene_Avg_Age', 'dual_share', 'rural']
def within(df, cols):
    return df[cols] - df.groupby('Rndrng_Prvdr_Type')[cols].transform('mean')
d = pv.dropna(subset=pat+['l_spend_pb']).copy()
Xp = within(d, pat); y = within(d, ['l_spend_pb'])['l_spend_pb']
m1 = LinearRegression().fit(Xp, y)
res['part2_r2_patient_factors'] = float(m1.score(Xp, y))
res['part2_patient_coefs'] = dict(zip(pat, map(float, m1.coef_)))
d['resid'] = y - m1.predict(Xp)
# of the unexplained part, what drives it
Xd = within(d, ['l_srv_pb', 'l_mix_value', 'l_price_index'])
m2 = LinearRegression().fit(Xd, d.resid)
res['part2_resid_r2_on_volume_mix_price'] = float(m2.score(Xd, d.resid))
for c in ['l_srv_pb', 'l_mix_value', 'l_price_index']:
    res.setdefault('part2_resid_r2_single', {})[c] = float(LinearRegression().fit(Xd[[c]], d.resid).score(Xd[[c]], d.resid))
pv = pv.join(d['resid'])

# per-specialty summary table
spec = pv.groupby('Rndrng_Prvdr_Type').agg(providers=('Rndrng_NPI', 'size'),
    median_spend_per_patient=('spend_pb', 'median'),
    p90_to_p10=('spend_pb', lambda s: s.quantile(.9)/s.quantile(.1)),
    median_services_per_patient=('srv_pb', 'median'),
    median_markup=('markup', 'median'))
spec.sort_values('providers', ascending=False).round(2).to_csv(O+'specialty_summary.csv')

# ---------- Part 3: outliers (Isolation Forest on within-specialty z-scores) ----------
feat = ['d_srv_pb', 'd_mix_value', 'd_price_index', 'd_markup', 'resid']
f = pv.dropna(subset=feat).copy()
Z = f[feat].copy()
for c in feat:
    gg = f.groupby('Rndrng_Prvdr_Type')[c]
    Z[c] = (f[c] - gg.transform('median')) / (gg.transform(lambda s: (s - s.median()).abs().median()*1.4826) + 1e-9)
Z = Z.clip(-10, 10)
f['em_hi_z'] = ((f.em_hi_share - f.groupby('Rndrng_Prvdr_Type').em_hi_share.transform('mean')) /
                f.groupby('Rndrng_Prvdr_Type').em_hi_share.transform('std'))
iso = IsolationForest(n_estimators=500, contamination=0.02, random_state=0).fit(Z)
f['anomaly_score'] = -iso.score_samples(Z)
f['flag_top2pct'] = iso.predict(Z) == -1
for c in feat: f['z_'+c] = Z[c]
f['main_driver'] = Z.abs().idxmax(axis=1).map({'d_srv_pb': 'volume', 'd_mix_value': 'service mix',
    'd_price_index': 'price per code', 'd_markup': 'charge markup', 'resid': 'unexplained spend'})
res['part3'] = {'scored': int(len(f)), 'flagged': int(f.flag_top2pct.sum()),
    'flagged_driver_counts': f[f.flag_top2pct].main_driver.value_counts().to_dict(),
    'flagged_by_specialty_top': f[f.flag_top2pct].Rndrng_Prvdr_Type.value_counts().head(8).to_dict(),
    'flagged_high_spend_share': float((f[f.flag_top2pct].resid > 0).mean())}

# validation against LEIE (excluded after 2024 billing)
ln = leie[leie.NPI.ne('0')][['NPI', 'EXCLTYPE', 'EXCLDATE']]
f = f.merge(ln, left_on='Rndrng_NPI', right_on='NPI', how='left')
f['pct_rank'] = f.anomaly_score.rank(pct=True)
ex = f[f.EXCLDATE.notna()]
res['validation'] = {'excluded_in_scored_set': int(len(ex)),
    'rows': ex[['Rndrng_Prvdr_Type', 'EXCLTYPE', 'EXCLDATE', 'pct_rank', 'main_driver']].round(3).to_dict('records')}

cols = ['Rndrng_NPI', 'Rndrng_Prvdr_Last_Org_Name', 'Rndrng_Prvdr_First_Name', 'Rndrng_Prvdr_Crdntls',
        'Rndrng_Prvdr_Type', 'Rndrng_Prvdr_City', 'Med_Tot_Benes', 'spend_pb', 'srv_pb', 'allowed_ps',
        'price_index', 'markup', 'em_hi_share', 'Bene_Avg_Risk_Scre', 'resid', 'anomaly_score',
        'flag_top2pct', 'main_driver'] + ['z_'+c for c in feat] + ['EXCLTYPE', 'EXCLDATE']
f.sort_values('anomaly_score', ascending=False)[cols].round(4).to_csv(O+'provider_scores.csv', index=False)

# E/M upcoding view
emv = f.dropna(subset=['em_hi_share'])
res['em'] = {'providers_with_50plus_visits': int(len(emv)),
    'median_hi_share': float(emv.em_hi_share.median()),
    'p90_hi_share': float(emv.em_hi_share.quantile(.9)),
    'corr_hi_share_vs_risk': float(emv.em_hi_share.corr(emv.Bene_Avg_Risk_Scre))}
json.dump(res, open(O+'results.json', 'w'), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))