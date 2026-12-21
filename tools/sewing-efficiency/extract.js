// Runs inside a Click ERP tab (http://202.74.240.105:6308) via javascript_tool. Starts the pull in the background and
// returns at once; poll window.__SE.state until 'done', then window.__SE.download() saves sewing_eff_YYYY-MM_toDD.json.
// Pulls day 1 of the month through YESTERDAY (Asia/Dhaka) for EKL, BC, TEX1, TEX2, EKGL, CAL (EKLB=7, EDFL=8 excluded).
(() => {
  const API = 'http://202.74.240.105:6307/api/production';
  const FACS = [1, 2, 3, 4, 5, 6];
  const now = new Date(Date.now() + 6 * 3600e3);
  const y = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() - 1));
  const Y = y.getUTCFullYear(), M = y.getUTCMonth(), last = y.getUTCDate();
  const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][M];
  const iso = d => `${Y}-${String(M + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
  const dmy = d => `${String(d).padStart(2, '0')}-${MON}-${String(Y).slice(2)}`;
  const S = window.__SE = { state: 'running', done: 0, total: 0, err: [], month: `${Y}-${String(M + 1).padStart(2, '0')}`, lastDay: last,
    raw: { month: `${Y}-${String(M + 1).padStart(2, '0')}`, monthName: y.toLocaleString('en-US', { month: 'long', timeZone: 'UTC' }), mon: MON, year: Y, E: [], H: [], T: [], C: [], F: {}, S: {} } };
  const R = S.raw;
  const jobs = [];
  for (let d = 1; d <= last; d++) {
    jobs.push(['c', d]); jobs.push(['s', d]);
    for (const f of FACS) { jobs.push(['e', d, f]); jobs.push(['h', d, f]); jobs.push(['f', d, f]); }
  }
  S.total = jobs.length;
  const get = async u => { for (let i = 0; i < 3; i++) { try { const r = await fetch(u); if (r.ok) return await r.json(); } catch (e) {} await new Promise(r => setTimeout(r, 1500)); } throw new Error('fail ' + u); };
  const run = async ([k, d, f]) => {
    if (k === 'c') {
      const j = await get(`${API}/reports/sewing/get-sewing-or-finishing-comments?productionDate=${iso(d)}`);
      (j.data || []).forEach(c => R.C.push([d, c.lineId, c.remarks, c.username, c.createdDate]));
    } else if (k === 's') {
      // floor-day machine cost for CPM (same basis as the CPM report: PER_DAY_MC_COST x RUNNINGMC)
      const a = await get(`${API}/GmtSewingReport/SewingSummaryReport?fromDate=${dmy(d)}&toDate=${dmy(d)}&companyIds=1,2,3,4,5,6`);
      const o = {};
      (a || []).forEach(x => { o[x.FACTORYID + '|' + x.FLOORNAME] = [Math.round(+x.AVAILABLEMIN || 0), Math.round((+x.PER_DAY_MC_COST || 0) * (+x.RUNNINGMC || 0))]; });
      if (Object.keys(o).length) R.S[d] = o;
    } else if (k === 'e') {
      const j = await get(`${API}/reports/sewing/sewing-efficiency-date-range?factoryId=${f}&fromDate=${iso(d)}&toDate=${iso(d)}&isDateRange=false`);
      (j.MainData || []).forEach(o => R.E.push([d, f, o.FLOOR_NAME, o.LINENAME, o.LINE_ID, o.PRODUCE_MIN, o.AVG_SMV, o.QTY, +(+o.ACTUAL_HOUR).toFixed(2), o.MP, o.OPERATOR, Math.round(o.AVAIL_MIN), o.TOTAL_TGT_QTY, o.PRODUCE_TARGET, o.LOSS_MIN, Math.round(o.TOTAL_CM)]));
    } else if (k === 'h') {
      const j = await get(`${API}/reports/sewing/sewing-hourly-realtime?factoryId=${f}&date=${iso(d)}`);
      (j.MainData || []).forEach(o => { const h = []; for (let i = 1; i <= 16; i++) h.push(o[i]); while (h.length && !h[h.length - 1]) h.pop();
        R.H.push([d, f, o.LINEID, o.BUYER_NAME, o.STYLENO, o.ITEMTYPE, o.SMVSEWING, o.HOURLYTARGET, o.TARGET, o.TARGETHOUR, o.RUNNING_DAY, (o.FIRST_OUTPUT_DATE || '').slice(0, 10), o.SEWINGREJECT, h, o.FLOOR_NAME, o.LINENAME]); });
      const T = j.Totals || {};
      R.T.push([d, f, T.LineEfficiencyMap || {}, Object.fromEntries(Object.entries(T.LinePresentManPowerMap || {}).map(([a, v]) => [a, [v.OPERATOR, v.HELPER]])), T.WorkingHour || {}]);
    } else {
      const a = await get(`${API}/GmtSewingReport/DailySewingEfficiencyReport?fromDate=${dmy(d)}&toDate=${dmy(d)}&floorIdsString=&companyId=${f}`);
      const by = {};
      (a || []).forEach(x => { const n = x.LINENAME; const b = by[n] = by[n] || [0, 0, 0, 0, 0, 0];
        b[0] += x.TOTALFOB || 0; b[1] += x.SEWINGOUTPUT || 0; b[2] += x.EARNINGMIN || 0; b[3] += x.TOTALCM || 0; b[4] = x.AVAILABLEMIN || b[4]; b[5] = x.TARGET_EARN_MIN || b[5]; });
      if (Object.keys(by).length) R.F[d + '|' + f] = Object.fromEntries(Object.entries(by).map(([n, b]) => [n, b.map(v => Math.round(v))]));
    }
  };
  const worker = async () => { while (jobs.length) { const j = jobs.shift(); try { await run(j); } catch (e) { S.err.push(j.join('/')); } S.done++; } };
  S.download = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(R)], { type: 'application/json' }));
    a.download = `sewing_eff_${S.month}_to${String(last).padStart(2, '0')}.json`; document.body.appendChild(a); a.click(); return a.download; };
  Promise.all([worker(), worker(), worker(), worker(), worker(), worker()]).then(() => {
    S.summary = { days: [...new Set(R.E.map(e => e[0]))].sort((a, b) => a - b), effRows: R.E.length, hourly: R.H.length, remarks: R.C.length, fobDays: Object.keys(R.F).length, costDays: Object.keys(R.S).length, errors: S.err.length };
    S.state = 'done';
  });
  return { started: S.month, through: iso(last), jobs: S.total };
})()
