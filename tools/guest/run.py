"""Guest view refresh, step 2. Usage: python3 -I tools/guest/run.py <repo root> <folder with the saved tool results>

Finds the newest complete set of window.__G.parts, renames everything with the private state (tools/guest/state.enc:
renaming script, checker and name list, encrypted with the site key, so only a logged-in visitor can read it),
checks that no real name is left, then replaces the guest files under analysis/ and saves the updated state.
Changes nothing in the repo if any step fails. Never commit the unpacked work folder.
"""
import base64, glob, gzip, json, os, re, shutil, subprocess, sys, tempfile
root, res = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.path.insert(0, os.path.join(root, 'tools', 'protect'))
import common as C
sets = {}
for f in glob.glob(res + '/**/*', recursive=True):
    if os.path.isfile(f):
        for i, n, t, b in re.findall(r'@@G(\d+)/(\d+)/(\d+)@@([A-Za-z0-9+/=]+)@@E@@', open(f, errors='ignore').read()):
            sets.setdefault((int(t), int(n)), {})[int(i)] = b
full = [k for k, v in sets.items() if len(v) == k[1]]
if not full:
    sys.exit('no complete pull found: read every window.__G.parts[i]')
p = sets[max(full)]
d = json.loads(gzip.decompress(base64.b64decode(''.join(p[i] for i in range(len(p))))))
work = tempfile.mkdtemp()
for k, v in d['files'].items():
    q = os.path.join(work, 'src', k.replace('index.enc', 'index.html')); os.makedirs(os.path.dirname(q), exist_ok=True)
    open(q, 'w').write(v)
json.dump(d['cap'], open(work + '/cap.json', 'w'))
for k, v in d['state'].items():
    open(os.path.join(work, os.path.basename(k)), 'w').write(v)
for cmd in (['anon.py', 'out'], ['leak.py', 'out']):
    if subprocess.run([sys.executable, '-I', *cmd], cwd=work).returncode:
        sys.exit('STOPPED at ' + cmd[0] + ': guest files not changed')
shutil.copytree(work + '/out', root + '/analysis', dirs_exist_ok=True)
state = {k: open(os.path.join(work, k)).read() for k in ('anon.py', 'leak.py', 'map.json')}
open(root + '/tools/guest/state.enc', 'wb').write(C.encrypt_bytes(json.dumps(state).encode()))
t = json.loads(d['files']['tna/data.json']); c = json.loads(d['files']['cpm/data.json'])
shutil.rmtree(work)
print(json.dumps({'ok': True, 'tna': t['asOf'], 'cpm': c['asOf'], 'sewingDaily': max(r['c'][0]['v'] for r in d['cap']['daily']['rows'] if r['c'][0]), 'months': sorted(re.findall(r'\d{4}-\d\d(?=/)', ' '.join(d['files'])))}))
