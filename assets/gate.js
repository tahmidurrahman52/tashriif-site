/* tashriif.com — login gate for /analysis/.
   Every page under /analysis/ is stored encrypted (index.enc; data .json files encrypted in place); its index.html is a small shell that
   loads this file. Logged in  → decrypt the page and its data in the browser and show it.
                    Guest      → show guest.html (saved copy: real figures, fictional names).
                    Neither    → go to /login/.
   The site's private key is kept in assets/auth.json, encrypted per account with PBKDF2(user id + password).
   The login page loads this file with data-role="login" and uses window.TSAuth. */
(function () {
  'use strict';
  var me = document.currentScript;
  var KEY = 'tsK', USER = 'tsU', GUEST = 'tsG';
  var enc = new TextEncoder(), dec = new TextDecoder();
  var S = window.crypto && window.crypto.subtle;

  function get(k) { try { return sessionStorage.getItem(k) || localStorage.getItem(k); } catch (e) { return null; } }
  function clearAll() { try { [KEY, USER, GUEST].forEach(function (k) { sessionStorage.removeItem(k); localStorage.removeItem(k); }); } catch (e) {} }
  function b64(u8) { var s = ''; for (var i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); }
  function ub64(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }

  var privP = null;
  function privateKey() {
    if (!privP) {
      var k = get(KEY);
      if (!k) return Promise.reject(new Error('no key'));
      privP = S.importKey('pkcs8', ub64(k), { name: 'RSA-OAEP', hash: 'SHA-256' }, false, ['decrypt']);
    }
    return privP;
  }

  async function gunzip(u8) {
    var ds = new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip')));
    return new Uint8Array(await ds.arrayBuffer());
  }

  async function openBlob(buf) {
    var u = new Uint8Array(buf);
    if (dec.decode(u.subarray(0, 4)) !== 'TSE1') throw new Error('bad file');
    var n = (u[4] << 8) | u[5];
    var wk = u.subarray(6, 6 + n), iv = u.subarray(6 + n, 18 + n), ct = u.subarray(18 + n);
    var raw = await S.decrypt({ name: 'RSA-OAEP' }, await privateKey(), wk);
    var aes = await S.importKey('raw', raw, 'AES-GCM', false, ['decrypt']);
    return gunzip(new Uint8Array(await S.decrypt({ name: 'AES-GCM', iv: iv }, aes, ct)));
  }

  var nativeFetch = window.fetch.bind(window);
  async function fetchEnc(path) {
    var r = await nativeFetch(path, { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + path);
    return openBlob(await r.arrayBuffer());
  }

  // Data files (analysis/**/x.json) are published encrypted under their own name; pages keep calling fetch('data.json').
  function installFetchShim() {
    window.fetch = function (input, init) {
      try {
        var u = new URL(typeof input === 'string' ? input : input.url, location.href);
        if (u.origin === location.origin && /^\/analysis\/.+\.json$/.test(u.pathname)) {
          return nativeFetch(input, init).then(async function (r) {
            if (!r.ok) return r;
            var buf = new Uint8Array(await r.arrayBuffer());
            var body = dec.decode(buf.subarray(0, 4)) === 'TSE1' ? await openBlob(buf) : buf;
            return new Response(body, { status: 200, headers: { 'Content-Type': 'application/json' } });
          });
        }
      } catch (e) {}
      return nativeFetch(input, init);
    };
  }

  function dir() { var p = location.pathname; return p.endsWith('/') ? p : p.replace(/[^/]*$/, ''); }

  function render(htmlText, mode) {
    document.open();
    document.write(htmlText);
    document.close();
    var add = function () { pill(mode); };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
  }

  function pill(mode) {
    if (!document.body || document.getElementById('ts-pill')) return;
    var st = document.createElement('style');
    st.textContent = '#ts-pill{position:fixed;left:14px;bottom:14px;z-index:2147483000;display:flex;align-items:center;gap:10px;' +
      'background:#0f2744;color:#e8f0f8;font:500 12.5px/1.2 "DM Sans",system-ui,sans-serif;padding:8px 8px 8px 14px;border-radius:999px;' +
      'box-shadow:0 6px 24px rgba(15,39,68,.28)}#ts-pill b{font-weight:600;color:#fff}#ts-pill .d{width:8px;height:8px;border-radius:50%;background:#34c27a}' +
      '#ts-pill.g .d{background:#f0b44c}#ts-pill a{color:#0f2744;background:#e8f0f8;text-decoration:none;border-radius:999px;padding:5px 11px;font-weight:600;cursor:pointer}' +
      '#ts-pill a:hover{background:#fff}@media print{#ts-pill{display:none}}';
    document.head.appendChild(st);
    var d = document.createElement('div');
    d.id = 'ts-pill';
    if (mode === 'guest') {
      d.className = 'g';
      d.innerHTML = '<span class="d"></span><span><b>Guest view</b> · names changed</span><a id="ts-act">Log in</a>';
    } else {
      var u = (get(USER) || '').replace(/[<>&"]/g, '');
      d.innerHTML = '<span class="d"></span><span>Signed in' + (u ? ' as <b>' + u + '</b>' : '') + '</span><a id="ts-act">Log out</a>';
    }
    document.body.appendChild(d);
    document.getElementById('ts-act').onclick = function () {
      clearAll();
      location.href = mode === 'guest' ? '/login/?next=' + encodeURIComponent(location.pathname + location.search + location.hash) : '/';
    };
  }

  function toLogin(reason) {
    location.replace('/login/?next=' + encodeURIComponent(location.pathname + location.search + location.hash) + (reason ? '&r=' + reason : ''));
  }

  var GUEST_FALLBACK = '<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Guest preview</title>' +
    '<style>body{margin:0;font:15px system-ui,sans-serif;background:#f5f7fa;color:#1e2a3a;display:grid;place-items:center;min-height:100vh;text-align:center;padding:20px}' +
    'a{color:#1a3a5c}</style></head><body><div><h2>Guest preview is not ready for this page yet</h2><p>Log in to see this analysis, or go back to <a href="/analysis/">My Analysis</a>.</p></div></body></html>';

  async function gate() {
    if (get(KEY)) {
      try {
        var page = await fetchEnc(dir() + 'index.enc');
        installFetchShim();
        render(dec.decode(page), 'user');
      } catch (e) {
        if (/HTTP 404/.test(e.message)) { document.body.innerHTML = '<p style="padding:30px;font-family:system-ui">Page not found. <a href="/analysis/">Back to My Analysis</a></p>'; return; }
        clearAll(); toLogin('expired');
      }
      return;
    }
    if (get(GUEST) === '1') {
      var r = await nativeFetch(dir() + 'guest.html', { cache: 'no-cache' });
      render(r.ok ? await r.text() : GUEST_FALLBACK, 'guest');
      return;
    }
    toLogin();
  }

  // ---- used by /login/
  async function login(user, password, remember) {
    var r = await nativeFetch('/assets/auth.json', { cache: 'no-store' });
    var accounts = (await r.json()).accounts;
    var base = await S.importKey('raw', enc.encode(String(user).trim().toLowerCase() + '\n' + password), 'PBKDF2', false, ['deriveKey']);
    for (var i = 0; i < accounts.length; i++) {
      var a = accounts[i];
      try {
        var kek = await S.deriveKey({ name: 'PBKDF2', salt: ub64(a.salt), iterations: a.iter, hash: 'SHA-256' }, base,
          { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
        var der = new Uint8Array(await S.decrypt({ name: 'AES-GCM', iv: ub64(a.iv) }, kek, ub64(a.key)));
        await S.importKey('pkcs8', der, { name: 'RSA-OAEP', hash: 'SHA-256' }, false, ['decrypt']);
        clearAll();
        var st = remember ? localStorage : sessionStorage;
        st.setItem(KEY, b64(der));
        st.setItem(USER, String(user).trim());
        return true;
      } catch (e) { /* not this account */ }
    }
    return false;
  }
  function guest() { clearAll(); sessionStorage.setItem(GUEST, '1'); }
  function status() { return get(KEY) ? 'user' : get(GUEST) === '1' ? 'guest' : 'none'; }

  window.TSAuth = { login: login, guest: guest, logout: clearAll, status: status, user: function () { return get(USER); } };
  if (!(me && me.dataset.role === 'login')) {
    if (!S || !window.DecompressionStream) { document.body.innerHTML = '<p style="padding:30px;font-family:system-ui">Please open this page in an up-to-date browser (Chrome, Edge, Safari or Firefox).</p>'; return; }
    gate();
  }
})();
