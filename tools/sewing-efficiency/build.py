"""Build the Sewing Efficiency Review pages from one raw ERP extract.

usage: python3 build.py RAW.json SITE_ROOT
  - writes SITE_ROOT/analysis/sewing-efficiency/YYYY-MM/index.html (that month)
  - writes SITE_ROOT/analysis/sewing-efficiency/index.html (latest month)
  - writes SITE_ROOT/analysis/sewing-efficiency/months.json (list for the Month selector on every page)
  - refreshes the numbers on the card in SITE_ROOT/analysis/index.html (between se-card markers; latest month only)
  - prints a short JSON summary for the run report
"""
import json, os, re, subprocess, sys, datetime, collections as C

HERE = os.path.dirname(os.path.abspath(__file__))
raw, root = sys.argv[1], sys.argv[2]
app = os.path.join('/tmp', 'se_app.json')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'prep.py'), raw, app], check=True, stdout=subprocess.DEVNULL)
D = json.load(open(app))
month, mname, mon, year = D['month'], D['monthName'], D['mon'], D['year']

base = os.path.join(root, 'analysis', 'sewing-efficiency')
os.makedirs(os.path.join(base, month), exist_ok=True)
months = sorted({m for m in os.listdir(base) if re.fullmatch(r'\d{4}-\d{2}', m)} | {month})
latest = months[-1]

tpl = open(os.path.join(HERE, 'template.html')).read()
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=6))).isoformat(timespec='minutes')


def page(is_root):
    t = tpl.replace('__MONTHNAME__', mname).replace('__YEAR__', str(year))
    t = t.replace('__DATA__', json.dumps(D, ensure_ascii=False, separators=(',', ':'))).replace('__GEN__', now)
    def mlab(m):
        return datetime.date(int(m[:4]), int(m[5:]), 1).strftime('%B %Y')
    t = t.replace('__MONTHOPTS__', ''.join(f'<option value="{m}"{" selected" if m == month else ""}>{mlab(m)}</option>' for m in reversed(months)))
    t = t.replace('__MONTH__', month)
    nav = '<a href="/analysis/" style="color:#9fc3d9;text-decoration:none">← My Analysis</a>'
    others = [m for m in months if m != month]
    if others:
        def lab(m):
            return datetime.date(int(m[:4]), int(m[5:]), 1).strftime('%b %Y')
        nav += ' · Other months: ' + ' '.join(f'<a href="/analysis/sewing-efficiency/{m}/" style="color:#9fc3d9">{lab(m)}</a>' for m in others)
    a = '<div class="eyebrow">Eurotex Group · IE &amp; Planning</div>'
    assert a in t
    return t.replace(a, f'<div class="eyebrow">{nav} · Eurotex Group · IE &amp; Planning</div>')


open(os.path.join(base, month, 'index.html'), 'w').write(page(False))
open(os.path.join(base, 'months.json'), 'w').write(json.dumps(months))
if month == latest:
    open(os.path.join(base, 'index.html'), 'w').write(page(True))

# ---- summary numbers
rows = D['rows']
av = sum(r[7] for r in rows); tm = sum(r[9] for r in rows); pm = sum(r[10] for r in rows)
cm = sum(r[11] for r in rows); fob = sum(v[0] for v in D['fob'].values())
days = sorted({r[0] for r in rows}); lines = {r[1] for r in rows}
by = C.defaultdict(lambda: [0, 0, 0]); fac = {f['id']: f['code'] for f in D['fac']}
L = {l['id']: l for l in D['lines']}
for r in rows:
    b = by[fac[L[r[1]]['f']]]; b[0] += r[7]; b[1] += r[9]; b[2] += r[10]
summary = {
    'month': month, 'days': f'{days[0]}-{days[-1]} {mon}' if days else '', 'lastDay': days[-1] if days else None,
    'lines': len(lines), 'targetEff': round(tm / av * 100, 1), 'achievedEff': round(pm / av * 100, 1),
    'achVsTarget': round(pm / tm * 100, 1), 'cm': round(cm), 'fob': round(fob), 'cmPctFob': round(cm / fob * 100, 1) if fob else None,
    'byFactory': {k: {'eff': round(v[2] / v[0] * 100, 1), 'achVsTgt': round(v[2] / v[1] * 100, 1)} for k, v in by.items()},
    'remarks': len(D['rem']), 'patchedLineDays': len(D['patched']), 'missingLineDays': len(D['missingRows']),
}

# ---- refresh the card on /analysis/
idx = os.path.join(root, 'analysis', 'index.html')
s = open(idx).read()
kv = (f'<!--se-kv--><div><b>{summary["lines"]}</b><span>lines · {summary["days"]}</span></div>'
      f'<div><b>{summary["achievedEff"]}%</b><span>achieved vs {summary["targetEff"]}% target</span></div>'
      f'<div><b>{summary["remarks"]}</b><span>board remarks read</span></div><!--/se-kv-->')
s2 = re.sub(r'<!--se-kv-->.*?<!--/se-kv-->', kv, s, flags=re.S)
s2 = re.sub(r'<!--se-badge-->.*?<!--/se-badge-->', f'<!--se-badge-->Updated daily · {mname} {year}<!--/se-badge-->', s2, flags=re.S)
s2 = re.sub(r'<!--se-title-->.*?<!--/se-title-->', '<!--se-title-->Sewing Efficiency Review — Line-wise<!--/se-title-->', s2, flags=re.S)
if s2 != s and month == latest:
    open(idx, 'w').write(s2)
# The hub page is stored encrypted (tools/protect), so it also reads its card numbers from hub.json
# (encrypted too by protect.py). Write it for the latest month.
if month == latest:
    open(os.path.join(root, 'analysis', 'hub.json'), 'w').write(json.dumps({'se': {
        'kv': kv.replace('<!--se-kv-->', '').replace('<!--/se-kv-->', ''), 'badge': f'Updated daily · {mname} {year}'}}))
print(json.dumps(summary))
