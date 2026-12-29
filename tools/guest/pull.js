// Guest view refresh, step 1. Run in a LOGGED-IN tab of https://tashriif.com/analysis/ with javascript_tool.
// Collects the current pages and data (plus the renaming state, readable only after login) into window.__G.parts.
// Poll window.__G.status until "done" or "error".
(() => {
  const G = window.__G = { status: 'running', parts: [] };
  const SID = '1Eajr_T9xzLP8n7hQN8tdPh_hH2j2QxWMEpe_8ICH33o';
  const ub = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), td = new TextDecoder();
  const pipe = async (b, s) => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(s)).arrayBuffer());
  (async () => {
    const k64 = sessionStorage.getItem('tsK') || localStorage.getItem('tsK');
    if (!k64) throw new Error('not logged in to tashriif.com');
    const key = await crypto.subtle.importKey('pkcs8', ub(k64), { name: 'RSA-OAEP', hash: 'SHA-256' }, false, ['decrypt']);
    const get = p => new Promise((ok, no) => { const q = new XMLHttpRequest(); q.open('GET', p + '?z=' + Date.now()); q.responseType = 'arraybuffer'; q.onload = () => q.status === 200 ? ok(new Uint8Array(q.response)) : no(new Error(q.status + ' ' + p)); q.onerror = () => no(new Error('net ' + p)); q.send(); });
    const text = async p => { const u = await get(p); if (td.decode(u.subarray(0, 4)) !== 'TSE1') return td.decode(u);
      const n = (u[4] << 8) | u[5], raw = await crypto.subtle.decrypt({ name: 'RSA-OAEP' }, key, u.subarray(6, 6 + n));
      const a = await crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['decrypt']);
      return td.decode(await pipe(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: u.subarray(6 + n, 18 + n) }, a, u.subarray(18 + n)), new DecompressionStream('gzip'))); };
    const files = {}, A = '/analysis/', months = JSON.parse(await text(A + 'sewing-efficiency/months.json'));
    for (const f of ['index.enc', 'hub.json', 'cpm/index.enc', 'cpm/data.json', 'orders/index.enc', 'orders/data.json', 'rental-discrepancy/index.enc', 'rental-machines/index.enc', 'sewing-daily/index.enc', 'sewing-efficiency/months.json', 'sewing-review/index.enc', 'sewing/index.enc', 'tna/index.enc', 'tna/data.json', ...months.map(m => `sewing-efficiency/${m}/index.enc`)]) files[f] = await text(A + f);
    const jp = (gid, h) => new Promise((ok, no) => { const cb = '__g' + gid, s = document.createElement('script'); window[cb] = d => ok(d.table); s.onerror = () => no(new Error('sheet ' + gid)); s.src = `https://docs.google.com/spreadsheets/d/${SID}/gviz/tq?tqx=out:json;responseHandler:${cb}&headers=${h}&gid=${gid}&t=${Date.now()}`; document.head.appendChild(s); });
    const cap = { feed: await jp(777, 0), daily: await jp(779, 1), date: new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) };
    const f = document.createElement('iframe'); f.style.cssText = 'position:fixed;left:-3000px;width:1400px;height:900px'; f.src = '/analysis/sewing-review/'; document.body.appendChild(f);
    for (let i = 0; i < 40 && !cap.review; i++) { await new Promise(r => setTimeout(r, 2500)); try { if (/^✓/.test(f.contentDocument.getElementById('syncMsg').textContent)) cap.review = f.contentWindow.eval('JSON.parse(JSON.stringify(DATA))'); } catch (e) {} }
    f.remove(); if (!cap.review) throw new Error('sewing-review did not sync with the sheet');
    const state = JSON.parse(await text('/tools/guest/state.enc'));
    const z = await pipe(JSON.stringify({ files, cap, state }), new CompressionStream('gzip'));
    let s = ''; for (let i = 0; i < z.length; i += 32768) s += String.fromCharCode.apply(null, z.subarray(i, i + 32768));
    const b = btoa(s), N = 500000, n = Math.ceil(b.length / N);
    for (let i = 0; i < n; i++) G.parts.push(`@@G${i}/${n}/${G.id = G.id || Date.now()}@@${b.slice(i * N, i * N + N)}@@E@@` + ' '.repeat(120000) + '.');
    G.status = 'done';
  })().catch(e => { G.status = 'error'; G.error = String(e.message || e); });
  return 'started';
})()
