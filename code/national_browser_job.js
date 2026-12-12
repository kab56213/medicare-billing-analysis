// National check, run in a browser console on https://oig.hhs.gov/exclusions/exclusions_list.asp
// (that page can read both the OIG exclusion list and the CMS data API).
// For each billing year it scores every US individual provider against peers of the same
// specialty in the same state, labels providers excluded 1-3 years later, and computes AUCs.
// Results end up in window.N.years; window.N.sample holds a case-control sample for national.py.
// Be gentle with data.cms.gov: it rate-limits (HTTP 429). Keep CONCURRENCY low.
const CONCURRENCY = 3;
window.N = { log: [], err: null, years: {}, sample: [] };
(async () => {
  try {
    // 1. Exclusion list: NPI -> [exclusion type, exclusion year]
    const parseLine = l => { const o = []; let cur = '', q = false; for (const ch of l) { if (ch == '"') q = !q; else if (ch == ',' && !q) { o.push(cur); cur = ''; } else cur += ch; } o.push(cur); return o; };
    const L = (await fetch('/exclusions/downloadables/UPDATED.csv').then(r => r.text())).split(/\r?\n/);
    const H = parseLine(L[0]), iN = H.indexOf('NPI'), iT = H.indexOf('EXCLTYPE'), iD = H.indexOf('EXCLDATE');
    const leie = new Map();
    for (let k = 1; k < L.length; k++) { if (!L[k]) continue; const f = parseLine(L[k]); if (f[iN] && f[iN] != '0' && !leie.has(f[iN])) leie.set(f[iN], [f[iT], +f[iD].slice(0, 4)]); }
    const fraud = new Set(['1128a1', '1128a3', '1128b7', '1128a2', '1128b1', '1128b2']);
    // 2. CMS "Medicare Physician & Other Practitioners - by Provider" dataset ids by year
    const ids = { 2019: '6a53afe5-1cbc-4b33-9dc8-926ee532dc66', 2020: '29d799aa-c660-44fe-a51a-72c4b3e661ac', 2021: '44e0a489-666c-4ea4-a1a2-360b6cdc19db', 2022: '21555c17-ec1b-4e74-b2c6-925c6cbb3147', 2023: '8ba584c6-a43a-4b0b-a35a-eb9a59e3a571' };
    const C = 'Rndrng_NPI,Rndrng_Prvdr_Ent_Cd,Rndrng_Prvdr_Type,Rndrng_Prvdr_State_Abrvtn,Rndrng_Prvdr_RUCA,Med_Tot_Benes,Med_Tot_Srvcs,Med_Sbmtd_Chrg,Med_Mdcr_Alowd_Amt,Tot_HCPCS_Cds,Bene_Avg_Age,Bene_Dual_Cnt,Bene_Ndual_Cnt,Bene_Avg_Risk_Scre';
    const med = a => { const s = Float64Array.from(a).sort(); const n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
    const sleep = ms => new Promise(s => setTimeout(s, ms));
    const getJ = async u => { for (let t = 0; t < 6; t++) { try { const r = await fetch(u); if (r.status === 429) throw 0; return JSON.parse(await r.text()); } catch (e) { await sleep(5000 * (t + 1)); } } throw new Error('failed ' + u); };
    const auc = (arr, key, lab) => { const s = arr.map(r => [r[key], r[lab]]).sort((a, b) => a[0] - b[0]); let rs = 0, n1 = 0, i = 0; while (i < s.length) { let j = i; while (j < s.length && s[j][0] === s[i][0]) j++; const rk = (i + j + 1) / 2; for (let k = i; k < j; k++) if (s[k][1]) { rs += rk; n1++; } i = j; } const n0 = s.length - n1; return n1 && n0 ? (rs - n1 * (n1 + 1) / 2) / (n1 * n0) : null; };
    for (const [y, id] of Object.entries(ids)) {
      // 3. Pull every provider, keep individuals with 11+ patients and complete patient profile
      const base = `https://data.cms.gov/data-api/v1/dataset/${id}/data`;
      const st = await getJ(base + '/stats'); const offs = []; for (let o = 0; o < st.found_rows; o += 5000) offs.push(o);
      const rows = []; let i = 0;
      const worker = async () => { while (i < offs.length) { const o = offs[i++]; const j = await getJ(`${base}?size=5000&offset=${o}&column=${C}`);
        for (const r of j) { if (r.Rndrng_Prvdr_Ent_Cd !== 'I') continue;
          const b = +r.Med_Tot_Benes, s = +r.Med_Tot_Srvcs, al = +r.Med_Mdcr_Alowd_Amt, ch = +r.Med_Sbmtd_Chrg, cd = +r.Tot_HCPCS_Cds, ag = +r.Bene_Avg_Age, du = +r.Bene_Dual_Cnt, nd = +r.Bene_Ndual_Cnt, rk = +r.Bene_Avg_Risk_Scre;
          if (!(b >= 11 && al > 0 && s > 0 && ch > 0 && cd > 0 && ag > 0 && rk > 0 && r.Bene_Dual_Cnt !== '' && du + nd > 0)) continue;
          rows.push({ npi: r.Rndrng_NPI, g: r.Rndrng_Prvdr_Type + '|' + r.Rndrng_Prvdr_State_Abrvtn, spec: r.Rndrng_Prvdr_Type,
            ls: Math.log(al / b), lv: Math.log(s / b), lp: Math.log(al / s), lm: Math.log(ch / al), lc: Math.log(cd),
            x: [Math.log(rk), ag, du / (du + nd), +r.Rndrng_Prvdr_RUCA >= 4 ? 1 : 0] }); }
        await sleep(200); } };
      await Promise.all(Array.from({ length: CONCURRENCY }, worker));
      // 4. Peer groups = specialty x state with 30+ providers
      const G = new Map(); rows.forEach((r, k) => (G.get(r.g) || G.set(r.g, []).get(r.g)).push(k));
      const keep = [...G.values()].filter(ix => ix.length >= 30);
      // 5. Within-group regression of log spend per patient on patient profile -> residual = unexplained spend
      const XtX = Array.from({ length: 4 }, () => [0, 0, 0, 0]), Xty = [0, 0, 0, 0];
      for (const ix of keep) { const m = [0, 0, 0, 0]; let my = 0; for (const k of ix) { rows[k].x.forEach((v, j) => m[j] += v); my += rows[k].ls; } m.forEach((v, j) => m[j] = v / ix.length); my /= ix.length;
        for (const k of ix) { const r = rows[k]; r.dx = r.x.map((v, j) => v - m[j]); r.dy = r.ls - my; for (let a = 0; a < 4; a++) { Xty[a] += r.dx[a] * r.dy; for (let c = 0; c < 4; c++) XtX[a][c] += r.dx[a] * r.dx[c]; } } }
      const A = XtX.map((row, a) => [...row, Xty[a]]);
      for (let c = 0; c < 4; c++) { let p = c; for (let r = c + 1; r < 4; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r; [A[c], A[p]] = [A[p], A[c]]; for (let r = 0; r < 4; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let k = c; k < 5; k++) A[r][k] -= f * A[c][k]; } }
      const beta = A.map((r, c) => r[4] / r[c]);
      // 6. Robust z-scores within peer group (median / MAD), capped at +-10
      const out = [], F = ['lv', 'lp', 'lm', 'lc', 'res'];
      for (const ix of keep) { for (const k of ix) { const r = rows[k]; r.res = r.dy - r.dx.reduce((s, v, j) => s + v * beta[j], 0); }
        for (const f of F) { const v = ix.map(k => rows[k][f]); const md = med(v); const mad = med(v.map(q => Math.abs(q - md))) * 1.4826 + 1e-9; ix.forEach(k => rows[k]['z' + f] = Math.max(-10, Math.min(10, (rows[k][f] - md) / mad))); }
        ix.forEach(k => out.push(rows[k])); }
      // 7. Label: excluded 1-3 years after this billing year
      for (const r of out) { const e = leie.get(r.npi); r.lab = e && e[1] > +y && e[1] <= +y + 3 ? 1 : 0; r.labF = r.lab && fraud.has(e[0]) ? 1 : 0; r.et = e ? e[0] : ''; r.ey = e ? e[1] : 0; r.comb = (r.zlv + r.zres) / 2; }
      const res = { n: out.length, pos: out.reduce((a, r) => a + r.lab, 0), posF: out.reduce((a, r) => a + r.labF, 0), beta, auc: {}, aucF: {}, top: {} };
      for (const f of [...F, 'comb']) { const key = f === 'comb' ? 'comb' : 'z' + f; res.auc[f] = auc(out, key, 'lab'); res.aucF[f] = auc(out, key, 'labF'); }
      for (const key of ['zres', 'zlv', 'comb']) { const s = out.map(r => [r[key], r.lab]).sort((a, b) => b[0] - a[0]); res.top[key] = {}; for (const k of [.01, .02, .05, .1]) res.top[key][k] = s.slice(0, Math.round(s.length * k)).reduce((a, b) => a + b[1], 0); }
      N.years[y] = res;
      // 8. Case-control sample: all later-excluded + 12,000 random never-excluded
      const neg = out.filter(r => !r.lab && !r.ey);
      for (let k = 0; k < 12000; k++) { const r = neg[Math.floor(Math.random() * neg.length)]; N.sample.push([y, r.spec, 0, '', 0, r.zlv, r.zlp, r.zlm, r.zlc, r.zres].join('|')); }
      out.filter(r => r.ey).forEach(r => N.sample.push([y, r.spec, r.lab, r.et, r.ey, r.zlv, r.zlp, r.zlm, r.zlc, r.zres].join('|')));
      N.log.push(`${y}: ${out.length} providers, ${res.pos} later excluded`); console.log(N.log.at(-1));
    }
    N.finished = true;
    // Save outputs: copy(JSON.stringify(N.years)) -> results/national_by_year.json
    //               copy('year|spec|lab|et|ey|zlv|zlp|zlm|zlc|zres\n' + N.sample.join('\n')) -> data/national_case_control_sample.psv
  } catch (e) { N.err = String(e); console.error(e); }
})();