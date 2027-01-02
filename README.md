# tashriif.com

Static site for Tahmidur Rahman — CV and analysis portfolio, hosted on GitHub Pages (custom domain in `CNAME`).

| Path | Page |
|---|---|
| `/` | Home |
| `/cv/` | CV (Premium + ATS views) |
| `/analysis/` | My Analysis — portfolio hub |
| `/analysis/sewing/` | Eurotex Sewing Pulse — live dashboard from Google Sheets |
| `/analysis/rental-machines/` | Rental Machine Analysis — EKL & Bally Cotton floor audit |
| `/analysis/rental-discrepancy/` | Rental Machine Discrepancy — own stock vs rent, for management discussion |
| `/analysis/tna/` | TNA Performance — from Click ERP (TNA Achievement Report), refreshed daily 10:05 into `analysis/tna/data.json` by `tools/tna/build.py`: department / task / month / week / MM team leader on-time %, cascade (root vs knock-on) failure analysis |
| `/analysis/cpm/` | Factory-wise CPM & Efficiency — from Click ERP Sewing Summary, refreshed daily into `analysis/cpm/data.json` by `tools/cpm/pull.js` (run in an ERP tab) + `tools/cpm/build.py`: base / actual / required-marketing (+10%) / marketing CPM, actual / break-even / target efficiency |
| `/analysis/order-book/` | Order Book Performance Report — from Click ERP (Team Wise Order Summary Rpt.), refreshed monthly into `analysis/order-book/data.json` by `tools/order-book/pull.js` (run in the ERP report tab) + `tools/order-book/build.py`: volume, FOB, CM by buyer and placement month, EDFL and EKLB left out |
| `/analysis/sewing-review/` | Eurotex Group Sewing Performance Review 2026 — target vs achievement (management review) |

## Login for /analysis/ (everything under it is encrypted)
The home page and `/cv/` are public. Everything under `/analysis/` is stored **encrypted** in this public repo;
`/login/` unlocks it in the browser with a User ID + password, or lets a visitor continue as a **guest**.
- Each page is `index.enc` (encrypted) + a small `index.html` shell that loads `/assets/gate.js`.
  Data files keep their names (`data.json`) but are encrypted in place; gate.js decrypts them on the fly.
- Guests get `guest.html` (plus `guest-data.json` / `guest-feed.json`) next to each page: a working copy with every
  figure unchanged and all company, factory, buyer, style, order, vendor and people names replaced. Refreshed daily by
  `tools/guest/pull.js` (run in a logged-in tab) + `tools/guest/run.py`. The renaming script and name list are in
  `tools/guest/state.enc` (encrypted); never commit them unencrypted.
- Crypto: RSA-3072 site key; the public half is `tools/protect/public.pem`, the private half lives only
  encrypted in `assets/auth.json` (AES-256-GCM, key = PBKDF2-SHA256 of user id + password, 310k rounds).
- `tools/tna/build.py` and `tools/cpm/build.py` encrypt their output themselves. **After any other build
  script (e.g. sewing-efficiency), before committing:** `python3 -I tools/protect/protect.py .` then
  `git add -A analysis`. It needs no password. `--check` only verifies that nothing is left in plain text.
- Accounts: `python3 tools/protect/accounts.py add USER PASSWORD NEW_USER NEW_PASSWORD`, or
  `passwd USER PASSWORD NEW_PASSWORD` (needs `pip install cryptography`).
- Note: dashboards that read a Google Sheet live (sewing, sewing-daily, sewing-review, orders) still need
  that sheet to be readable by link; the sheet itself is not protected by this login.

No build step: GitHub Pages publishes the repository root from `main`. Push to `main` to deploy (live in about a minute).

## Sewing Review — monthly update
The review page reads the "Sewing Summary Report" Google Sheet when it opens on tashriif.com.
For a new month tab, add its name and gid (the number after `#gid=` in the tab URL) in columns A:B of the sheet's **Tabs** tab.
