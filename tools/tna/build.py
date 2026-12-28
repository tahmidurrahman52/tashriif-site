"""Build analysis/tna/data.json from a Click ERP TNA pull.

Usage: python3 tools/tna/build.py <tna_click_YYYY-MM-DD.json> <repo root>

Input (made in the ERP tab by the daily scheduled task):
  pulledAt  "YYYY-MM-DD HH:MM" (Asia/Dhaka)
  style     {PONO: style no.} from the same report (FilterPoStyleStrPluck)
  jobs      [{j, u, b, po, q, sd, opm, T: {task name: [plan "DD-MON-YY", actual "DD-MON-YY" or ""]}}]
            from /api/production/reports/tna/tna-achievement-taskwise-detail (latest TNA date, actual date,
            applicable tasks only)
  tl        [[TEAM_LEAD, PONO, STYLENO, COMPANY_PREFIX, BUYER, QTY]] from MerchReport/TeamLeadWiseOrderSummaryReport

Output: compact rows the dashboard turns into Pass / Fail / Fail & still pending / In hand (status is judged
against the pull date, the same way the old Google Sheet did).
"""
import json, re, sys, collections as C
from datetime import date

src, root = sys.argv[1], sys.argv[2]
d = json.load(open(src))
asof = date.fromisoformat(d['pulledAt'][:10])

# The 26 tasks Tahmid tracks, in TNA sequence, with the department responsible (same as the old sheet).
TASKS = [
    ("Fabrics Booking Release", "Merchandising"),
    ("PP Sample Booking Rcv", "Merchandising"),
    ("LC Opening (Imported Fabric)", "Commercial"),
    ("Acc Booking", "Merchandising"),
    ("Yarn Rcv Start", "Yarn Procurement"),
    ("Yarn Rcv End", "Yarn Procurement"),
    ("Lab Submission", "Dyeing (Lab Submission)"),
    ("Lab dip Approval", "Merchandising"),
    ("Grey Receive Start", "Knitting"),
    ("Grey Receive End", "Knitting"),
    ("PP Fabrics Rcv", "Dyeing (PP Fabric)"),
    ("PP Sample Send", "Merchandising"),
    ("Fin Fabric Delivery Start (Local)", "Dyeing (Finish Fabric)"),
    ("Fin Fabric Delivery End (Local)", "Dyeing (Finish Fabric)"),
    ("Imported Fabrics Recieve", "Merchandising"),
    ("Sewing Acc. Inhouse", "Merchandising"),
    ("Finishing Acc. Inhouse", "Merchandising"),
    ("PP Sample & Production File", "Merchandising"),
    ("PP Meeting", "PPC"),
    ("PCD", "PPC"),
    ("Print/Emb. Start", "PPC"),
    ("Print/Emb. End", "PPC"),
    ("Sewing Start", "PPC"),
    ("Sewing End", "PPC"),
    ("Final Inspection", "QA Department"),
    ("Ex-Factory Date", "Commercial"),
]
TIX = {t: i for i, (t, _) in enumerate(TASKS)}
DEPTS = sorted({x for _, x in TASKS})
START = date(2026, 1, 1)          # first Ex-Factory month on the dashboard (Jan-26, Tahmid 28 Dec 2026; was May-26)
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
EPOCH = date(1970, 1, 1)


def pdate(s):
    m = re.match(r"^(\d{1,2})-([A-Za-z]{3})-(\d{2,4})$", (s or "").strip())
    if not m:
        return None
    y = int(m[3]); y = y + 2000 if y < 100 else y
    return date(y, MON[m[2].upper()], int(m[1]))


# ---- MM team leader per job: Tahmid's buyer → MM concern list (Dec 2026; Ruhul Amin's buyers moved 6 Dec). Buyers not on it show "Unassigned"
# and are listed in the build summary so he can assign them.
TL_BY_BUYER = {
    "Mr. Alamgir Hossain": ["GIANT TIGER", "POLY CONCEPT", "BABYSHOP", "LC WAIKIKI"],
    "Mr. Shahidul": ["ORIGINAL MARINES", "VELILLA", "JEANS FRITZ", "ROSSINI"],
    "Mr. Alamgir Sarwar": ["BRANDS FOR LESS", "FRUIT OF THE LOOM", "MAX", "MAX INDIA", "SERGENT MAJOR", "GENTLE PARK"],
    "Mr. Emdad": ["MARUHISHA", "NEXT BUSINESS", "TOYOSHIMA & CO.,LTD", "YAGI AND CO. LTD."],
    "Mr. Palash Mia": ["BEN SHERMAN", "FALK & ROSE", "HENDERSON", "LOGICA", "ROKWEAR", "SLAZENGER",
                       "SPORT VISION (SLAZENGER)", "SPRING FIELD", "AYESHA MODE", "DONNAY", "OBU", "TORAY", "BETA",
                       "ZUIKI", "PEPCO", "CANDIDA", "MANTIS", "SUN CITY", "NORMA", "LIDL",
                       "LPP", "NEW YORKER", "SALLING GROUP"],
    "Mr. Rafikul Islam": ["AEROPOSTALE", "FUN TEX", "GYM KING", "JD SPORTS", "MALU N.V", "MERCHANTEX", "PANKONIN",
                          "REEBOK", "TEAMTEX", "SONNETI", "TAKKO"],
    "Mr. Rubel Ahmed": ["BARCA", "NKD", "NKD [SPORTS]", "STYLORIUM", "LI N FUNG [TEAM A]", "HANG TEN", "DVC-BD",
                        "WEATHERPROOF", "DICKIES", "DREUSS WORLDWIDE", "FALABELLA", "HELLO KITTY", "RENNER",
                        "SVANTEX", "ATLANTIC", "OXER", "TOTTUS"],
    "Mr. Shozib Ahmed": ["COPPEL", "OVS", "PIAZZA ITALIA", "RAYONTEX", "SMYK", "BENETTON", "CROSSLINE", "ACOOLA",
                         "ORIGINAL MARINES [OVS]"],
}
BK = lambda s: re.sub(r"[^A-Z0-9\[\]&]+", " ", str(s or "").upper()).strip()
TL_OF = {BK(b): tl for tl, bs in TL_BY_BUYER.items() for b in bs}
how, unassigned = C.Counter(), C.Counter()


def team_leader(j):
    tl = TL_OF.get(BK(j['b']))
    if tl:
        how['buyer'] += 1
        return tl
    how['none'] += 1
    unassigned[j['b']] += 1
    return "Unassigned"


def blank_tna(s):
    # ERP shows an empty TNA date as 01-JAN-70 (1970 placeholder). Tahmid's rule: take the actual date as the TNA
    # date (so the task counts as on time); if there is no actual date either, leave the task out.
    return bool(re.match(r"^\d{1,2}-[A-Za-z]{3}-(19)?70$", (s or "").strip()))


fixed = []
# style no. per job: the report's PO → style list (FilterPoStyleStrPluck), PO by PO for combined POs
SN = lambda x: re.sub(r"[.\s]+$", "", str(x or "").upper()).strip()
STYLE = {SN(k): v for k, v in (d.get('style') or {}).items()}


def style_of(po):
    if SN(po) in STYLE:
        return STYLE[SN(po)]
    out = []
    for t in re.split(r",\s*", str(po or "")):
        v = STYLE.get(SN(t))
        if v and v not in out:
            out.append(v)
    return ", ".join(out)


jobs, rows = [], []
for j in d['jobs']:
    T = []
    for t, (p, a) in j['T'].items():
        if t not in TIX:
            continue
        if blank_tna(p):
            if not pdate(a):
                continue
            fixed.append(f"{j['j']} {t}")
            p = a
        T.append((TIX[t], pdate(p), pdate(a)))
    # START is judged per JOB by its Ex-Factory TNA date (Tahmid, 13 Dec 2026): a job shipping from START (Jan-26) on keeps
    # all its tasks, even ones dated before START (e.g. an early Fabric Booking), so a shipment month shows the same
    # number of Fabric Booking and Ex-Factory tasks. Jobs without an Ex-Factory task fall back to the per-task rule.
    T = [x for x in T if x[1]]
    exf = next((p for ti, p, _ in T if ti == TIX["Ex-Factory Date"]), None)
    T = ([] if exf < START else T) if exf else [x for x in T if x[1] >= START]
    if not T:
        continue
    ji = len(jobs)
    jobs.append([j['j'], j['u'], j['b'], j['po'], team_leader(j), j.get('opm', ''),
                 style_of(j['po']), j.get('sd', ''), j.get('q') or 0])
    for ti, p, a in T:
        rows.append([ji, ti, (p - EPOCH).days, (a - EPOCH).days if a else None])

out = {"asOf": asof.isoformat(), "pulledAt": d['pulledAt'], "source": "Click ERP · TNA Achievement Report",
       "tasks": [t for t, _ in TASKS], "taskDept": [x for _, x in TASKS], "jobs": jobs, "rows": rows}
path = f"{root}/analysis/tna/data.json"
json.dump(out, open(path, "w"), separators=(",", ":"))

st = C.Counter()
asd = (asof - EPOCH).days
for _, _, p, a in rows:
    st['P' if a is not None and a <= p else 'F' if a is not None else 'O' if p < asd else 'H'] += 1
due = st['P'] + st['F'] + st['O']
# Publish the data encrypted (see tools/protect): data.json is rewritten in place, readable only after login.
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), '..', 'protect'))
import protect; protect.run(root)
print(json.dumps({"asOf": out['asOf'], "jobs": len(jobs), "rows": len(rows), "pass": st['P'], "fail": st['F'],
                  "stillPending": st['O'], "inHand": st['H'], "otp": round(st['P'] / due * 100, 1) if due else None,
                  "teamLeaders": dict(C.Counter(j[4] for j in jobs).most_common()), "tlMatch": dict(how), "unassignedBuyers": dict(unassigned),
                  "blankTnaUsedActual": fixed,
                  "oddYears": sorted({f"{jobs[r[0]][0]} {(EPOCH + __import__('datetime').timedelta(r[2])).isoformat()}"
                                      for r in rows if abs((EPOCH + __import__('datetime').timedelta(r[2])).year - asof.year) > 1})}))
