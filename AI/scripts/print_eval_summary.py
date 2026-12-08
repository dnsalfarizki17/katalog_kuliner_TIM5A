#!/usr/bin/env python
"""Skrip evaluasi read-only untuk menampilkan ringkasan metrik CNN (MobileNetV2) & SVM di terminal.

Memuat checkpoint nyata (AI/models/cnn.pt dan AI/models/svm.joblib) tanpa mengubah bobot
dan mengevaluasinya pada 30 data uji independen (split 'test' di AI/dataset/splits.csv).
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_recall_fscore_support

AI_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_ROOT))
sys.path.insert(0, str(AI_ROOT / "scripts"))

import cnn as cnnlib  # noqa: E402
from common import DEFAULT_CONFIDENCE_THRESHOLD, add_path_args, load_class_slugs, paths_from, preprocess_path, sha256_file  # noqa: E402
from evaluate import check_split_integrity, cnn_predict, svm_predict  # noqa: E402


def _print_model_report(title: str, model_version: str, y_true: np.ndarray, probs: np.ndarray, slugs: list[str], inf_ms: list[float], pre_ms: list[float], extra_note: str = "") -> None:
    pred = probs.argmax(1)
    acc = accuracy_score(y_true, pred)
    pr, rc, f1, _ = precision_recall_fscore_support(y_true, pred, labels=range(len(slugs)), zero_division=0)
    macro_f1 = f1_score(y_true, pred, average="macro", zero_division=0)
    weighted_f1 = f1_score(y_true, pred, average="weighted", zero_division=0)
    cm = confusion_matrix(y_true, pred, labels=range(len(slugs)))

    print("=" * 78)
    print(f"EVALUASI MODEL: {title}")
    print("=" * 78)
    print(f"Model Version       : {model_version}")
    if extra_note:
        print(f"Detail Arsitektur   : {extra_note}")
    print(f"Jumlah Data Uji     : {len(y_true)} citra (10 per kelas)")
    print(f"Accuracy            : {acc * 100:.2f}% ({acc:.4f})")
    print(f"Macro Precision     : {pr.mean() * 100:.2f}% ({pr.mean():.4f})")
    print(f"Macro Recall        : {rc.mean() * 100:.2f}% ({rc.mean():.4f})")
    print(f"Macro F1-Score      : {macro_f1 * 100:.2f}% ({macro_f1:.4f})")
    print(f"Weighted F1-Score   : {weighted_f1 * 100:.2f}% ({weighted_f1:.4f})")
    print(f"Waktu Inferensi     : {np.mean(inf_ms):.2f} ms/citra (median {statistics.median(inf_ms):.2f} ms | preprocess {np.mean(pre_ms):.2f} ms)")
    print("-" * 78)
    print("Classification Report per Kelas:")
    print(classification_report(y_true, pred, labels=range(len(slugs)), target_names=slugs, digits=4, zero_division=0))
    print("Confusion Matrix (Baris = Aktual, Kolom = Prediksi):")
    header = " " * 24 + " ".join(f"{s[:12]:>12}" for s in slugs)
    print(header)
    for i, row in enumerate(cm):
        print(f"{slugs[i]:<24}" + " ".join(f"{int(v):>12d}" for v in row))
    print()


def main() -> None:
    ap = argparse.ArgumentParser(description="Cetak ringkasan evaluasi read-only model CNN & SVM pada split test.")
    add_path_args(ap)
    ap.add_argument("--model", choices=("cnn", "svm", "all"), default="all", help="Pilih model yang dievaluasi: cnn, svm, atau all")
    ap.add_argument("--cnn-path", type=Path, default=AI_ROOT / "models" / "cnn.pt")
    ap.add_argument("--svm-path", type=Path, default=AI_ROOT / "models" / "svm.joblib")
    args = ap.parse_args()

    paths = paths_from(args)
    slugs = load_class_slugs(paths.categories)
    _, test_df, per_class = check_split_integrity(paths, slugs)
    splits_sha = sha256_file(paths.splits)

    arrs, pre_ms = [], []
    for fp in test_df["filepath"]:
        arr, ms = preprocess_path(paths.raw / fp)
        arrs.append(arr)
        pre_ms.append(ms)
    y_true = test_df["label"].map(slugs.index).to_numpy()

    print(f"Dataset Test        : {len(y_true)} citra | Distribusi: {per_class} | CPU: {os.cpu_count()}")
    print(f"Split SHA-256       : {splits_sha[:16]}... (read-only verification)")

    if args.model in ("cnn", "all"):
        model, meta = cnnlib.load_checkpoint(args.cnn_path)
        if meta["classes"] != slugs or meta["splits_sha256"] != splits_sha:
            raise SystemExit("Checkpoint CNN tidak cocok dengan kelas atau hash split test saat ini.")
        probs, inf_ms = cnn_predict(model, meta, arrs, pre_ms)
        _print_model_report(
            "CNN Transfer Learning (MobileNetV2)",
            meta["model_version"],
            y_true,
            probs,
            slugs,
            inf_ms,
            pre_ms,
            extra_note=f"arch={meta.get('arch')} | mode={meta.get('mode')} | threshold={meta.get('confidence_threshold', DEFAULT_CONFIDENCE_THRESHOLD)}",
        )

    if args.model in ("svm", "all"):
        bundle = joblib.load(args.svm_path)
        meta = bundle["meta"]
        if meta["classes"] != slugs or meta["splits_sha256"] != splits_sha:
            raise SystemExit("Model SVM tidak cocok dengan kelas atau hash split test saat ini.")
        probs, inf_ms, parts = svm_predict(bundle["pipeline"], arrs)
        _print_model_report(
            "SVM Baseline (HSV + GLCM + LBP)",
            meta["model_version"],
            y_true,
            probs,
            slugs,
            inf_ms,
            pre_ms,
            extra_note=f"feature_ms={parts['feature_extraction_ms_mean']:.2f} ms + predict_ms={parts['predict_ms_mean']:.2f} ms | params={meta.get('best_params')}",
        )


if __name__ == "__main__":
    main()
