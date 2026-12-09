"""Merge a Click ERP CPM pull into analysis/cpm/data.json.

Usage: python3 -I tools/cpm/build.py <cpm_click_YYYY-MM-DD.json> <repo root>

Input: made in a Click ERP tab by tools/cpm/pull.js (Sewing Summary API, floors summed per factory per day):
  rows [factoryId, "YYYY-MM-DD", availMin, earnMin, targetEarnMin, targetAvailMin, cmUSD, costUSD]
  costUSD = ERP PER_DAY_MC_COST x RUNNINGMC (summed over floors).
Days inside the pull's from..to window replace what data.json had; older days are kept (only if a plain
data.json is present — on the site it is encrypted, so pull.js now pulls the whole history from 2026-06-01).
Prints a one-line JSON summary (asOf, days, rows, month-to-date group figures).
"""
import json, sys, os
src, root = sys.argv[1], sys.argv[2]
new = json.load(open(src))
path = os.path.join(root, 'analysis', 'cpm', 'data.json')
old = json.load(open(path)) if os.path.exists(path) and open(path, 'rb').read(4) != b'TSE1' else {'rows': []}
lo, hi = new['from'], new['to']
rows = [r for r in old['rows'] if not (lo <= r[1] <= hi)]
rows += [r for r in new['rows'] if r[0] in (1, 2, 3, 4, 5, 6) and lo <= r[1] <= hi and r[2] > 0]
rows.sort(key=lambda r: (r[1], r[0]))
asof = max(r[1] for r in rows)
json.dump({'asOf': asof, 'pulledAt': new['pulledAt'], 'cols': new['cols'], 'rows': rows}, open(path, 'w'), separators=(',', ':'))
mtd = [r for r in rows if r[1][:7] == asof[:7]]
s = [sum(r[i] for r in mtd) for i in range(2, 8)]
av, ea, te, ta, cm, cost = s
base, mk = cost / av, cm / ea
out = {'asOf': asof, 'pulledAt': new['pulledAt'], 'rows': len(rows), 'days': len({r[1] for r in rows}),
       'mtd': {'month': asof[:7], 'baseCPM': round(base, 4), 'actualCPM': round(cost / ea, 4), 'reqMktgCPM': round(cost / ea * 1.1, 4),
               'mktgCPM': round(mk, 4), 'eff': round(ea / av * 100, 1), 'breakEven': round(base / mk * 100, 1), 'target': round(te / ta * 100, 1)},
       'byFactory': {}}
N = {1: 'EKL', 2: 'BC', 3: 'TEX1', 4: 'TEX2', 5: 'EKGL', 6: 'CAL'}
for f, n in N.items():
    m = [r for r in mtd if r[0] == f]
    if not m: continue
    av, ea, te, ta, cm, cost = [sum(r[i] for r in m) for i in range(2, 8)]
    b, k = cost / av, cm / ea
    out['byFactory'][n] = {'eff': round(ea / av * 100, 1), 'breakEven': round(b / k * 100, 1), 'target': round(te / ta * 100, 1), 'mktgCPM': round(k, 4), 'reqMktgCPM': round(cost / ea * 1.1, 4)}
# Publish the data encrypted (see tools/protect): data.json is rewritten in place, readable only after login.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'protect'))
import protect; protect.run(root)
print(json.dumps(out))
