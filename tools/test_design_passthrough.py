"""Uji regresi untuk desain selain bawaan (tanpa CST):  py tools/test_design_passthrough.py

Memeriksa perbaikan yang dibuat saat alat dicoba pada desain lain (eshape_fr4):
  1. autorun dan GUI meneruskan --design ke langkah `run` (dulu `run` memakai desain bawaan dan gagal membaca kolom sampel).
  2. prepare_out_csv tidak memindahkan CSV hasil diam diam bila header berbeda, dan menghapus file kosong (0 byte).
  3. status tidak crash bila batch_lhs.csv kosong.
  4. curves memakai folder data milik desain yang dipilih, bukan milik desain bawaan.
  5. load_samples membaca kolom parameter desain yang dipilih.
"""
import csv
import os
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
for m in ("cst", "cst.interface", "cst.results"):          # modul CST tiruan agar cstopt.cst.batch bisa diimpor tanpa CST
    sys.modules.setdefault(m, types.ModuleType(m))
sys.modules["cst"].interface = sys.modules["cst.interface"]
sys.modules["cst"].results = sys.modules["cst.results"]

from cstopt import autorun, loader, paths, status          # noqa: E402
from cstopt.cst import batch, config as cfg                # noqa: E402
from cstopt.cst import export as ed                        # noqa: E402
from cstopt.gui import commands as cmd                     # noqa: E402

FAILS = []
DESIGN = "eshape_fr4"


def check(name, cond):
    print(("  [OK]    " if cond else "  [GAGAL] ") + name)
    if not cond:
        FAILS.append(name)


def main():
    if DESIGN not in paths.list_designs():
        print(f"desain {DESIGN} tidak ada; uji dilewati")
        return 0

    # 1. --design diteruskan ke run
    args = autorun.build_parser().parse_args(["--design", DESIGN, "--batches", "1"])
    argv = autorun.Ctx(args, []).run_argv("x.csv")
    check("autorun: run_argv memuat --design", "--design" in argv and DESIGN in argv)
    check("GUI: run_batch memuat --design", "--design" in cmd.run_batch("s.csv", True, 0, None, DESIGN))
    check("GUI: run_probe memuat --design", "--design" in cmd.run_probe(None, DESIGN))
    check("GUI: run_check memuat --design", "--design" in cmd.run_check("s.csv", None, DESIGN))

    # 5. kolom parameter desain terpilih
    cfg.configure(DESIGN, batch)
    mod = loader.load_design_module(DESIGN)
    tmp = tempfile.mkdtemp()
    sp = os.path.join(tmp, "s.csv")
    with open(sp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id"] + list(mod.PARAM_NAMES))
        w.writerow([1] + [mod.BASE_PARAMS[k] for k in mod.PARAM_NAMES])
    check("load_samples: membaca kolom desain terpilih", len(batch.load_samples(sp)) == 1)

    # 2. prepare_out_csv
    p = os.path.join(tmp, "batch_lhs.csv")
    open(p, "w").close()
    check("prepare_out_csv: file kosong dihapus", batch.prepare_out_csv(p) and not os.path.exists(p))
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("a,b\n1,2\n")
    check("prepare_out_csv: header beda -> berhenti", batch.prepare_out_csv(p) is False)
    check("prepare_out_csv: file lama tidak diubah", open(p, encoding="utf-8").read() == "a,b\n1,2\n")
    check("prepare_out_csv: --replace-old-csv memindahkan file", batch.prepare_out_csv(p, True) and not os.path.exists(p)
          and any("_lama_" in f for f in os.listdir(tmp)))
    with open(p, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow(ed.FIELDS)
    check("prepare_out_csv: header cocok -> lanjut", batch.prepare_out_csv(p) is True)

    # 3. status dengan dataset kosong
    empty = os.path.join(tmp, "kosong.csv")
    open(empty, "w").close()
    old = mod.DATASET_CSV
    mod.DATASET_CSV = empty
    try:
        status.summary(DESIGN)
        ok = True
    except Exception as e:                                   # noqa: BLE001
        print("   ", type(e).__name__, e)
        ok = False
    finally:
        mod.DATASET_CSV = old
    check("status: dataset 0 byte tidak membuat crash", ok)

    # 4. curves memakai folder desain terpilih
    check("curves: folder data mengikuti --design", loader.default_run_name(DESIGN) == mod.RUN_NAME)
    src = open(os.path.join(ROOT, "cstopt", "qc", "curves.py"), encoding="utf-8").read()
    check("curves.py: default_run_name menerima args.design", "default_run_name(args.design)" in src)

    print("\nSEMUA LULUS" if not FAILS else f"\nGAGAL: {FAILS}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
