# Panduan pemakaian: dari setup sampai laporan

Panduan ini menuntun satu proyek optimasi dari awal sampai `report`, lewat GUI maupun CLI. Contoh memakai desain `eshape_fr4`;
ganti dengan nama desain Anda. Pada desain selain bawaan (`uslot_dgs_fr4`), **sertakan `--design nama` di setiap perintah CLI**.
GUI menyertakannya otomatis dari pilihan desain di bagian atas.

Isi: [1 Setup](#1-setup) | [2 Project CST](#2-siapkan-project-cst) | [3 Desain](#3-pilih-atau-buat-desain) | [4 LHS](#4-sampel-awal-lhs) |
[5 Simulasi](#5-simulasi-batch) | [6 QC](#6-qc-data-dan-kurva) | [7 Model](#7-latih-model) | [8 BO](#8-putaran-bo) | [9 Autorun](#9-autorun) |
[10 Validasi](#10-validasi-dan-analisis) | [11 Rentang](#11-rentang-parameter) | [12 Laporan](#12-hasil-dan-laporan) | [13 Praktik aman](#13-praktik-aman-untuk-data)

## 1. Setup

Prasyarat: Python 3.10 atau lebih baru. Untuk simulasi: Windows dan CST Studio Suite (diuji pada CST 2024).

```
python -m venv cst_env
cst_env\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-cst.txt      # hanya bila menjalankan CST
py tools\smoke_test.py                   # harus berakhir "SEMUA LULUS"
py tools\test_flow.py                    # uji alur penuh tanpa CST (opsional, beberapa menit)
```

Tanpa CST Anda tetap bisa: membangkitkan sampel, QC, melatih model, `suggest`, `validate`, `sensitivity`, `backtest`, `report`, dan
membuka GUI (tab 2 nonaktif). Itu berguna untuk menganalisis data yang dikirim orang lain atau data dari komputer lain.

## 2. Siapkan project CST

Dilakukan sekali per desain, di dalam CST:

1. Buka CST dan jalankan macro dari `macros/` (mis. `macros/eshape_fr4.bas`) untuk membangun model.
2. Simpan sebagai `cst_projects/<RUN_NAME>.cst`. Nama file harus sama dengan `RUN_NAME` di file desain.
3. Pastikan parameter di CST bernama persis seperti `PARAM_NAMES`, dan monitor farfield sama dengan `CST["monitors_ghz"]`
   (mulai, akhir, langkah) ditambah satu monitor di `f0_ghz`. Perbedaan membuat gain dan efisiensi salah.
4. Biarkan project terbuka di CST saat menjalankan `run`. Alat mendeteksi project yang terbuka dan mencocokkannya dengan desain.

Cek koneksi: `py main.py run --probe --design eshape_fr4` (GUI: tab 2, "Cek koneksi"). Bila nama project berbeda dari `RUN_NAME`,
`run` mencetak peringatan dan menyebut desain yang cocok.

## 3. Pilih atau buat desain

Desain yang tersedia: `py -c "from cstopt import paths; print(paths.list_designs())"` atau daftar di GUI.

Antena baru: salin templat dengan alat bantu, lalu isi bagian bertanda `[GANTI]`:

```
py tools\new_design.py nama_baru --er 4.3 --tand 0.025 --h 1.6 --material "FR-4 (lossy)"
```

Panduan lengkap: [membuat_desain_baru.md](membuat_desain_baru.md). Semua variabel file desain dijelaskan di
[referensi_konfigurasi.md](referensi_konfigurasi.md).

## 4. Sampel awal (LHS)

Sampel awal harus tersebar merata agar model pertama masuk akal. Jumlahnya sebaiknya sama dengan `N_INITIAL` di file desain
(sampel dengan id lebih besar dianggap hasil BO).

| | GUI | CLI |
|---|---|---|
| Bangkitkan | tab 1 | `py main.py lhs -n 60 --design eshape_fr4` |
| Hasil | | `data/<RUN>/samples/lhs_samples.csv` |

LHS maximin dengan penyaringan aturan geometri (`geometry_problems`), jadi semua sampel valid. `--seed` mengatur reproduktibilitas,
`--report` membandingkan dengan LHS biasa dan acak, `--no-filter` mematikan penyaringan geometri.

## 5. Simulasi batch

Butuh CST. Urutan aman:

```
py main.py run --design eshape_fr4 --check-samples            # validasi CSV sampel (parameter, geometri)
py main.py run --design eshape_fr4 --limit 1 --auto-yes       # satu sampel dulu: cek waktu dan hasil
py main.py run --design eshape_fr4 --auto-yes                 # sisanya
```

GUI: tab 2, "Cek sampel", "Jalankan batch". Hal yang perlu diketahui:

- **Resume:** sampel yang parameternya sudah ada di `batch_lhs.csv` dilewati, jadi aman dihentikan lalu dilanjutkan.
- `--auto-yes` menjawab dialog CST ("Recalculate", "Abort") otomatis lewat `dialog_watcher` (butuh `pywinauto`).
- `--start N` dan `--limit N` memilih sebagian sampel. `--samples file.csv` memilih CSV lain, mis. `bo_candidates.csv`.
- **Tombol Stop di GUI** menghentikan proses Python, bukan solver CST. Hentikan simulasi di CST sebelum memulai ulang.
- Waktu per sampel tergantung model; ukur dari sampel pertama (patch sederhana sekitar 2 sampai 5 menit pada mesin menengah).
- Keluaran: `batch_lhs.csv` (satu baris per sampel), `curves/` (S11), `eff/` (efisiensi), `ff/` (farfield mentah).
- Jika header `batch_lhs.csv` lama berbeda dari kolom yang diharapkan, `run` berhenti dan menjelaskan bedanya tanpa mengubah file.
  Biasanya itu berarti `--design` salah. Gunakan `--replace-old-csv` hanya bila memang ingin memulai CSV baru.

## 6. QC data dan kurva

```
py main.py qc --design eshape_fr4         # kelengkapan, rentang, nilai tak wajar, kurva efisiensi
py main.py curves --design eshape_fr4     # kurva S11 tersimpan vs kolom CSV
```

GUI: tab 3. Yang dicari: sampel tanpa kurva, nilai efisiensi ekstrem, selisih S11 di f0 antara kurva dan CSV, dan `fr_edge_flag`
(resonansi menempel tepi sapuan frekuensi). Kesimpulan `curves` yang menyatakan "KONSISTEN" berarti kurva berasal dari simulasi yang sama
dengan CSV. Sampel ekstrem sebaiknya diperiksa di CST sebelum dipakai melatih model (lihat [panduan_ml.md](panduan_ml.md), bagian outlier).

## 7. Latih model

```
py main.py train --design eshape_fr4 --kernel rbf --restarts 5
```

GUI: tab 4. Menghasilkan `models/gpr_models.joblib`, `models/gpr_metrics.csv`, dan `figures/gpr_parity.png`. Untuk memantau kualitas model
(R2, RMSE, parity). **Melatih model bukan prasyarat BO**: `suggest` dan `autorun` melatih model sendiri tiap dipanggil.

## 8. Putaran BO

Satu putaran: usulkan kandidat, simulasikan, ulangi.

```
py main.py suggest --design eshape_fr4 -q 5 --kernel rbf --restarts 5
py main.py run --design eshape_fr4 --samples data\MicrostripAntena_EShape\samples\bo_candidates.csv --auto-yes
```

GUI: tab 5 "Usulkan kandidat", lalu "Pakai kandidat di tab 2", lalu tab 2 "Jalankan batch". `suggest` mencetak tahap/fokus aktif, jumlah sampel
feasible, kandidat (`acq`, `pof`, prediksi tiap target), rasio EI maks terhadap |objective terbaik|, dan peringatan bila parameter
menempel batas rentang. Opsi lanjutan (fokus, constraint, region, margin, sweep, diversity, composite) dibahas di
[panduan_ml.md](panduan_ml.md); daftar singkatnya ada di README.

Tahap otomatis: BO tetap di tahap sekarang sampai ada sampel yang memenuhi constraint tahap berikutnya. Paksa dengan `--stage N`,
atau pakai `--focus NAMA` untuk objective manual dari `FOCI`.

## 9. Autorun

Mengulangi putaran BO penuh tanpa menunggu pengguna:

```
py main.py autorun --design eshape_fr4 --batches 3 --qc --train --bounds-check warn -- -q 3 --kernel rbf --restarts 5 --focus match --region-auto 6:0.15
py main.py autorun --design eshape_fr4 --batches 3 --dry-run -- -q 3        # hanya rencana dan estimasi waktu
```

Semua yang ditulis setelah `--` diteruskan apa adanya ke `suggest` (jadi tidak perlu mengulang `--design` di sana; autorun menambahkannya).
Urutan tiap batch: simulasi sampel yang menunggu, `suggest`, `run` kandidat, periksa jumlah sampel bertambah, `qc` dan `train` (opsional),
catat ke `data/<RUN>/auto_run_log.csv`. GUI: tab 5, baris "Auto run: batch" (memakai opsi BO yang diisi di tab yang sama).

| Kode keluar | Arti |
|---|---|
| 0 | selesai |
| 1 | satu langkah gagal (hasil yang sudah jadi tersimpan; bisa dilanjutkan) |
| 3 | jumlah sampel tidak bertambah setelah simulasi |
| 4 | parameter menempel batas dengan `--bounds-check stop` |
| 130 | dihentikan dengan Ctrl+C |

Autorun tidak melebarkan rentang sendiri; lihat bagian 11.

## 10. Validasi dan analisis

| Perintah | Pertanyaan yang dijawab |
|---|---|
| `py main.py validate --batch 5 --pof-compare ...` | Seberapa akurat model memprediksi batch berikutnya? Apakah PoF terkalibrasi? Margin berapa yang disarankan? |
| `py main.py sensitivity --region-auto 6:0.15 ...` | Parameter mana yang paling berpengaruh (ARD dan indeks Sobol)? |
| `py main.py backtest --reps 5 ...` | Apakah BO lebih baik daripada pencarian acak pada data yang sudah ada? |
| `py main.py suggest --report` | Bagaimana kurva konvergensi (EI maks terhadap objective terbaik)? |

`validate` dan `backtest` memakai opsi `--focus` dan `--constraint` yang sama dengan `suggest`; gunakan yang sama agar hasilnya sebanding.
Cara membaca keluarannya: [panduan_ml.md](panduan_ml.md). GUI: tab 4 (Validasi maju, Validasi + bandingkan PoF, Sensitivitas) dan tab 5 (Kurva konvergensi, Uji BO vs acak).

## 11. Rentang parameter

Bila parameter terbaik menempel batas rentang, lebarkan (sampel lama tetap valid):

```
py main.py bounds --design eshape_fr4                    # file desain vs aktif vs rentang data vs parameter menempel
py main.py bounds --design eshape_fr4 --propose          # usulan pelebaran (tidak menulis apa pun)
py main.py bounds --design eshape_fr4 --apply            # tulis ke data/<RUN>/bounds_override.json
py main.py bounds --design eshape_fr4 --set "Wsl=0.5:4"  # manual
py main.py bounds --design eshape_fr4 --reset            # kembali ke BOUNDS file desain
```

GUI: tab 4 "Rentang parameter..." (dikunci saat auto run berjalan). File desain tidak pernah diubah; override disimpan per run. Mengubah rentang mengubah normalisasi ruang satuan, jadi jarak `--spread`
dan `--diversity` ikut berubah makna dan hasil `suggest` tidak identik dengan sebelumnya. Latih ulang sesudahnya. Perbedaan dengan
region: bounds adalah domain global parameter; region (`--region`, `--region-auto`, `--region-adapt`) adalah subset pencarian per putaran.

## 12. Hasil dan laporan

```
py main.py pareto --runs MicrostripAntena_EShape        # kurva Pareto BW dan gain (atau cakupan pita)
py main.py report --runs MicrostripAntena_EShape --out-dir data\_report_eshape
```

GUI: tab 6 ("Buat kurva Pareto", "Buat laporan"; pilih "Desain terpilih" atau "Semua desain"; hasil per desain masuk `data/_report_<run>`). `report` menyusun `report.md` dan gambar (S11 desain terbaik, pola radiasi, konvergensi, parity, validasi maju, Pareto)
dari data yang ada, tanpa CST. Semua angka di `report.md` dibaca dari data; jangan menambah angka lain saat menyalin ke laporan akhir.
Opsi: `--focus bw|cover|gain|rl` memilih besaran yang dimaksimalkan, `--constraint [RUN:]KOLOM>=NILAI` menambah skenario, `--band LO HI` dan
`--rl-limit` mengganti pita dan batas RL. Ambang target BW dan gain di laporan diambil dari `CST["bw_min_mhz"]` dan `CST["gain_min_dbi"]` desain.

Ringkasan kondisi proyek kapan saja: `py main.py status --design eshape_fr4`.

## 13. Praktik aman untuk data

- Jangan membuka atau mengedit `batch_lhs.csv` di Excel saat `run` atau `autorun` berjalan. Excel mengunci file; bila perlu menghapus baris, hentikan proses dulu,
  simpan sebagai CSV UTF-8 berpemisah koma, lalu cek dengan `py main.py status`.
- Satu project CST = satu `RUN_NAME` = satu folder `data/<RUN>/`. Jangan menaruh hasil desain berbeda di folder yang sama.
- Pakai `--run-name` bila menjalankan studi sampingan (mis. pilot ketebalan) agar tidak tercampur dengan dataset utama.
- Simpan salinan `data/<RUN>/` sebelum eksperimen besar. Kemas dataset untuk dibagikan dengan `py tools\package_dataset.py --version vX`.
- Bila `batch_lhs.csv` kosong (0 byte) setelah proses terhenti, hapus saja; `run` membuat ulang. Data lama yang dipindah sebagai
  `batch_lhs_lama_<waktu>.csv` dipulihkan dengan mengganti namanya kembali.
