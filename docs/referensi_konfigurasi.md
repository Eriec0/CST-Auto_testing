# Referensi konstanta dan variabel

Rujukan untuk semua yang bisa diatur atau dibaca: atribut file desain, kamus `CST`, kolom data, nilai bawaan opsi CLI, dan berkas yang dihasilkan.
Sumber kebenarannya adalah kode; dokumen ini merangkum agar tidak perlu membuka kode. Untuk langkah membuat desain, lihat [membuat_desain_baru.md](membuat_desain_baru.md).

Isi: [1 File desain](#1-atribut-file-desain-designspy) | [2 Kamus CST](#2-kamus-cst-sisi-simulasi-dan-laporan) | [3 Kolom data](#3-kolom-batch_lhscsv) |
[4 Fitur turunan](#4-fitur-turunan-dari-kurva-s11) | [5 Bawaan CLI](#5-nilai-bawaan-opsi-cli) | [6 Berkas dan kode keluar](#6-berkas-keluaran-dan-kode-keluar)

## 1. Atribut file desain (`designs/*.py`)

Satu file per desain. File yang namanya diawali garis bawah (`_template.py`, `_demo_analytic.py`) tidak muncul di daftar desain.
Desain bawaan (dipakai bila `--design` tidak diberikan): `paths.DEFAULT_DESIGN = "uslot_dgs_fr4"`.

### Identitas dan lokasi data

| Atribut | Contoh | Fungsi |
|---|---|---|
| `NAME` | `"eshape_fr4"` | nama desain (sama dengan nama file) |
| `RUN_NAME` | `"MicrostripAntena_EShape"` | nama project CST **dan** folder `data/<RUN_NAME>/`; harus sama dengan nama file `.cst` |
| `RUN_DIR`, `DATASET_CSV`, `CANDIDATES_CSV`, `CURVES_DIR`, `MODELS_DIR`, `FIGURES_DIR` | dari `paths.*` | lokasi turunan dari `RUN_NAME`; biasanya tidak diubah |
| `CURVE_FILE` | `"s11_sample{sid}.csv"` | pola nama berkas kurva S11 |
| `ID_COLUMN` | `"sample_id"` | kolom id sampel |
| `N_INITIAL` | `60` | jumlah sampel awal (LHS); id lebih besar dianggap hasil BO; menentukan tahap dan `status` |

### Parameter dan geometri

| Atribut | Fungsi |
|---|---|
| `PARAM_NAMES` | daftar parameter geometri yang dioptimasi; **harus persis sama** dengan nama parameter di CST (huruf besar kecil dihitung) |
| `BOUNDS` | `{param: (min, max)}` dalam mm; domain LHS dan BO. Bisa dioverride per run lewat `bounds` (tersimpan di `bounds_override.json`) |
| `DECIMALS` | pembulatan nilai parameter (mm) pada sampel |
| `geometry_problems(p)` | kembalikan daftar masalah geometri (kosong = valid); dipakai LHS, BO, dan `run --check-samples`. Aturannya harus sama dengan pengecekan di macro |
| `is_valid(p)` | `not geometry_problems(p)` |
| Konstanta pembantu (mis. `MARGIN`, `CENTER_PRONG`, `EDGE_PRONG` di `eshape_fr4`) | khusus desain; dipakai `geometry_problems` |
| `BASE_PARAMS` | nilai parameter di project CST (baseline); `run` memulihkan model ke nilai ini setelah batch. Tanpa atribut ini, `run` memakai baseline U-Slot |
| `EXTRA_BASE` | parameter ekstra bukan geometri BO (mis. `{"hs": 1.6, "Wf": 3.11}`: tebal substrat dan lebar saluran 50 ohm). Kolomnya di CSV sampel otomatis dipakai oleh `run` |
| `SUBSTRATE` | `{"material", "er", "tand", "h"}`; informasi substrat (dipakai `make_seeds`, laporan, dan peringatan ketidaksesuaian project) |

### Target, tahap, dan fokus BO

| Atribut | Fungsi |
|---|---|
| `BAND_GHZ` | `(lo, hi)` pita frekuensi sasaran (GHz). Dipakai fitur kurva S11 dan constraint fr. **Satu-satunya tempat mengubah pita** untuk sisi ML |
| `RL_LIMIT_DB` | batas return loss (mis. -10 dB) untuk BW dan cakupan |
| `TARGETS` | kolom yang dimodelkan GPR; harus ada di dataset atau di fitur turunan |
| `TRANSFORMS` | `{kolom: "log1p"\|"log10"\|"none"}` untuk target non-objective yang miring atau banyak nol |
| `STAGES` | daftar tahap BO: `{"name", "objective": {"column", "goal": "min"\|"max"}, "constraints": [{"column", "op", "value"}], "advance_when": [...]}`. Tahap pindah otomatis bila ada sampel yang memenuhi constraint tahap berikutnya (atau `advance_when`) |
| `FOCI` | `{nama: {"objective", "constraints"}}` fokus manual untuk `--focus nama` |
| `COMPOSITES`, `USE_COMPOSITES` | model turunan, mis. `{"gain_fr_ieee_dbi": [("d_peak_fr_dbi", 1.0, "none"), ("eta_rad_fr", 10.0, "log10")]}` = D + 10 log10(eta); aktifkan dengan `USE_COMPOSITES = True` atau `--composite` |
| `features(df, d)` | hook opsional: tambah kolom turunan ke dataframe (bawaan: fitur kurva S11, bagian 4). Hapus bila tidak perlu |
| `DISCRETE`, `DERIVED` | rencana untuk parameter diskret dan turunan; belum dipakai BO |
| `mock_response(p, f)` | opsional: respons buatan untuk uji tanpa CST (`tools/mock_run.py`); bukan fisika antena |

## 2. Kamus `CST` (sisi simulasi dan laporan)

`CST = {...}` di file desain dibaca oleh `cstopt/cst/config.py` dan mengisi konstanta di `cstopt/cst/export.py` sebelum simulasi. Kunci yang tidak diberikan memakai
nilai bawaan export (kolom kanan, nilai U-Slot), jadi **desain baru harus mengisi semuanya**.

| Kunci | Konstanta di export | Bawaan export | Fungsi |
|---|---|---|---|
| `band_ghz` | `BAND_GHZ` | (3.3, 3.7) | pita untuk `band_cover_pct`, `feasible_*`, dan penilaian fr |
| `rl_limit_db` | `RL_LIMIT_DB` | -10.0 | batas RL untuk `bw_mhz`, cakupan, `feasible_*` |
| `f0_ghz` | `F0_GHZ` | 3.5 | frekuensi monitor utama; dasar `s11_at_f0_db` dan `gain_ieee_dbi` |
| `monitors_ghz` | `MON_START`, `MON_STOP`, `MON_STEP` | (2.5, 4.5, 0.25) | monitor farfield; **harus sama** dengan `FF_F_START/STOP/STEP` di macro |
| `bw_min_mhz` | `BW_MIN_MHZ` | 200.0 | ambang BW untuk `feasible_*`, `qc`, `report`, `pareto` |
| `gain_min_dbi` | `GAIN_MIN_DBI` | 5.0 | ambang gain untuk `feasible_all`, `report`, `pareto` |

Konstanta lain di `cstopt/cst/export.py` (global, bukan per desain): `EDGE_TOL_GHZ = 0.05` (fr sedekat ini dengan tepi sapuan ditandai `fr_edge_flag`),
`S11_PATH`, `EFF_RAD_PATH`, `EFF_TOT_PATH` (jalur hasil di CST), `FF_FILES` (berkas farfield CLI lama). Nilai ambang `bw_min_mhz` dan `gain_min_dbi` memengaruhi
**kolom `feasible_*` yang tertulis saat simulasi**; mengubahnya kemudian tidak mengubah baris lama (hitung ulang dari kolom data bila perlu).

## 3. Kolom `batch_lhs.csv`

Satu baris per sampel. Keluarannya dibuat oleh `cstopt/cst/export.py`; ringkasan berikut, rumus rinci ada di docstring modul itu.

| Kolom | Arti |
|---|---|
| `sample_id`, `run_id`, `timestamp` | id sampel, id run CST, waktu simulasi |
| (parameter) | satu kolom per `PARAM_NAMES`; urutannya mengikuti file desain |
| `fr_ghz` | frekuensi resonansi: frekuensi minimum kurva S11 |
| `rl_min_db` | nilai minimum S11 (dB) |
| `vswr` | VSWR pada minimum S11 |
| `bw_mhz` | lebar pita S11 <= `RL_LIMIT_DB` di sekitar minimum global (MHz); 0 bila RL minimum di atas batas |
| `band_cover_pct` | persentase frekuensi di dalam `band_ghz` dengan S11 <= batas |
| `s11_at_f0_db` | S11 pada `f0_ghz` |
| `fr_edge_flag` | 1 bila fr berada dalam `EDGE_TOL_GHZ` dari tepi sapuan frekuensi (hasil kurang andal) |
| `eta_rad`, `eta_tot` | efisiensi radiasi dan total pada monitor utama |
| `eta_rad_fr` | efisiensi radiasi di fr (diinterpolasi dari kurva efisiensi multi titik) |
| `f_mon_fr_ghz`, `eta_rad_mon`, `eta_tot_mon` | monitor terdekat dengan fr, dan efisiensi di monitor itu |
| `n_eff_points` | jumlah titik kurva efisiensi (= jumlah monitor) |
| `d_peak_dbi`, `d_boresight_dbi`, `theta_peak_deg` | directivity puncak dan boresight, arah puncak (monitor utama) |
| `d_peak_fr_dbi`, `theta_peak_fr_deg` | directivity puncak dan arahnya pada monitor terdekat fr |
| `gain_ieee_dbi`, `gain_real_dbi` | D puncak + 10 log10(eta_rad) dan + 10 log10(eta_tot) pada monitor utama |
| `gain_fr_ieee_dbi`, `gain_fr_real_dbi` | idem pada monitor terdekat fr (yang dipakai BO dan laporan) |
| `feasible_wo_gain` | 1 bila fr di `band_ghz`, `rl_min_db <= RL_LIMIT_DB`, dan `bw_mhz >= BW_MIN_MHZ` |
| `feasible_all` | `feasible_wo_gain` dan gain (fr) >= `GAIN_MIN_DBI` |
| `hs`, `Wf`, ... | parameter ekstra (`EXTRA_BASE`), bila dipakai |

Berkas per sampel: `curves/s11_sample{id}.csv` (frekuensi GHz, S11 dB), `eff/eff_sample{id}.csv` (efisiensi per monitor), `ff/` (farfield mentah).

## 4. Fitur turunan dari kurva S11

Dihitung otomatis saat data dimuat (hook `features`), tidak tertulis di CSV; butuh `curves/`. Bila kurva sampel hilang, fiturnya NaN dan dicetak peringatan.

| Fitur | Arti |
|---|---|
| `rl_band_min_db` | S11 terbaik di dalam `BAND_GHZ` (makin negatif makin baik); selalu terdefinisi dan mulus |
| `rl_band_max_db`, `rl_band_mean_db` | S11 terburuk dan rata-rata di dalam pita |
| `n_dips` | jumlah dip (minimum lokal) dengan S11 <= -6 dB |
| `dip_dist_ghz` | jarak dip terdekat ke pita (0 bila ada dip di dalam pita) |
| `dip_nearest_db` | S11 di dip terdekat itu |

## 5. Nilai bawaan opsi CLI

| Perintah | Bawaan penting |
|---|---|
| `lhs` | `-n 80`, `--seed 42`, `--oversample 3.0` |
| `train` | `--kernel rbf`, `--test-size 0.2`, `--cv 5`, `--restarts 5`, `--seed 0` |
| `suggest` | `-q 5`, `--kernel rbf`, `--pool 32768`, `--xi 0.01`, `--restarts 5`, `--spread 0.3`, `--seed 0` |
| `validate` | `--batch 5`, `--restarts 2`, `--kernel rbf`, `--seed 0` |
| `sensitivity` | `--n 2048` (sampel dasar Sobol; pangkat 2), `--restarts 2` |
| `backtest` | `--restarts 2`, `--adapt-every 5` |
| `bounds` | `--widen 0.2` |
| `autorun` | `--bounds-check warn`, `--bounds-frac 0.02`, `--train-restarts 2` |
| `report` | `--min-yield 90` |

Opsi lengkap dan terkini selalu dari `py main.py <perintah> -h`.

## 6. Berkas keluaran dan kode keluar

| Berkas | Dibuat oleh | Isi |
|---|---|---|
| `data/<RUN>/batch_lhs.csv` | `run` | dataset (bagian 3) |
| `data/<RUN>/samples/lhs_samples.csv` | `lhs` | sampel awal |
| `data/<RUN>/samples/bo_candidates.csv`, `bo_candidates_report.csv` | `suggest` | kandidat BO; laporan memuat prediksi mean dan std semua target |
| `data/<RUN>/samples/region_state.json` | `suggest --region-adapt` | keadaan trust region |
| `data/<RUN>/bounds_override.json` | `bounds --apply/--set` | rentang yang dioverride; dihapus oleh `bounds --reset` |
| `data/<RUN>/auto_run_log.csv` | `autorun` | kolom: `batch, waktu, n_sampel, n_feasible, nilai_terbaik, id_terbaik, n_baru, durasi_detik` |
| `data/<RUN>/models/gpr_models.joblib`, `gpr_metrics.csv`, `gpr_sensitivity.csv` | `train` | model, metrik, dan sensitivitas ARD ringkas |
| `data/<RUN>/models/ei_history.csv`, `backtest.csv` | `suggest`, `backtest` | riwayat EI per putaran (konvergensi); hasil backtest |
| `data/<RUN>/models/forward_validation.csv`, `pof_compare.csv` | `validate` | prediksi per sampel uji; perbandingan PoF |
| `data/<RUN>/models/sensitivity_ard.csv`, `sensitivity_sobol.csv` | `sensitivity` | relevansi ARD, indeks Sobol |
| `data/<RUN>/figures/*.png` | `train`, `suggest --report`, `validate`, `sensitivity`, `backtest` | gambar |
| `data/_compare/` atau `data/_report_<run>/` | `pareto`, `report` | `report.md`, gambar, `pareto_front.csv` |

Kode keluar `autorun`: 0 selesai, 1 langkah gagal, 3 sampel tidak bertambah, 4 parameter menempel batas (`--bounds-check stop`), 130 Ctrl+C.
Kode keluar perintah lain: 0 sukses, 1 galat data atau file tidak ada, 2 perintah atau modul tidak tersedia (mis. `run` tanpa paket CST).
