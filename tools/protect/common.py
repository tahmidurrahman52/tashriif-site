"""Shared crypto for the protected /analysis/ section of tashriif.com.

Scheme (works on a static host, no server):
  * One RSA-3072 key pair for the site. The PUBLIC key (tools/protect/public.pem) is in the repo, so any
    build can encrypt without knowing a password.
  * The PRIVATE key is stored only encrypted, in assets/auth.json: once per login account, wrapped with
    AES-256-GCM under PBKDF2-SHA256(user id + password). Logging in on /login/ unwraps it in the browser.
  * Each protected file is gzip-compressed, then encrypted with a fresh AES-256-GCM key; that key is wrapped
    with RSA-OAEP-SHA256. Layout: b"TSE1" | u16 len(wrapped key) | wrapped key | 12-byte iv | ciphertext.
"""
import base64, gzip, json, os, struct, subprocess, sys
try:
    import cryptography  # noqa: F401
except ImportError:  # fresh build machine: install it once
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', 'cryptography'], check=True)
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

HERE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(HERE, 'public.pem')
MAGIC = b'TSE1'
ITER = 310000
OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
b64 = lambda b: base64.b64encode(b).decode()
ub64 = base64.b64decode


def auth_path(root):
    return os.path.join(root, 'assets', 'auth.json')


def public_key():
    return serialization.load_pem_public_key(open(PUB, 'rb').read())


def encrypt_bytes(data: bytes) -> bytes:
    key, iv = AESGCM.generate_key(256), os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(data, 9, mtime=0), None)
    wk = public_key().encrypt(key, OAEP)
    return MAGIC + struct.pack('>H', len(wk)) + wk + iv + ct


def decrypt_bytes(blob: bytes, priv) -> bytes:
    assert blob[:4] == MAGIC, 'not an encrypted file'
    n = struct.unpack('>H', blob[4:6])[0]
    wk, iv, ct = blob[6:6 + n], blob[6 + n:18 + n], blob[18 + n:]
    return gzip.decompress(AESGCM(priv.decrypt(wk, OAEP)).decrypt(iv, ct, None))


def _kek(user, password, salt, it):
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=it)
    return kdf.derive((user.strip().lower() + '\n' + password).encode())


def wrap_private(priv, user, password):
    der = priv.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_kek(user, password, salt, ITER)).encrypt(iv, der, None)
    return {'salt': b64(salt), 'iter': ITER, 'iv': b64(iv), 'key': b64(ct)}


def unwrap_private(root, user, password):
    for a in json.load(open(auth_path(root)))['accounts']:
        try:
            der = AESGCM(_kek(user, password, ub64(a['salt']), a['iter'])).decrypt(ub64(a['iv']), ub64(a['key']), None)
            return serialization.load_der_private_key(der, None)
        except Exception:
            continue
    raise SystemExit('wrong user id or password')


def new_keypair():
    return rsa.generate_private_key(public_exponent=65537, key_size=3072)
