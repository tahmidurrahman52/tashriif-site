// Order Book report, step 1. Run in the Click ERP tab that shows
// /report/merchandising/team-lead-wise-order-summary-report?fromOpmDate=1-Jan-2025&toOpmDate=<last day of last month>
// (Merchandising > Report > Team Wise Order Summary Rpt. > Generate Report) once every row is on the page.
// Only reads the table that is shown. Returns one text block; build.py picks it up from the saved tool result.
(() => {
  const M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const all = [...document.querySelectorAll('tr')], head = all.find(t => t.cells.length === 17);
  const H = head ? [...head.cells].map(c => c.textContent.trim()) : [];
  if (H[2] !== 'PLACEMENT MONTH' || H[3] !== 'PREFIX' || H[4] !== 'BUYER' || H[9] !== 'ORD QTY' || H[13] !== 'CM' || H[15] !== 'TURN OVER') return 'ERROR columns changed: ' + H.join('|');
  const rows = all.filter(t => t.cells.length === 17 && t !== head && t.cells[0].textContent.trim() !== 'DEALING MERCH').map(t => [...t.cells].map(c => c.textContent.trim()));
  const grand = [...(all[all.length - 1]?.cells || [])].map(c => c.textContent.trim());
  if (grand[0] !== 'Grand Total') return 'ERROR report not fully loaded, rows ' + rows.length;
  const g = {}; let q = 0, f = 0;
  rows.forEach(r => {
    q += +r[9]; f += +r[15];
    if (r[3] === 'EDFL' || r[3] === 'EKLB') return;
    const b = r[4].replace(/\s+/g, ' '), k = '20' + r[2].slice(-2) + '|' + (M.indexOf(r[2].slice(0, 3)) + 1) + '|' + b;
    const a = g[k] = g[k] || [0, 0, 0, 0]; a[0]++; a[1] += +r[9]; a[2] += +r[15]; a[3] += r[13] * r[9];
  });
  const cells = Object.entries(g).map(([k, v]) => { const [y, m, ...b] = k.split('|'); return [+y, +m, b.join('|'), v[0], v[1], Math.round(v[2]), Math.round(v[3])]; });
  const range = new URLSearchParams(location.search);
  const d = { at: new Date().toISOString(), from: range.get('fromOpmDate'), to: range.get('toOpmDate'), lines: rows.length, erpQty: +grand[1], erpFob: +grand[4], sumQty: q, sumFob: f, cells };
  return '@@OB' + btoa(unescape(encodeURIComponent(JSON.stringify(d)))) + '@@E@@' + ' '.repeat(300000) + '.'; // long on purpose: the tool then saves it to a file
})()
