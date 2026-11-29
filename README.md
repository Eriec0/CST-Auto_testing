# CST-Auto: optimasi antena mikrostrip dengan CST, GPR, dan Bayesian Optimization

Alat untuk mengoptimasi antena mikrostrip secara otomatis dengan alur:

1. sampel awal Latin Hypercube (LHS maximin),
2. simulasi batch di CST Studio Suite,
3. model pengganti (surrogate) Gaussian Process Regression (GPR),
4. Constrained Bayesian Optimization (Expected Improvement x Probability of Feasibility) untuk memilih simulasi berikutnya.

Semua tahap bisa dijalankan dari satu GUI (tkinter) atau dari baris perintah dengan `py main.py <perintah>`. Bagian ML,
data, dan GUI tidak membutuhkan CST, jadi bisa dipakai di komputer mana pun. Hanya langkah simulasi (`run`) yang butuh
Windows dan CST Studio Suite.

Geometri antena, rentang parameter, pita frekuensi, dan target didefinisikan di **satu file per desain** (`designs/`).
Mengganti antena berarti menambah file desain dan macro CST, tanpa mengubah kode inti. Contoh yang disertakan:
U-Slot + DGS Dumbbell (5G Sub-6 GHz, FR-4 dan RO4350B) dan patch berbentuk E (pita 2,4 sampai 2,6 GHz, FR-4).

> Semua hasil dalam repo berasal dari simulasi CST. Belum ada fabrikasi atau pengukuran.

## Daftar isi

- [Alur kerja](#alur-kerja)
- [Instalasi](#instalasi)
- [Mulai cepat](#mulai-cepat)
- [Perintah CLI](#perintah-cli)
- [GUI](#gui)
- [Opsi BO lanjutan](#opsi-bo-lanjutan)
- [Struktur repo](#struktur-repo)
- [Data dan keluaran](#data-dan-keluaran)
- [Dokumentasi lain](#dokumentasi-lain)
- [Masalah yang sering muncul](#masalah-yang-sering-muncul)
- [Pengujian](#pengujian)
- [Lisensi](#lisensi)

## Alur kerja

```
 1 lhs       sampel awal (LHS maximin)                 data/<RUN>/samples/lhs_samples.csv
 2 run       simulasi batch di CST        (butuh CST)  data/<RUN>/batch_lhs.csv + curves/ eff/ ff/
 3 qc        pemeriksaan kualitas data dan kurva
 4 train     latih dan evaluasi model GPR              data/<RUN>/models/ dan figures/
 5 suggest   usulkan kandidat BO berikutnya            data/<RUN>/samples/bo_candidates.csv
             -> kembali ke langkah 2 dengan --samples bo_candidates.csv, ulangi 2 sampai 5
 6 validate / sensitivity / backtest / report          validasi, sensitivitas, uji BO vs acak, laporan
```

`autorun` mengerjakan langkah 2 sampai 5 berulang N kali tanpa menunggu pengguna.

BO berjalan dalam tahap (`STAGES` di file desain) dan berpindah otomatis dari data: tahap 1 mencocokkan impedansi,
tahap 2 memaksimalkan bandwidth setelah ada sampel yang memenuhi constraint tahap 2. Objective dan constraint juga bisa
ditentukan manual (`--focus`, `--constraint`).

## Instalasi

Python 3.10 atau lebih baru (tkinter ikut pada Python untuk Windows).

```
python -m venv cst_env
cst_env\Scripts\activate
pip install -r requirements.txt          # ML, data, GUI (sistem operasi apa pun)
pip install -r requirements-cst.txt      # hanya bila akan menjalankan CST (Windows + CST Studio Suite)
py tools\smoke_test.py                   # memeriksa instalasi
```

Di Linux atau macOS gunakan `python3` dan `source cst_env/bin/activate`; semua perintah selain `run` dan `export` tetap jalan.

Setup CST (sekali per project): buka CST, jalankan macro dari `macros/` untuk membangun model, simpan sebagai
`cst_projects/<RUN_NAME>.cst`. Nama project harus sama dengan `RUN_NAME` di file desain.

## Mulai cepat

Tanpa CST (menguji seluruh alur dengan antena tiruan analitik):

```
py tools\test_flow.py
```

Dengan CST, lewat GUI:

```
py main.py
```

Pilih desain di bagian atas, lalu ikuti tab 1 sampai 7 berurutan (lihat [GUI](#gui)).

Dengan CST, lewat CLI (contoh desain `eshape_fr4`; tambahkan `--design nama` pada setiap perintah bila bukan desain bawaan):

```
py main.py lhs -n 60 --design eshape_fr4
py main.py run --design eshape_fr4 --check-samples
py main.py run --design eshape_fr4 --auto-yes                       # buka project CST yang sesuai lebih dulu
py main.py qc --design eshape_fr4
py main.py train --design eshape_fr4
py main.py autorun --design eshape_fr4 --batches 3 --train -- -q 3 --focus match --region-auto 6:0.15
py main.py report
```

Panduan lengkap dari persiapan sampai laporan: [docs/panduan_pemakaian.md](docs/panduan_pemakaian.md).

## Perintah CLI

Setiap perintah punya opsi sendiri: `py main.py <perintah> -h`. Opsi `--design nama` memilih file di `designs/`
(bawaan: `uslot_dgs_fr4`). Pada desain selain bawaan, **selalu sertakan `--design`**.

| Perintah | Fungsi | CST |
|---|---|---|
| `status` | ringkasan: sampel, tahap BO, terbaik, peringatan batas, berkas | tidak |
| `lhs` | bangkitkan sampel LHS maximin yang lolos aturan geometri | tidak |
| `run` | batch simulasi CST dari CSV sampel; `--probe`, `--check-samples`, `--limit`, `--start`, `--auto-yes` | ya |
| `export` | ekstraksi hasil CST (CLI lama) | ya |
| `qc` | pemeriksaan kualitas dataset | tidak |
| `curves` | verifikasi kurva S11 tersimpan terhadap CSV | tidak |
| `train` | latih dan evaluasi GPR (R2, RMSE, parity) | tidak |
| `suggest` | usulkan `-q` kandidat berikutnya; `--report` untuk kurva konvergensi | tidak |
| `validate` | validasi maju: bias, kalibrasi PoF, akurasi di wilayah kerja, saran margin | tidak |
| `sensitivity` | relevansi ARD dan indeks Sobol (S1, ST) | tidak |
| `backtest` | uji BO vs pencarian acak pada data yang ada | tidak |
| `bounds` | lihat, usulkan pelebaran, atur, atau reset rentang parameter | tidak |
| `pareto` | kurva Pareto BW dan gain (dan cakupan pita) dari satu atau lebih run | tidak |
| `report` | susun `report.md` dan gambar dari data yang ada | tidak |
| `autorun` | putaran BO penuh diulang N batch (simulasi, suggest, run, qc, train, log) | ya |

## GUI

`py main.py` (sama dengan `py main.py gui`). Setiap tombol menjalankan perintah CLI yang sama dan menampilkan lognya,
sehingga hasil GUI dan CLI identik. Tab 2 nonaktif otomatis bila paket CST tidak terpasang.

| Tab | Isi |
|---|---|
| 1 Sampel LHS | bangkitkan sampel awal; panel rentang parameter aktif |
| 2 Simulasi CST | cek koneksi, cek sampel, jalankan batch |
| 3 Data dan QC | QC dataset, verifikasi kurva S11 |
| 4 Model GPR | latih dan evaluasi; validasi maju (dengan atau tanpa perbandingan PoF); sensitivitas; dialog rentang parameter |
| 5 Optimasi BO | usulkan kandidat; opsi lanjutan (fokus, constraint, region, margin, sweep); kurva konvergensi; backtest; pakai kandidat di tab 2; auto run |
| 6 Hasil | kurva Pareto dan laporan (desain terpilih atau semua desain) |
| 7 Data | tabel dataset dan kandidat, filter feasible |

## Opsi BO lanjutan

Dipakai pada `py main.py suggest`, di sesudah `--` pada `autorun`, atau pada kolom "Opsi lanjutan" di GUI tab 5. Semuanya mati secara bawaan.

| Opsi | Fungsi |
|---|---|
| `--focus NAMA` | objective manual dari `FOCI` di file desain (mis. `bw`, `cover`, `match`, `gain`); menggantikan pergantian tahap otomatis |
| `--constraint "kolom>=nilai,..."` | ganti atau tambah constraint pada fokus |
| `--region "Lp=26:30,Wp=30:38"` | batasi pencarian ke kotak yang lebih sempit dari `BOUNDS` |
| `--region-auto K:MARGIN` | kotak otomatis di sekitar K desain terbaik, diperlebar MARGIN x lebar `BOUNDS` (mis. `6:0.15`) |
| `--region-adapt` | trust region adaptif yang tumbuh atau menyusut menurut kemajuan antar putaran |
| `--margin kolom=nilai` | perketat constraint hanya untuk PoF (menahan kandidat dari tepi pita) |
| `--sweep kolom=LO:HI` | sapuan epsilon-constraint: satu batas berbeda per kandidat (untuk kurva Pareto); butuh `--focus` |
| `--diversity R` | penalti lunak jarak antar kandidat dalam satu batch |
| `--spread S` | jarak minimum antar kandidat dalam satu batch (ruang satuan) |
| `--calibrate` | kalibrasi std prediksi constraint dari validasi silang |
| `--composite` | gain dimodelkan sebagai D + 10 log10(eta) dari dua model terpisah |

Cara memilih dan mengombinasikan opsi, serta cara membaca hasil validasi: [docs/panduan_ml.md](docs/panduan_ml.md).

## Struktur repo

```
main.py                  pintu masuk: GUI atau perintah CLI
requirements.txt         paket ML dan GUI (portabel)
requirements-cst.txt     tambahan khusus Windows dengan CST
designs/                 SATU FILE PER DESAIN: parameter, rentang, aturan geometri, target, tahap BO, konfigurasi CST
  _template.py           templat desain baru        _demo_analytic.py   antena tiruan untuk uji tanpa CST
  uslot_dgs_fr4.py  uslot_dgs_ro4350b.py  eshape_fr4.py
macros/                  macro VBA untuk membangun model di CST (dijalankan manual di CST)
cst_projects/            file project .cst
cstopt/                  kode
  paths.py loader.py status.py autorun.py boundsio.py substrate.py
  sampling/              lhs.py
  cst/                   batch.py export.py farfield.py config.py dialog_watcher.py   (butuh CST)
  ml/                    core.py train.py suggest.py validate.py sensitivity.py backtest.py bounds.py
  qc/                    dataset.py curves.py
  report/                pareto.py report.py
  gui/                   app.py runner.py commands.py dataview.py
data/<RUN>/              dataset dan hasil, satu folder per project CST
tools/                   new_design.py, make_seeds.py, wf50.py, package_dataset.py, mock_run.py, smoke_test.py, uji (test_*.py)
docs/                    panduan
```

## Data dan keluaran

```
data/<RUN>/
  batch_lhs.csv          satu baris per sampel (parameter dan hasil)
  curves/ eff/ ff/       kurva S11, efisiensi, dan farfield mentah per sampel
  samples/               lhs_samples.csv, bo_candidates.csv (+ _report.csv), region_state.json, archive/
  models/                gpr_models.joblib, gpr_metrics.csv, forward_validation.csv, pof_compare.csv, sensitivity_*.csv
  figures/               gpr_parity.png, bo_convergence.png, bo_backtest.png, forward_validation.png, sensitivity.png
  bounds_override.json   (opsional) rentang parameter yang diubah lewat `bounds`
  auto_run_log.csv       (autorun) satu baris per batch
```

Kolom `batch_lhs.csv`: `sample_id`, `run_id`, `timestamp`, parameter geometri desain (`PARAM_NAMES`), lalu `fr_ghz`, `rl_min_db`,
`vswr`, `bw_mhz`, `band_cover_pct`, `s11_at_f0_db`, efisiensi (`eta_*`), directivity (`d_*`), gain (`gain_*`), serta
`feasible_wo_gain` dan `feasible_all`. Definisi lengkap tiap kolom dan konstanta: [docs/referensi_konfigurasi.md](docs/referensi_konfigurasi.md).

> Jangan mengedit `batch_lhs.csv` dengan Excel saat proses berjalan. Excel mengunci file dan dapat mengubah pemisah atau desimal.

## Dokumentasi lain

| Dokumen | Isi |
|---|---|
| [docs/panduan_pemakaian.md](docs/panduan_pemakaian.md) | dari setup sampai laporan, lewat GUI dan CLI |
| [docs/panduan_ml.md](docs/panduan_ml.md) | memakai GPR dan BO dengan baik: jumlah data, fokus, constraint, region, margin, validasi |
| [docs/referensi_konfigurasi.md](docs/referensi_konfigurasi.md) | semua konstanta dan variabel di file desain, konfigurasi CST, kolom data |
| [docs/membuat_desain_baru.md](docs/membuat_desain_baru.md) | menambah antena atau substrat baru |
| [docs/demonstrasi_gui.md](docs/demonstrasi_gui.md) | contoh lengkap pada antena lain (patch E) lewat GUI |
| [docs/substrat_ro4350b.md](docs/substrat_ro4350b.md) | menjalankan substrat kedua dan transfer seed antar substrat |

## Masalah yang sering muncul

| Gejala | Penyebab dan solusi |
|---|---|
| `Perintah 'run' butuh CST ...` | paket CST belum terpasang: `pip install -r requirements-cst.txt` (hanya Windows dengan CST). |
| `Kolom parameter tidak ada di ...` pada `run` | `--design` tidak diberikan sehingga dipakai desain bawaan. Tambahkan `--design nama`. |
| `[peringatan] project CST ... berbeda dari RUN_NAME` | project yang terbuka di CST bukan milik desain terpilih. Buka project yang benar atau ganti `--design`. |
| `Desain '...' tidak ditemukan` | nama pada `--design` harus sama dengan nama file di `designs/` tanpa `.py`. |
| `[error] header CSV hasil berbeda ...` | `batch_lhs.csv` lama punya kolom berbeda dari desain/konfigurasi saat ini (biasanya salah `--design` atau `--extra-params`). File tidak diubah. Perbaiki opsinya, atau pakai `--replace-old-csv` untuk memulai CSV baru. |
| `EmptyDataError` | `batch_lhs.csv` kosong (0 byte). Hapus file itu; `run` membuat ulang. |
| `[error] ... FileNotFoundError` | dataset atau sampel belum dibuat. Lihat `py main.py status`, mulai dari `lhs` lalu `run`. |
| Dialog "Recalculate"/"Abort" muncul di CST | gunakan `--auto-yes`; dialog dijawab oleh `cst/dialog_watcher.py`. |
| CST masih berjalan setelah Stop di GUI | Stop menghentikan proses Python, bukan solver CST. Hentikan solver dari CST sebelum memulai ulang. |
| `run_solver melaporkan error (Terminated on unknown error)` | umumnya tidak berbahaya bila hasil tetap terbentuk; skrip melanjutkannya otomatis. |
| `suggest` lama | kurangi `--restarts` (mis. 3) atau `--pool`. |
| Peringatan parameter menempel batas | lebarkan rentang: `py main.py bounds --propose`, lalu `--apply`. Sampel lama tetap valid. |

## Pengujian

Semua uji berikut berjalan tanpa CST:

```
py tools\smoke_test.py                  # instalasi dan semua file desain
py tools\test_flow.py                   # alur penuh dengan antena tiruan analitik
py tools\test_design_passthrough.py     # regresi: --design diteruskan ke semua langkah, keamanan CSV hasil
py tools\test_autorun.py
py tools\test_bounds.py
```

## Lisensi

Kode dan macro dirilis dengan lisensi MIT (lihat [LICENSE](LICENSE)). Data simulasi pada rilis dataset dapat memiliki lisensi
terpisah; lihat `README_dataset.md` pada paket dataset. Riwayat perubahan: [CHANGELOG.md](CHANGELOG.md).

CST Studio Suite adalah perangkat lunak berlisensi milik Dassault Systemes; repo ini tidak memuat atau mendistribusikannya.
