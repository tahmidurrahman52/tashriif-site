// Runs inside a Click ERP tab (http://202.74.240.105:6308) via javascript_tool.
// Pulls the Sewing Summary (floor rows) for EKL, BC, TEX1, TEX2, EKGL, CAL from 1 Jun 2026 (start of the report)
// up to yesterday — the whole history every day, because data.json is published encrypted and the build cannot
// read the old file back, sums floors per factory per day, and saves cpm_click_YYYY-MM-DD.json to Downloads.
// Start it, then poll window.__CPM until status is "done" or "error".
(() => {
  window.__CPM = { status: 'running', started: Date.now() };
  const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const fmt = d => String(d.getDate()).padStart(2,'0') + '-' + MON[d.getMonth()] + '-' + String(d.getFullYear()).slice(2);
  const iso = d => d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
  let tok = null;
  for (const k of Object.keys(localStorage)) { const m = (localStorage.getItem(k)||'').match(/eyJ[\w-]+\.[\w-]+\.[\w-]+/); if (m) { tok = m[0]; break; } }
  const now = new Date(); const y = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
  const start = new Date(2026, 5, 1);
  const chunks = [];
  for (let s = new Date(start); s <= y; s = new Date(s.getFullYear(), s.getMonth() + 1, 1)) {
    const e = new Date(s.getFullYear(), s.getMonth() + 1, 0); chunks.push([s, e > y ? y : e]);
  }
  (async () => {
    try {
      if (!tok) throw new Error('no ERP token in this tab (log in to Click ERP first)');
      const agg = {}, cost = {};
      for (const [s, e] of chunks) {
        const r = await fetch(`http://202.74.240.105:6307/api/production/GmtSewingReport/SewingSummaryReport?fromDate=${fmt(s)}&toDate=${fmt(e)}&companyIds=1,2,3,4,5,6`, { headers: { Authorization: 'Bearer ' + tok } });
        if (!r.ok) throw new Error('HTTP ' + r.status + ' for ' + fmt(s));
        for (const x of await r.json()) {
          const d = x.SEWINGDATE.slice(0, 10), k = x.FACTORYID + '|' + d;
          const a = agg[k] = agg[k] || [x.FACTORYID, d, 0, 0, 0, 0, 0, 0];
          a[2] += +x.AVAILABLEMIN || 0; a[3] += +x.EARNINGMIN || 0; a[4] += +x.TARGET_EARN_MIN || 0;
          a[5] += +x.TARGET_AVAILABLEMIN || 0; a[6] += +x.TOTALCM || 0; a[7] += (+x.PER_DAY_MC_COST || 0) * (+x.RUNNINGMC || 0);
          cost[x.COMPANY_PREFIX + '|' + d.slice(0, 7)] = [x.MONTHLY_OVERHEAD_COST, x.PER_DAY_MC_COST];
        }
      }
      const rows = Object.values(agg).map(a => [a[0], a[1], ...a.slice(2).map(v => Math.round(v))]).sort((p, q) => p[1] < q[1] ? -1 : p[1] > q[1] ? 1 : p[0] - q[0]);
      const pad = n => String(n).padStart(2, '0');
      const out = { pulledAt: iso(now) + ' ' + pad(now.getHours()) + ':' + pad(now.getMinutes()), from: iso(start), to: iso(y), cols: ['factoryId','date','availMin','earnMin','targetEarnMin','targetAvailMin','cmUSD','costUSD'], rows, cost };
      const name = 'cpm_click_' + iso(now) + '.json';
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(out)], { type: 'application/json' })); a.download = name;
      document.body.appendChild(a); a.click(); a.remove();
      window.__CPM = { status: 'done', file: name, rows: rows.length, from: out.from, to: out.to };
    } catch (err) { window.__CPM = { status: 'error', error: String(err && err.message || err) }; }
  })();
  return 'started';
})();
