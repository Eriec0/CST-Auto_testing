# Riwayat perubahan

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/); penomoran versi mengikuti [Semantic Versioning](https://semver.org/lang/id/).

## [1.1.0] - 2026-11-29

### Diperbaiki
- `autorun` dan tombol GUI (Probe, Check, Batch) kini meneruskan `--design` ke langkah `run`. Sebelumnya `run` memakai desain bawaan pada desain lain
  dan gagal dengan `Kolom parameter tidak ada di ...`; pada kasus tertentu nilai `feasible_*` dihitung dengan pita dan ambang desain yang salah.
- `run` tidak lagi memindahkan `batch_lhs.csv` secara diam diam bila header berbeda: proses berhenti dan menampilkan kolom yang berbeda.
  File kosong (0 byte) dihapus otomatis, dan header ditulis ke disk segera. Opsi baru `--replace-old-csv` untuk memulai CSV baru dengan menyimpan yang lama.
- `status` tidak lagi crash (`EmptyDataError`) bila `batch_lhs.csv` kosong.
- `curves` memakai folder data milik desain yang dipilih, bukan desain bawaan (sebelumnya membandingkan kurva run lain dengan konfigurasi desain terpilih).
- `sensitivity` tidak lagi crash pada desain yang namanya memuat `fr4` tetapi tidak punya parameter U-Slot (pembanding temuan lama kini dilewati).
- `run` tanpa `--design` mengikuti project CST yang terdeteksi bila namanya cocok persis dengan `RUN_NAME` sebuah desain.
- Tabel kandidat di GUI menampilkan kolom parameter desain aktif, bukan hanya parameter U-Slot.

### Ditambahkan
- Dokumentasi: README baru, `docs/panduan_pemakaian.md`, `docs/panduan_ml.md`, `docs/referensi_konfigurasi.md`.
- `tools/test_design_passthrough.py`: uji regresi untuk perbaikan di atas (tanpa CST).
- Lisensi MIT.

## [1.0.0]

Rilis awal: alur LHS, simulasi batch CST, GPR, Constrained BO, QC, validasi, sensitivitas, laporan otomatis, dan GUI; desain U-Slot + DGS Dumbbell (FR-4 dan RO4350B) dan demonstrasi patch E.
