// Makes the GUEST preview of an analysis page (saved next to it as guest.html).
// Run it in a browser tab that shows the REAL page, fully loaded and logged in (javascript_tool / devtools console).
// It builds a static copy of what is on screen with every number replaced by random digits, names scrambled,
// charts redrawn from random values, tables cut to a few rows, all scripts removed, and the data blurred.
// Nothing real is left in the copy. Result: window.__GUEST = {size, parts: [base64 gzip chunks]} — join the
// parts, base64-decode and gunzip to get the HTML. (A guest never receives the real page or data.)
(async () => {
  const R = n => Math.floor(Math.random() * n), AZ = 'abcdefghijklmnopqrstuvwxyz';
  const dig = s => s.replace(/\d/g, () => R(10));
  const scr = s => dig(s).replace(/[a-z]/g, () => AZ[R(26)]).replace(/[A-Z]/g, () => AZ[R(26)].toUpperCase());
  const ROWS = 10;

  // 1) charts: not copied at all (a guest gets a placeholder of the same size, nothing drawn from data)
  const live = [...document.querySelectorAll('canvas')];
  const boxes = live.map(cv => cv.getBoundingClientRect());

  // 2) copy the page and clean the copy
  const doc = document.documentElement.cloneNode(true);
  doc.classList.remove('motion');
  doc.querySelectorAll('canvas').forEach((cv, i) => {
    const ph = document.createElement('div'), r = boxes[i];
    ph.className = 'ts-chart';
    const bars = Array.from({ length: 14 }, (_, k) => `linear-gradient(#8ab8e0,#8ab8e0) ${4 + k * 6.8}% 100%/4.2% ${25 + R(70)}% no-repeat`).join(',');
    ph.style.cssText = `width:${r && r.width ? Math.round(r.width) + 'px' : '100%'};max-width:100%;height:${r && r.height ? Math.round(r.height) + 'px' : '220px'};` +
      `background:${bars};border-bottom:1px solid #dde5ef;opacity:.75`;
    cv.replaceWith(ph);
  });
  doc.querySelectorAll('script,noscript,template,iframe,link[rel=preload],link[rel=modulepreload],#ts-pill').forEach(n => n.remove());
  doc.querySelectorAll('tbody').forEach(tb => [...tb.rows].slice(ROWS).forEach(r => r.remove()));
  doc.querySelectorAll('ul,ol').forEach(l => { if (l.children.length > 25) [...l.children].slice(25).forEach(c => c.remove()); });
  doc.querySelectorAll('option').forEach((o, i) => { o.textContent = scr(o.textContent); o.removeAttribute('value'); });
  doc.querySelectorAll('input,textarea').forEach(n => { n.removeAttribute('value'); if (n.tagName === 'TEXTAREA') n.textContent = ''; });
  doc.querySelectorAll('*').forEach(n => {
    for (const a of [...n.attributes]) {
      const k = a.name;
      if (k.startsWith('on') || k.startsWith('data-') || k === 'title' || k === 'aria-label' && /\d/.test(a.value)) n.removeAttribute(k);
      else if (k === 'href' && /docs\.google|^blob:|^data:/.test(a.value)) n.setAttribute('href', '#');
      else if (k === 'style' && !n.classList.contains('ts-chart') && n.children.length <= 2) {
        // bar widths / heights / flex shares / gradient stops drawn from data: make them random
        let v = a.value.replace(/(--[\w-]+\s*:\s*)([^;]+)/g, (m, p, x) => p + dig(x))
          .replace(/(\d+(\.\d+)?)%/g, (m, x) => +x === 100 || +x === 0 ? m : (12 + R(76)) + '%')
          .replace(/((?:^|;)\s*(?:width|height|flex(?:-grow)?|flex-basis)\s*:\s*)(\d+(\.\d+)?)(px)?/g, (m, p, x, _, u) => p + (parseFloat(x) * (0.4 + 0.9 * Math.random())).toFixed(u ? 0 : 2) + (u || ''));
        n.setAttribute('style', v);
      }
    }
  });
  // inline SVG charts: move bars and points at random, scramble their text
  doc.querySelectorAll('svg').forEach(svg => {
    svg.querySelectorAll('rect').forEach(r => { for (const a of ['width', 'height']) { const v = parseFloat(r.getAttribute(a)); if (v > 0 && /^[\d.]+$/.test(r.getAttribute(a))) r.setAttribute(a, (v * (0.35 + 0.9 * Math.random())).toFixed(1)); } });
    svg.querySelectorAll('path,polyline,polygon').forEach(p => { for (const a of ['d', 'points']) { const v = p.getAttribute(a); if (v && v.length > 40) p.setAttribute(a, v.replace(/\d+(\.\d+)?/g, x => (parseFloat(x) * (0.85 + 0.3 * Math.random())).toFixed(1))); } });
  });

  // 3) text: digits random everywhere in the content; words in table cells / chart text scrambled
  const skip = n => !!n.parentElement.closest('style,head');
  const tw = document.createTreeWalker(doc.querySelector('body') || doc, NodeFilter.SHOW_TEXT);
  const blur = new Set();
  for (let t; (t = tw.nextNode());) {
    if (skip(t) || !t.nodeValue.trim()) continue;
    const el = t.parentElement;
    const inCell = el.closest('td,svg text,li.row,[class*=val],[class*=num]');
    const isHead = el.closest('th,thead,h1,h2,h3,h4,button,label,nav,.nav,footer,summary');
    if (inCell && !isHead) { t.nodeValue = scr(t.nodeValue); blur.add(inCell); }
    else if (/\d|\b[A-Z][A-Z&.\-]{2,}\b/.test(t.nodeValue)) {
      // numbers, and ALL-CAPS words (buyer, factory and style codes) outside headings
      t.nodeValue = isHead ? dig(t.nodeValue) : dig(t.nodeValue).replace(/\b[A-Z][A-Z&.\-]{2,}\b/g, w => scr(w));
      if (!isHead) blur.add(el);
    }
  }
  blur.forEach(e => e.classList.add('ts-b'));

  // 4) guest styling + banner
  const st = document.createElement('style');
  st.textContent = '.ts-b,td,svg,.ts-chart{filter:blur(4.5px);user-select:none}svg,.ts-chart{filter:blur(6px) saturate(.8)}' +
    'a[href^="/analysis/"]{filter:none}' +
    '#ts-guest{position:sticky;top:0;z-index:2147482000;background:#fff7e6;color:#7a4b00;border-bottom:1px solid #f3d9a4;' +
    'font:500 13.5px/1.4 "DM Sans",system-ui,sans-serif;text-align:center;padding:9px 14px}#ts-guest a{color:#0f2744;font-weight:600}';
  doc.querySelector('head').appendChild(st);
  const meta = document.createElement('meta'); meta.name = 'robots'; meta.content = 'noindex,nofollow';
  doc.querySelector('head').appendChild(meta);
  const ban = document.createElement('div');
  ban.id = 'ts-guest';
  ban.innerHTML = 'Guest preview — the layout is real, the numbers and names are not. <a href="/login/">Log in</a> to see the data.';
  const body = doc.querySelector('body');
  body.insertBefore(ban, body.firstChild);

  const html = '<!DOCTYPE html>\n<!-- guest preview: generated by tools/protect/guest_snapshot.js, contains no real data -->\n' + doc.outerHTML;
  const gz = new Uint8Array(await new Response(new Blob([html]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer());
  let s = ''; for (let i = 0; i < gz.length; i += 0x8000) s += String.fromCharCode.apply(null, gz.subarray(i, i + 0x8000));
  const b = btoa(s), parts = [];
  for (let i = 0; i < b.length; i += 60000) parts.push(b.slice(i, i + 60000));
  window.__GUEST = { size: html.length, gz: gz.length, parts };
  return { size: html.length, gz: gz.length, parts: parts.length };
})();
