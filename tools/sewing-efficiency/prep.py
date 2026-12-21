import json, re, sys, collections as C

src = sys.argv[1]
d = json.load(open(src))
E, H, T, CM = d['E'], d['H'], d['T'], d['C']

FB = d.get('F', {})
SS = d.get('S', {})   # 'day' -> {'factoryId|FLOOR NAME': [availMin, cost US$ = PER_DAY_MC_COST x RUNNINGMC]}  (ERP Sewing Summary)


def floor_cpm():
    # cost per available minute per factory-day-floor; factory month average where a floor-day is missing
    out, fac = {}, {}
    for day, fl in SS.items():
        for k, (av, cost) in fl.items():
            f = k.split('|')[0]
            if av > 0 and cost > 0:
                out[f"{day}|{k}"] = cost / av
                a = fac.setdefault(f, [0, 0]); a[0] += cost; a[1] += av
    return out, {f: c / a for f, (c, a) in fac.items() if a}
MONTH = {k: d.get(k) for k in ('month', 'monthName', 'mon', 'year')}

# --- Where the ERP Sewing Efficiency Report shows zero output for a line-day but the ERP Daily Sewing
# Efficiency Report has output, take pcs, earn min, CM, available & target earn min from the Daily report.
PATCHED = []
for e in E:
    x = FB.get(f"{e[0]}|{e[1]}", {}).get(e[3])
    if x and e[7] == 0 and x[1] > 0:
        fob, q, em, cm, av, tm = x
        e[7] = q; e[5] = em; e[15] = cm
        if av: e[11] = av
        if tm: e[13] = tm
        if e[9]: e[8] = round(e[11] / e[9] / 60, 2)
        PATCHED.append([e[0], e[1], e[3]])


FAC = {1: 'EKL', 2: 'BC', 3: 'TEX1', 4: 'TEX2', 5: 'EKGL', 6: 'CAL'}
FACNAME = {1: 'Eurotex Knitwear Ltd', 2: 'Bally Cotton Knit Dress Ltd', 3: 'Tex Asia Unit-1',
           4: 'Tex Asia Unit-2', 5: 'Euro Knit Spinn Garments', 6: 'Consist Apparel Ltd'}


def fob_of(e):
    x = FB.get(f"{e[0]}|{e[1]}", {}).get(e[3])
    return x[0] if x else 0


def floor_short(f):
    m = re.search(r'(\d+)\s*(ST|ND|RD|TH)', f)
    if 'SHADE' in f:
        return 'Shade Floor'
    if m:
        return m.group(1) + m.group(2).lower() + ' Floor'
    return 'Sewing Floor'


# ---------- remark classification ----------
CATS = [
    ('unrest', 'Worker unrest / incident',
     r'worker\s*incident|unrest|workers unity|duty deu to workers|production (off|stop) due to worker|^\s*90 minute\s*$'),
    ('process', 'Rework on earlier output / process pending',
     r'previous prod|previous produced|without|witout|label attach in previous'),
    ('approval', 'Approval / decision delay',
     r'approva|approved|decision|dessition|booking problem'),
    ('print', 'Print / embroidery issue', r'print|embotary|embroid'),
    # Tahmid: shade problems are dyeing problems
    ('dyeing', 'Dyeing problem (shade)',
     r'shade|\bshad\b|seade|sading|sheed|shead|shading'),
    ('quality', 'Quality / cut panel',
     r'quality|cut panel|cutt?(ing)? mista(c)?ke?|mistack|shape|spot problem|rib not ok|duseing'),
    # Tahmid: cuff / collar / moon supply delays are cutting problems
    ('input', 'Cutting problem / input supply',
     r'input|line gap|neck rib short|not cutting supply|rib problem|rib .*supply|jumping layout .*gap|cuff booking'
     r'|(cuff|collar|coll?our|\bmoon\b|plaket|placket).*(supply|saplay|delay|delly|stop)|neck ?tape?\b.*short|cutting (problem|hand)|uneven'),
    ('trims', 'Trims & accessories (label, button, thread)',
     r'lable|label|lavel|care level|button not|batton short|thread problem|thaead|thred problem|suta|elastic|bow problem|snap|not in house|flage'),
    ('machine', 'Machine breakdown / servicing',
     r'machine|mechine|machie|macine|machin|m ?/ ?c|bar ?t[ae]ck|bartac|\bmc\b|needel|needle|skip|servicing|sarbising|setup|setting|satting|satting|not repaired|folder|electric|kanshai|kanchai|kanchine|kansa|hole|hol |tuil|twill|piping|bodyhem|body ?ham|bodyhum|fallook|falt lock|f/l|look m/c|loock|topseen|plain|plane|boxcr|lock'),
    ('manpower', 'Operator short / absent / late',
     r'oparetor|operator|op short|op late|late come|man short|man shprt|man ?power|manpower|helper|not present|missing|\bop\b|extra \d+ man'),
    ('capacity', 'Operation bottleneck (capacity)', r'capacity'),
    ('layout', 'New layout / style change',
     r'new lay|lawout|laout|layou|layout|jumping|gumpig|new input|2 style'),
    ('transfer', 'Transfer problem', r'transfer|tranasfer'),
]
CAT_ORDER = [c[0] for c in CATS]
CAT_LABEL = {c[0]: c[1] for c in CATS}
CAT_LABEL['other'] = 'Unclear remark'


OVERRIDE = {
    'output nil deu to sanep and mull problem': (['machine'], 'Snap button machine mould (press die) was damaged'),
    'bottom top stitch 1 hours 20 min': (['machine'], 'Bottom top-stitch flatlock machine was down 1 h 20 min'),
    'buyer jeans fritz': (['layout'], 'James Fritz order inserted mid-run into the line'),
}


def classify(t):
    s = ' '.join(t.lower().split())
    if s in OVERRIDE:
        return list(OVERRIDE[s][0])
    out = [k for k, _, rx in CATS if re.search(rx, s)]
    # "new input" belongs to layout, not input gap
    if 'layout' in out and 'input' in out and not re.search(r'input (gap|gup|nil|problem)|rib', s):
        out.remove('input')
    if 'capacity' in out and 'machine' in out and not re.search(r'problem|machine|m/c', s):
        out.remove('machine')
    return out or ['other']


def hm(a, b):
    a = int(a); b = int(b)
    return a * 60 + b if b < 60 else None


def loss_min(t):
    s = ' '.join(t.lower().split())
    if re.search(r'duty deu', s):
        return None  # short duty day, not a line loss
    if re.search(r'till now|tell now|still not', s):
        return -1  # ongoing / not stated
    tot = 0; found = False
    # h.mm with hour/min word  e.g. 1.20 min, 1.30 hrs, 2.20 hours
    for m in re.finditer(r'(\d{1,2})\.(\d{2})\s*(hours?|hrs?|hohurs|hous|min\w*|mit)', s):
        v = hm(m.group(1), m.group(2))
        if v is not None:
            tot += v; found = True
    s2 = re.sub(r'(\d{1,2})\.(\d{2})\s*(hours?|hrs?|hohurs|hous|min\w*|mit)', ' ', s)
    for m in re.finditer(r'(\d+(?:\.\d)?)\s*(hours?|hrs?|hohurs|hous|hour)\b', s2):
        tot += float(m.group(1)) * 60; found = True
    for m in re.finditer(r'(\d+)\s*(mins?|minutes?|minute|minits|minuts|minitis|mit)\b', s2):
        tot += int(m.group(1)); found = True
    return round(tot) if found else None


# ---------- lines ----------
lines = {}
for e in E:
    lid = e[4]
    if lid not in lines:
        lines[lid] = {'id': lid, 'f': e[1], 'fl': floor_short(e[2]), 'flr': e[2], 'n': e[3]}

# hourly + style by (day,line)
hr = C.defaultdict(list)
for h in H:
    hr[(h[0], h[2])].append(h)

rem = C.defaultdict(list)
REM = []
for c in CM:
    cats = classify(c[2])
    lm = loss_min(c[2])
    note = OVERRIDE.get(' '.join(c[2].lower().split()), (None, ''))[1]
    REM.append([c[0], c[1], ' '.join(c[2].split()), c[3], cats, lm, note])
    rem[(c[0], c[1])].append(len(REM) - 1)

ROWS = []
for e in E:
    day, f, flr, ln, lid, pmin, smv, qty, hrs, mp, op, avail, tq, tmin, loss, cm = e
    hs = hr.get((day, lid), [])
    styles = []
    hsum = [0] * 16
    htg = 0
    rd = None
    for h in hs:
        styles.append([h[3] or '', h[4] or '', h[5] or '', h[6], h[10], (h[11] or '')[5:]])
        for i, v in enumerate(h[13]):
            if v and v > 0:
                hsum[i] += v
        if h[7] and (h[8] or 0) > 0:
            htg = max(htg, h[7])
        if h[10] is not None:
            rd = h[10] if rd is None else min(rd, h[10])
    while hsum and not hsum[-1]:
        hsum.pop()
    ROWS.append([day, lid, smv, qty, hrs, mp, op, avail, tq, tmin, round(pmin, 1), cm,
                 styles, htg, hsum, rem.get((day, lid), [])])

# remarks on lines/days without efficiency rows (keep, still attach by line)
used = {i for r in ROWS for i in r[15]}
orphan = [i for i in range(len(REM)) if i not in used]

# line-days the Daily report has but the Efficiency report does not (left out, listed in the footer)
ek = {(e[0], e[1], e[3]) for e in E}
missing = sorted([int(k.split('|')[0]), int(k.split('|')[1]), n] for k, v in FB.items() for n, x in v.items()
                 if (int(k.split('|')[0]), int(k.split('|')[1]), n) not in ek and x[1] > 0)
days_by_fac = C.defaultdict(set)
for e in E:
    days_by_fac[e[1]].add(e[0])

out = {
    'fac': [{'id': k, 'code': v, 'name': FACNAME[k]} for k, v in FAC.items()],
    'lines': sorted(lines.values(), key=lambda x: (x['f'], x['flr'], x['n'])),
    'rows': ROWS,
    'rem': REM,
    'cats': [[k, CAT_LABEL[k]] for k in CAT_ORDER + ['other']],
    'days': {FAC[k]: sorted(v) for k, v in days_by_fac.items()},
    'orphanRemarks': len(orphan),
    'fob': {f"{e[0]}|{e[4]}": [fob_of(e), 0, 0] for e in E},
    'cpm': (lambda fc: {f"{e[0]}|{e[4]}": round(fc[0].get(f"{e[0]}|{e[1]}|{e[2]}", fc[1].get(str(e[1]), 0)), 5) for e in E})(floor_cpm()),
    'patched': PATCHED,
    'missingRows': missing,
    **MONTH,
}
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, separators=(',', ':'))

# diagnostics
cc = C.Counter(c for r in REM for c in r[4])
print({k: cc[k] for k in CAT_ORDER + ['other']})
print('orphan', len(orphan))
print('--- other:')
for r in REM:
    if r[4] == ['other']:
        print(r[0], r[1], r[2])
