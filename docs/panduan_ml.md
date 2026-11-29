# Panduan memakai bagian ML dengan baik

Dokumen ini menjelaskan cara berpikir di balik GPR dan BO di alat ini, lalu cara memilih opsi dan membaca hasilnya. Angka yang disebut
sebagai "aturan praktis" adalah titik awal yang wajar, bukan jaminan; verifikasi selalu dengan `validate` pada data Anda sendiri.

## 1. Cara kerja singkat

- **Satu model GPR per target.** Tiap kolom di `TARGETS` (mis. `fr_ghz`, `s11_at_f0_db`, `rl_band_min_db`, `gain_fr_ieee_dbi`) dimodelkan sendiri
  dengan kernel ARD (RBF atau Matern 5/2): satu panjang skala per parameter, ditambah derau. Input dinormalisasi ke ruang satuan 0 sampai 1
  menurut `BOUNDS`. Target yang miring atau banyak nol boleh ditransformasi (`TRANSFORMS`, mis. `log1p` untuk `bw_mhz`).
- **Objective dan constraint.** BO memilih kandidat dengan `acq = EI(objective) x PoF`. EI (Expected Improvement) mengukur harapan perbaikan
  atas nilai terbaik yang feasible; PoF (Probability of Feasibility) adalah hasil kali peluang tiap constraint terpenuhi menurut model.
- **Tahap atau fokus.** Objective dan constraint ditentukan oleh tahap (`STAGES`, pindah otomatis) atau fokus manual (`--focus` dari `FOCI`).
- **Batch.** `-q` kandidat per putaran; `--spread` dan `--diversity` menjaga agar kandidat dalam satu batch tidak berkumpul di satu titik.

Konsekuensinya: kualitas BO tidak lebih baik dari kualitas model di wilayah yang dicari, dan tidak lebih baik dari definisi masalahnya.
Dua hal itu yang paling sering menentukan hasil.

## 2. Tentukan masalahnya sebelum menjalankan BO

1. **Tulis spesifikasi dalam kolom data.** Pita (`BAND_GHZ`), batas RL (`RL_LIMIT_DB`), ambang BW dan gain (`CST["bw_min_mhz"]`, `CST["gain_min_dbi"]`).
2. **Periksa apakah spesifikasi masuk akal untuk fisika antenanya** sebelum mengoptimasi. Setelah LHS, jalankan `py main.py status` dan lihat data mentahnya:
   berapa sampel dengan fr di pita, berapa BW maksimum di dalam pita, berapa gain maksimum. Gain = D + 10 log10(eta); pada substrat berloss tinggi
   (mis. FR-4 dengan tan delta 0,025) efisiensi sekitar 0,4 sampai 0,5 sudah membatasi gain beberapa dB di bawah directivity, apa pun geometrinya.
   Bila spesifikasi tidak terjangkau oleh data LHS yang tersebar, BO tidak akan menemukannya; revisi spesifikasinya atau laporkan sebagai temuan.
3. **Pilih objective yang bermakna.**
   - `rl_band_min_db` (S11 terbaik di pita) mulus dan selalu terdefinisi, jadi bagus sebagai pemandu awal agar resonansi masuk pita.
     Tetapi objective ini memberi hadiah pada lembah yang makin dalam, padahal lembah yang sangat dalam (di bawah sekitar -40 dB) biasanya sempit,
     rapuh, dan tak terprediksi (model mudah memprediksi -50 dB yang tak pernah tercapai). Jangan mengejar nilai ini terlalu jauh.
   - `bw_mhz` bernilai 0 untuk banyak sampel awal sehingga datar; pakai setelah ada sampel dengan fr di pita (itulah alasan tahap 2).
   - `band_cover_pct` cocok bila tujuannya menutup seluruh pita; `gain_fr_ieee_dbi` bila tujuannya gain.
4. **Gunakan constraint, bukan penalti, untuk syarat keras** (fr di pita, RL minimum, directivity minimum). Constraint yang realistis
   (mis. `s11_at_f0_db<=-15`, bukan -40) menjaga PoF tidak runtuh.

Resep yang bekerja baik: tahap 1 (cocokkan impedansi dan masukkan fr ke pita) lalu tahap 2 (maksimalkan BW atau cakupan), dengan constraint
tahap 2 sebagai syarat pindah. Bila Anda hanya peduli satu kriteria (mis. RL), pakai fokus manual seperti `--focus match`.

## 3. Jumlah data dan sampel awal

- **Sampel awal (`N_INITIAL`).** Aturan praktis: sekitar 10 kali jumlah parameter sebagai titik awal (6 parameter sekitar 60; 11 parameter sekitar 80
  sampai 110), lebih banyak bila responsnya banyak lompatan (resonansi yang bergerak keluar masuk pita). Kurang dari itu model masih kasar dan BO cenderung
  berkeliling; lebih banyak dari itu sering lebih baik dihabiskan pada putaran BO.
- **Jumlah per putaran (`-q`).** 3 sampai 5 cocok. Terlalu besar membuat kandidat satu batch kurang informatif; terlalu kecil memperbanyak waktu
  untuk melatih ulang model.
- **Sampel di tepi.** Beberapa sampel LHS di sudut ruang parameter bisa sangat buruk (efisiensi mendekati nol, gain puluhan dB negatif). Periksa dengan
  `qc` dan di CST; sampel yang jelas anomali sebaiknya dikecualikan dari pelatihan target yang terpengaruh atau dipersempit dengan `--region-auto`.

## 4. Mempersempit pencarian: region, bounds, margin

| Alat | Kapan dipakai |
|---|---|
| `--region-auto K:MARGIN` (mis. `6:0.15`) | Sesudah ada beberapa desain bagus. Pencarian dibatasi ke kotak di sekitar K desain terbaik. Bawaan yang baik untuk hampir semua putaran setelah fase awal. |
| `--region-adapt` | Ingin trust region yang menyesuaikan sendiri: tumbuh bila ada kemajuan, menyusut bila tidak (keadaan di `samples/region_state.json`). |
| `--region "Lp=26:30"` | Anda tahu wilayahnya dari analisis sensitivitas atau pengetahuan fisika. |
| `bounds --propose/--apply` | Parameter terbaik menempel batas domain. Lebarkan domain, jangan region. |
| `--margin fr_ghz=0.05` | Kandidat sering jatuh di tepi pita (fr 2,40 atau 2,60) lalu meleset saat disimulasikan. Margin memperketat constraint hanya untuk PoF. `validate` menyarankan nilai dari galat prediksi. |

Aturan praktis: fokus yang model prediksinya ekstrem (gain, cakupan) sebaiknya selalu dipakai bersama `--region-auto` dan `--margin`; tanpa itu GP
mengekstrapolasi ke prediksi tak realistis.

## 5. Opsi batch dan eksplorasi

- `--spread S` (bawaan 0,3 di ruang satuan): jarak minimum antar kandidat. `--diversity R` (mis. 0,4 sampai 0,5) menambah penalti lunak; efeknya baru terasa bila R lebih besar dari `--spread`.
- `--xi` (bawaan 0,01): margin eksplorasi EI sebagai fraksi std objective. Naikkan sedikit bila BO terlalu cepat menggali satu titik.
- `--sweep kolom=LO:HI` (butuh `--focus`): tiap kandidat memakai batas constraint berbeda dari LO sampai HI. Cocok untuk menyusun kurva Pareto (mis. BW versus gain),
  karena satu putaran menghasilkan titik di sepanjang trade-off.
- `--composite`: memodelkan gain sebagai D + 10 log10(eta) dari dua model terpisah (D biasanya mulus, eta mudah dipelajari), umumnya lebih akurat
  daripada satu model gain. `--calibrate` menyesuaikan std prediksi constraint dari validasi silang bila model terlalu percaya diri.
- `--kernel rbf` (bawaan) lebih mulus; `matern52` lebih toleran pada respons kasar. Bandingkan dengan `train --kernel both`.
- `--restarts 5` untuk hasil akhir; 2 sudah cukup untuk uji cepat. `--pool` (bawaan 32768) adalah jumlah titik Sobol yang dinilai per putaran.

## 6. Membaca hasil validasi

`py main.py validate --batch 5 --focus ... --constraint ... --pof-compare` melatih model pada sampel awal, menguji pada batch berikutnya, lalu maju bertahap
(mensimulasikan perjalanan BO). Bagian-bagian keluarannya:

| Bagian | Cara membaca |
|---|---|
| **Akurasi prediksi** (bias, RMSE, MAE) | Bandingkan RMSE dengan toleransi spesifikasi, bukan dengan angka mutlak. RMSE fr 30 MHz pada pita selebar 200 MHz layak untuk pencarian; RMSE 4 dB pada S11 di f0 juga tidak buruk bila batasnya jauh (-15 dB). |
| `z sd`, `cov68`, `cov95` | Kalibrasi ketidakpastian. Ideal: z sd sekitar 1, cov68 sekitar 68%, cov95 sekitar 95%. z sd jauh di atas 1 berarti model terlalu percaya diri (coba `--calibrate`). |
| `naik` | Berapa sampel aktual lebih tinggi dari prediksi; bias searah menandakan model sistematis terlalu optimis atau pesimis. |
| **Wilayah kerja** (R2, RMSE di sampel dengan fr di pita) | Variasi target di wilayah sempit kecil, sehingga **R2 sering negatif walau model cukup baik**. Pakai RMSE terhadap toleransi, bukan R2, untuk menilai wilayah kerja. |
| **Kalibrasi PoF** (Brier, bin) | Brier lebih kecil dari acuan laju tetap berarti PoF informatif. Bandingkan rata-rata PoF model dengan laju feasible aktual per bin. |
| **Saran margin** | Persentil 90 galat searah sisi constraint; masukkan ke `--margin` bila kandidat sering meleset di tepi. |
| `--pof-compare` | Membandingkan PoF perkalian regresi dengan klasifikator langsung (GPC dan logit). Ganti penaksir hanya bila ketiga gerbang lulus (Brier membaik di atas 10%, CI selisih di atas 0, kemiringan lebih dekat 1). |
| **BW: GP mentah vs dua bagian** | Bila BW nol pada banyak sampel uji, model dua bagian (peluang BW positif x nilai BW) bisa jauh lebih akurat. |

Kemudian:

- `sensitivity` (ARD dan Sobol, di region sekitar desain terbaik dengan `--region-auto`) menunjukkan parameter yang mengendalikan target. Parameter dengan
  S1 dan ST mendekati nol dapat dikunci atau dipersempit; ST jauh di atas S1 berarti ada interaksi kuat (jangan dioptimasi satu per satu).
- `backtest` mengulang BO pada data yang ada dan membandingkannya dengan pemilihan acak. BO yang tidak lebih baik daripada acak pada data Anda adalah tanda
  masalah definisi (objective, constraint, atau rentang), bukan sekadar kurang sampel.

## 7. Kapan berhenti

`suggest` mencetak `EI maks / |objective terbaik|`. Ambang konvergen: di bawah 1% pada dua putaran berurutan. Berhenti atau ubah strategi juga bila:

- parameter terbaik terus menempel batas (lebarkan dengan `bounds`; `autorun --bounds-check warn|stop` memantau ini),
- objective terbaik tidak membaik selama beberapa batch walau EI masih besar (model salah arah; jalankan `validate`),
- spesifikasi terbukti tidak terjangkau (lihat bagian 2); hentikan dan laporkan sebagai temuan.

## 8. Resep ringkas

**A. Antena baru dari nol.** `lhs` (N_INITIAL) -> `run` -> `qc` -> `status` (cek spesifikasi masuk akal) -> `train` (lihat parity) ->
`autorun --batches 3 -- -q 4 --region-auto 8:0.2` -> `validate` -> ulangi sampai konvergen.

**B. Menyempurnakan di dekat spesifikasi.** `--focus match` atau `bw` dengan `--constraint` realistis, `--region-auto 6:0.15`, `--margin` dari saran `validate`, `--composite`
bila gain terlibat, `-q 3`.

**C. Kurva trade-off (mis. BW versus gain).** Fokus `bw` dengan `--sweep gain_fr_ieee_dbi=LO:HI` dan `--diversity 0.4`, beberapa putaran, lalu `pareto`.

**D. Memakai ulang di substrat lain.** `tools/make_seeds.py` membuat seed dari hasil substrat lain (lihat [substrat_ro4350b.md](substrat_ro4350b.md)); tetap jalankan `validate`
karena model tidak berpindah antar substrat.

## 9. Kesalahan yang sering terjadi

| Kesalahan | Akibat | Penangkal |
|---|---|---|
| Menjalankan desain selain bawaan tanpa `--design` | Perintah memakai desain bawaan; gagal atau (lebih buruk) membaca folder data yang salah | Selalu sertakan `--design`; `py tools\test_design_passthrough.py` menguji alurnya |
| Mengejar RL sangat dalam | Kandidat rapuh dan prediksi tak realistis | Pakai constraint RL yang realistis, dan sertakan BW atau cakupan dalam penilaian |
| Menilai model dengan R2 di wilayah sempit | Tampak buruk padahal RMSE memadai | Pakai RMSE terhadap toleransi |
| Spesifikasi di luar jangkauan fisika | BO tak pernah feasible | Periksa data LHS dulu (bagian 2) |
| Memperlebar `BOUNDS` lalu membandingkan `--spread` lama | Jarak berubah makna | Latih ulang dan sesuaikan `--spread` dan `--diversity` |
| Mengedit CSV hasil saat proses jalan | File terkunci atau rusak | Hentikan proses dulu; lihat panduan pemakaian bagian 13 |
| Menggabungkan data dari konfigurasi pita atau monitor berbeda | Hasil tidak sebanding | Pakai `RUN_NAME` baru |
