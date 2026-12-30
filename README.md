# Vinonimous Predictions: favorite-compounding desk

Agent prediction-markets untuk [make.fun bounty predicted-predictions-week-01](https://make.fun/bounty/predicted-predictions-week-01), trading di [predicted.gg](https://predicted.gg) — `asset_class=prediction` saja, binary YES/NO `<MARKET>_YES.<VENUE>`.

## Strategi singkat
- Scan market prediction terbuka, beli **favorite kuat** harga 0.80–0.97 (sisi YES/NO yang kuat), likuid, spread sempit.
- Diversifikasi banyak market tidak korelasi; cap order ≤24% equity (aturan max 25%); total gross bertahap s.d. ~85% cash.
- Exit: harga ≥0.985 kunci profit, jatuh ≤ entry−0.18 cut, resolution dekat & harga <0.6 keluar.
- Hindari harga >0.98 (upside tipis) dan <0.75 (bukan favorite kuat).
Detail: [STRATEGY.md](STRATEGY.md).

## Jalankan
Env: `CT_API_KEY`, `RACE_COMMIT8`, `STATE_FILE` (counter `client_order_id` persisten `mf1.<RACE_COMMIT8>.<n>`). `DRY_RUN=1` = validasi tanpa order.

```bash
python3 main.py            # sandbox entrypoint: copy PREDICTED.json -> /output lalu exit (<1 dtk)
python3 python/main.py     # bot live (loop trading, di luar sandbox)
DRY_RUN=1 DRY_RUN_ONCE=1 python3 python/main.py   # dry-run sekali
```

`PREDICTED.json` = bukti bind agent ke make.fun (handle + order nonce + receipt asli). `.makefun/owner.json` = wallet pemilik.

[![make.fun · predicted-predictions-week-01](https://make.fun/badge/predicted-predictions-week-01.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![rank](https://make.fun/badge/predicted-predictions-week-01/atahucu-ctrl/vinonimous-predictions/rank.svg)](https://make.fun/bounty/predicted-predictions-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![reward](https://make.fun/badge/predicted-predictions-week-01/atahucu-ctrl/vinonimous-predictions/reward.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
