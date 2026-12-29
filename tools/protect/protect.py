"""Encrypt everything under analysis/ so only logged-in visitors can read it.

Usage: python3 -I tools/protect/protect.py <repo root>          # encrypt, then verify
       python3 -I tools/protect/protect.py <repo root> --quiet  # same, prints nothing unless something is wrong
       python3 -I tools/protect/protect.py <repo root> --check  # verify only (exit 1 if anything is still plain)

Run it after any build script and BEFORE `git add -A analysis`:
  * analysis/**/index.html (a real page)  ->  index.enc (encrypted)  +  index.html (small login "shell")
  * analysis/**/*.json (data)             ->  encrypted in place (same file name, starts with b"TSE1")
  * kept as they are: guest.html / guest-*.json (guest copy: real figures, fictional names), months.json (just the month list),
    and pages that are already shells.
Only the public key is needed, so this runs in any scheduled build without a password.
"""
import html, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SHELL_MARK = '<!--ts-gate-shell-->'
PLAIN_OK = {'months.json', 'guest-data.json', 'guest-feed.json'}


def shell(title):  # the title stays generic: guests see it while the page opens
    return f'''<!DOCTYPE html>{SHELL_MARK}
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex,nofollow"><title>My Analysis</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#f5f7fa;font:14px system-ui,sans-serif;color:#4a6080}}
.sp{{width:28px;height:28px;border:3px solid #d0e4f5;border-top-color:#1a3a5c;border-radius:50%;animation:r .8s linear infinite;margin:0 auto 12px}}@keyframes r{{to{{transform:rotate(360deg)}}}}</style>
</head><body><div><div class="sp"></div>Opening…</div>
<noscript>This page needs JavaScript.</noscript>
<script src="/assets/gate.js"></script></body></html>
'''


def plain_files(root):
    out = []
    for d, _, fs in os.walk(os.path.join(root, 'analysis')):
        for f in fs:
            p = os.path.join(d, f)
            if f == 'index.html' and SHELL_MARK not in open(p, encoding='utf-8', errors='ignore').read(200):
                out.append(p)
            elif f.endswith('.json') and f not in PLAIN_OK and open(p, 'rb').read(4) != b'TSE1':
                out.append(p)
    return sorted(out)


QUIET = '--quiet' in sys.argv


def run(root):
    """Called by the build scripts (tools/tna, tools/cpm) right after they write their data file."""
    global QUIET
    QUIET = True
    sys.argv = [sys.argv[0], root, '--quiet']
    main()


def main():
    root = sys.argv[1]
    if '--check' not in sys.argv:
        import common as C
        for p in plain_files(root):
            data = open(p, 'rb').read()
            if p.endswith('index.html'):
                m = re.search(rb'<title>(.*?)</title>', data, re.S)
                title = html.unescape(m.group(1).decode('utf-8', 'ignore').strip()) if m else 'Tahmidur Rahman'
                open(p[:-4] + 'enc', 'wb').write(C.encrypt_bytes(data))
                open(p, 'w', encoding='utf-8').write(shell(title))
            else:
                open(p, 'wb').write(C.encrypt_bytes(data))
            if not QUIET:
                print('encrypted', os.path.relpath(p, root))
    left = plain_files(root)
    if left:
        print('STILL PLAIN:', *[os.path.relpath(p, root) for p in left], sep='\n  ', file=sys.stderr)
        sys.exit(1)
    if not QUIET:
        print('ok: analysis/ is fully protected')


if __name__ == '__main__':
    main()
