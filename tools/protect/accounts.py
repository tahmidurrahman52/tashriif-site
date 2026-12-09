"""Manage login accounts for /analysis/ (stored in assets/auth.json).

  python3 tools/protect/accounts.py init  NEW_USER NEW_PASSWORD        # one time: makes the site key pair
  python3 tools/protect/accounts.py add   USER PASSWORD NEW_USER NEW_PASSWORD   # needs an existing login
  python3 tools/protect/accounts.py passwd USER PASSWORD NEW_PASSWORD   # change own password (drops other accounts)

Every account unlocks the same site key, so all of them see the same data.
"""
import json, os, sys
from cryptography.hazmat.primitives import serialization
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
cmd, args = sys.argv[1], sys.argv[2:]
path = C.auth_path(ROOT)

def save(accounts):
    json.dump({'v': 1, 'accounts': accounts}, open(path, 'w'), indent=1)

if cmd == 'init':
    if os.path.exists(path) or os.path.exists(C.PUB):
        raise SystemExit('already initialised (auth.json / public.pem exist)')
    priv = C.new_keypair()
    open(C.PUB, 'wb').write(priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    save([C.wrap_private(priv, args[0], args[1])])
elif cmd == 'add':
    priv = C.unwrap_private(ROOT, args[0], args[1])
    acc = json.load(open(path))['accounts'] + [C.wrap_private(priv, args[2], args[3])]
    save(acc)
elif cmd == 'passwd':
    priv = C.unwrap_private(ROOT, args[0], args[1])
    save([C.wrap_private(priv, args[0], args[2])])
else:
    raise SystemExit(__doc__)
print('ok:', cmd, '-', len(json.load(open(path))['accounts']), 'account(s)')
