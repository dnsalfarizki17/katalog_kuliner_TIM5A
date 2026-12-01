#!/usr/bin/env python
"""Eksperimen terkontrol: CNN frozen vs fine-tuned (arsitektur, split, seed, preprocessing SAMA; hanya mode yang berbeda).

Pemilihan model akhir memakai macro-F1 VALIDASI. Test hanya dipakai evaluate.py untuk melaporkan kedua lengan.
Memerlukan bobot pralatih LOKAL (--weights-path) karena frozen tanpa bobot pralatih tidak bermakna.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import add_path_args, dump_json, now_iso, paths_from  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--arch", default="resnet18", choices=["resnet18", "mobilenet_v3_small", "mobilenet_v2", "efficientnet_b0"])
    ap.add_argument("--weights-path", type=Path, required=True)
    ap.add_argument("--weights-source", required=True)
    ap.add_argument("--norm", choices=["train", "imagenet"], default="train", help="diteruskan ke train_cnn.py untuk KEDUA lengan")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    paths = paths_from(a)
    base = ["--data-root", str(a.data_root), "--models-dir", str(a.models_dir), "--categories", str(a.categories)]
    exp = paths.models_dir / "experiments"
    ck = {}
    for mode in ("frozen", "finetune"):
        out = exp / f"cnn_{a.arch}_{mode}.pt"
        subprocess.run([sys.executable, str(HERE / "train_cnn.py"), *base, "--arch", a.arch, "--mode", mode, "--weights-path", str(a.weights_path),
                        "--weights-source", a.weights_source, "--epochs", str(a.epochs), "--seed", str(a.seed), "--norm", a.norm, "--out", str(out)], check=True)
        ck[mode] = (out, torch.load(out, map_location="cpu", weights_only=True)["meta"])
    sel = max(ck, key=lambda m: ck[m][1]["val_metrics"]["macro_f1"])
    summary = {"created_at": now_iso(), "arch": a.arch, "seed": a.seed, "controlled_variable": "mode (frozen vs finetune)", "normalization": a.norm, "weights_source": a.weights_source,
               "validation": {m: ck[m][1]["val_metrics"] for m in ck}, "selected_by_validation": sel}
    dump_json(exp / "experiment_summary.json", summary)
    print("Terpilih (validasi):", sel, summary["validation"])
    print(f"Catatan: checkpoint terpilih TIDAK otomatis dipakai aplikasi. Salin {ck[sel][0]} ke {paths.models_dir / 'cnn.pt'} lalu panggil POST /reload pada AI service.")
    cmd = [sys.executable, str(HERE / "evaluate.py"), *base, "--eval-dir", str(a.eval_dir), "--label", f"eksperimen terkontrol frozen vs finetune ({a.arch})",
           "--selected-by-val", sel, "--run-id", f"experiment-{a.arch}"]
    for m in ck:
        cmd += ["--cnn", f"{m}={ck[m][0]}"]
    svm = paths.models_dir / "svm.joblib"
    if svm.exists():
        cmd += ["--svm", str(svm)]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
