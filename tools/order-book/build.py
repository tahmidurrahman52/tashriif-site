"""Order Book report, step 2. Usage: python3 -I tools/order-book/build.py <repo root> <folder with the saved tool results>

Takes the newest @@OB...@@E@@ block made by pull.js, checks it against the ERP grand total, and writes
analysis/order-book/data.json (encrypted). Changes nothing if a check fails. Prints a one-line summary.
"""
import base64, glob, json, os, re, sys
root, res = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.path.insert(0, os.path.join(root, 'tools', 'protect'))
import common as C
import protect
SAME = {'NEWYORKER': 'NEW YORKER'}  # the same buyer typed two ways in the ERP
found = []
for f in glob.glob(res + '/**/*', recursive=True):
    if os.path.isfile(f):
        for b in re.findall(r'@@OB([A-Za-z0-9+/=]+)@@E@@', open(f, errors='ignore').read()):
            found.append(json.loads(base64.b64decode(b)))
if not found:
    sys.exit('STOPPED: no pull result found')
d = max(found, key=lambda x: x['at'])
if abs(d['sumQty'] - d['erpQty']) > 1 or abs(d['sumFob'] - d['erpFob']) > 100:
    sys.exit(f"STOPPED: rows do not add up to the ERP grand total {d['sumQty']} vs {d['erpQty']}, {d['sumFob']} vs {d['erpFob']}")
agg = {}
for y, m, b, *v in d['cells']:
    a = agg.setdefault((y, m, SAME.get(b, b)), [0, 0, 0, 0])
    for i, x in enumerate(v):
        a[i] += x
months = sorted({k[:2] for k in agg})
if len(d['cells']) < 600 or months[0] != (2025, 1) or any(not 1 <= m <= 12 for _, m in months):
    sys.exit(f'STOPPED: unexpected data, {len(d["cells"])} cells, months {months[:1]}..{months[-1:]}')
out = {'asOf': d['at'], 'to': d['to'], 'rows': [[*k, *v] for k, v in sorted(agg.items())]}
p = os.path.join(root, 'analysis', 'order-book', 'data.json')
open(p, 'wb').write(C.encrypt_bytes(json.dumps(out, separators=(',', ':')).encode()))
T = {}
for (y, m, b), v in agg.items():
    t = T.setdefault(y, [0, 0, 0, 0])
    for i, x in enumerate(v):
        t[i] += x
L = months[-1]
lm = [(b, v) for (y, m, b), v in agg.items() if (y, m) == L]
print(json.dumps({'ok': True, 'asOf': d['at'], 'through': '%d-%02d' % L, 'erpLines': d['lines'],
                  'years': {y: dict(zip(('orders', 'qty', 'fob', 'cm'), v)) for y, v in sorted(T.items())},
                  'lastMonth': dict(zip(('orders', 'qty', 'fob', 'cm'), [sum(v[i] for _, v in lm) for i in range(4)])),
                  'topBuyers': [[b, v[1]] for b, v in sorted(lm, key=lambda t: -t[1][1])[:3]]}))
