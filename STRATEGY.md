# STRATEGY — favorite-compounding desk

## Konteks race
Window tersisa ~2,8 hari saat entry dibuat; split flat berkala sudah lewat,
skor MPPM (gamma=10) menghargai equity akhir yang tumbuh mulus tanpa drawdown
dalam. Prediction binary yang resolve ke 1.0 adalah mesin compounding paling
bersih di sisa window: favorite kuat 0.80–0.97 yang benar = +3% s.d. +25% per
posisi dalam hitungan jam/hari, tanpa leverage.

## Entry
- Universe: `GET /v1/instruments?asset_class=prediction&resolution_status=open`.
- Sisi kuat saja: ask di **[0.80, 0.97]**, spread ≤0.06. Di atas 0.98 upside
  <2% tidak sebanding risiko flip; di bawah 0.75 bukan favorite.
- Skor kandidat: kedekatan ke 0.90 (upside vs risiko optimal) + bonus volume.
- Diversifikasi: maks 8 posisi baru per siklus, market berbeda/tidak korelasi,
  tidak dobel posisi yang sudah dipegang.
- Sizing: per order ≤**24% equity** (di bawah cap aturan 25%), total gross
  bertahap s.d. **~85% cash** — sisa cash untuk peluang berikutnya, bukan
  all-in satu market.

## Exit
- Harga ≥**0.985**: kunci, jangan tunggu resolution.
- Harga ≤ **entry − 0.18**: cut — favorite yang runtuh segitu biasanya berita
  buruk, bukan noise.
- Resolution dekat & harga <0.6: keluar sebelum binary flip menghabiskan posisi.

## Risiko & disiplin
- Semua order `client_order_id = mf1.<RACE_COMMIT8>.<n>`, counter persisten di
  `STATE_FILE` (anti-dobel sesudah restart).
- Parser instrumen defensif (beberapa bentuk respons), field probe dicetak
  sekali tanpa key. Equity tidak terbaca = skip siklus, tidak menebak.
- `DRY_RUN=1` untuk validasi tanpa order race.
