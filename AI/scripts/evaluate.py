#!/usr/bin/env python
"""Evaluasi CNN dan SVM pada TEST set independen (satu-satunya skrip yang membaca split 'test').

Menolak berjalan bila: test < 30 sampel atau ada kelas < 10 sampel, split berubah sejak training (hash berbeda),
atau ada grup yang bocor lintas split. Semua angka dihitung dari prediksi nyata; tidak ada angka bawaan.
Keluaran: evaluation/results/<run_id>/{results.json, REPORT.md, confusion_*.png}
"""
from __future__ import annotations

import argparse
import os
import platform
import statistics
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cnn as cnnlib  # noqa: E402
import features as F  # noqa: E402
from common import DEFAULT_CONFIDENCE_THRESHOLD, add_path_args, class_counts, dump_json, load_class_slugs, normalize, now_iso, paths_from, preprocess_path, read_splits, sha256_file  # noqa: E402


def check_split_integrity(paths, slugs, min_test=10):
    df = read_splits(paths, ("train", "val", "test"))
    g = df.groupby("eff_group")["split"].nunique()
    if (g > 1).any():
        raise SystemExit("KEBOCORAN: ada grup efektif pada lebih dari satu split.")
    test = df[df["split"] == "test"]
    per = class_counts(test, slugs)
    if len(test) < 30 or min(per.values()) < min_test:
        raise SystemExit(f"Test set tidak memenuhi syarat (>=30 total, >={min_test}/kelas): {per}")
    return df, test, per


def cnn_predict(model, meta, arrs, pre_ms):
    probs, inf_ms = [], []
    with torch.no_grad():
        model(torch.zeros(1, 3, meta["img_size"], meta["img_size"]))  # warm-up
        for arr in arrs:
            t = time.perf_counter()
            x = torch.from_numpy(normalize(arr, meta["mean"], meta["std"])).unsqueeze(0)
            p = torch.softmax(model(x), 1)[0].numpy()
            inf_ms.append((time.perf_counter() - t) * 1000)
            probs.append(p)
    return np.stack(probs), inf_ms


def svm_predict(pipe, arrs):
    probs, feat_ms, pred_ms = [], [], []
    for arr in arrs:
        t = time.perf_counter()
        f = F.extract(arr)
        feat_ms.append((time.perf_counter() - t) * 1000)
        t = time.perf_counter()
        probs.append(pipe.predict_proba(f[None])[0])
        pred_ms.append((time.perf_counter() - t) * 1000)
    return np.stack(probs), [a + b for a, b in zip(feat_ms, pred_ms)], {"feature_extraction_ms_mean": float(np.mean(feat_ms)), "predict_ms_mean": float(np.mean(pred_ms))}


def metrics(y, pred, probs, slugs, files, extra, confidence_threshold=DEFAULT_CONFIDENCE_THRESHOLD):
    pr, rc, f1, sup = precision_recall_fscore_support(y, pred, labels=range(len(slugs)), zero_division=0)
    wrong = [{"filepath": files[i], "true": slugs[y[i]], "predicted": slugs[pred[i]], "confidence": round(float(probs[i][pred[i]]), 4)} for i in range(len(y)) if y[i] != pred[i]]
    accepted = probs.max(axis=1) >= confidence_threshold
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "precision_macro": float(pr.mean()), "recall_macro": float(rc.mean()), "macro_f1": float(f1_score(y, pred, average="macro", zero_division=0)),
        "confidence_threshold": float(confidence_threshold),
        "coverage": float(accepted.mean()),
        "abstained": int((~accepted).sum()),
        "accepted_accuracy": float(accuracy_score(y[accepted], pred[accepted])) if accepted.any() else None,
        "per_class": {s: {"precision": float(pr[i]), "recall": float(rc[i]), "f1": float(f1[i]), "support": int(sup[i])} for i, s in enumerate(slugs)},
        "confusion_matrix": confusion_matrix(y, pred, labels=range(len(slugs))).tolist(),
        "misclassified": wrong, "n_misclassified": len(wrong), **extra,
    }


def plot_cm(cm, slugs, title, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(4.8, 4.2))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(slugs)), slugs, rotation=30, ha="right"); ax.set_yticks(range(len(slugs)), slugs)
    ax.set_xlabel("Prediksi"); ax.set_ylabel("Sebenarnya"); ax.set_title(title, fontsize=10)
    for i in range(len(slugs)):
        for j in range(len(slugs)):
            ax.text(j, i, cm[i][j], ha="center", va="center", color="white" if cm[i][j] > np.max(cm) / 2 else "black")
    fig.tight_layout(); fig.savefig(out, dpi=140); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--cnn", action="append", default=[], metavar="NAMA=PATH", help="boleh berulang (mis. frozen=..., finetune=...)")
    ap.add_argument("--svm", type=Path)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--selected-by-val", default=None, help="nama model yang dipilih berdasarkan validasi (dicatat pada laporan)")
    ap.add_argument("--label", default="", help="catatan label eksperimen, mis. 'SMOKE TEST' atau 'eksperimen frozen vs finetune'")
    a = ap.parse_args()
    paths = paths_from(a)
    slugs = load_class_slugs(paths.categories)
    _, test, per = check_split_integrity(paths, slugs)
    splits_sha = sha256_file(paths.splits)
    run_id = a.run_id or time.strftime("%Y%m%d-%H%M%S")
    out = paths.eval_dir / "results" / run_id
    out.mkdir(parents=True, exist_ok=True)

    pre, arrs = [], []
    for fp in test["filepath"]:
        arr, ms = preprocess_path(paths.raw / fp)
        arrs.append(arr); pre.append(ms)
    y = test["label"].map(slugs.index).values
    files = test["filepath"].tolist()
    env = {"cpu_count": os.cpu_count(), "torch_threads": torch.get_num_threads(), "platform": platform.platform(), "device": "cpu", "torch": str(torch.__version__)}
    res = {"run_id": run_id, "created_at": now_iso(), "label": a.label, "classes": slugs, "test_counts": per, "n_test": len(test), "splits_sha256": splits_sha,
           "preprocess_ms_mean": float(np.mean(pre)), "preprocess_ms_median": float(statistics.median(pre)), "environment": env,
           "selected_by_validation": a.selected_by_val, "models": {}}

    for spec in a.cnn:
        name, p = spec.split("=", 1) if "=" in spec else (Path(spec).stem, spec)
        model, meta = cnnlib.load_checkpoint(p)
        if meta["classes"] != slugs:
            raise SystemExit(f"Kelas checkpoint {name} {meta['classes']} != konfigurasi {slugs}")
        if meta["splits_sha256"] != splits_sha:
            raise SystemExit(f"Checkpoint '{name}' dilatih dengan split berbeda (hash tidak cocok). Latih ulang atau gunakan split yang sama.")
        probs, ms = cnn_predict(model, meta, arrs, pre)
        res["models"][f"cnn:{name}"] = metrics(y, probs.argmax(1), probs, slugs, files, {
            "model_version": meta["model_version"], "arch": meta["arch"], "mode": meta["mode"], "weights_source": meta["weights_source"], "val_metrics": meta["val_metrics"],
            "inference_ms_mean": float(np.mean(ms)), "inference_ms_median": float(statistics.median(ms))},
            float(meta.get("confidence_threshold", DEFAULT_CONFIDENCE_THRESHOLD)))
    if a.svm:
        d = joblib.load(a.svm)
        meta = d["meta"]
        if meta["classes"] != slugs or meta["splits_sha256"] != splits_sha:
            raise SystemExit("SVM tidak cocok dengan kelas/split saat ini.")
        probs, ms, parts = svm_predict(d["pipeline"], arrs)
        res["models"]["svm"] = metrics(y, probs.argmax(1), probs, slugs, files, {
            "model_version": meta["model_version"], "best_params": meta["best_params"], "val_metrics": meta["val_metrics"],
            "inference_ms_mean": float(np.mean(ms)), "inference_ms_median": float(statistics.median(ms)), **parts},
            float(meta.get("confidence_threshold", DEFAULT_CONFIDENCE_THRESHOLD)))
    if not res["models"]:
        raise SystemExit("Tidak ada model untuk dievaluasi (--cnn/--svm).")

    for name, m in res["models"].items():
        plot_cm(np.array(m["confusion_matrix"]), slugs, f"{name} (n={len(y)})", out / f"confusion_{name.replace(':', '_')}.png")
    dump_json(out / "results.json", res)

    L = [f"# Laporan Evaluasi AI — {run_id}", ""]
    if a.label:
        L += [f"> **{a.label}**", ""]
    L += [f"Dibuat: {res['created_at']} · Test: {len(test)} sampel · per kelas: {per} · lingkungan: {env['cpu_count']} CPU, {env['device']}, torch {env['torch']}", "",
          f"Waktu preprocessing (muat+resize) rata-rata: {res['preprocess_ms_mean']:.1f} ms/gambar (median {res['preprocess_ms_median']:.1f}).", ""]
    if a.selected_by_val:
        L += [f"Model terpilih berdasarkan **validasi**: `{a.selected_by_val}` (test tidak dipakai memilih).", ""]
    L += ["| Model | Accuracy | Precision (macro) | Recall (macro) | Macro-F1 | Coverage | Abstain | Inferensi ms (rata2) | Salah / total |", "|---|---|---|---|---|---|---|---|---|"]
    for n, m in res["models"].items():
        L.append(f"| {n} | {m['accuracy']:.3f} | {m['precision_macro']:.3f} | {m['recall_macro']:.3f} | {m['macro_f1']:.3f} | {m['coverage']:.3f} | {m['abstained']} | {m['inference_ms_mean']:.1f} | {m['n_misclassified']}/{len(y)} |")
    for n, m in res["models"].items():
        accepted_accuracy = "tidak ada prediksi diterima" if m["accepted_accuracy"] is None else f"{m['accepted_accuracy']:.3f}"
        L += ["", f"## {n}", f"Versi: `{m['model_version']}`", "",
              f"Ambang confidence: {m['confidence_threshold']:.2f} · coverage: {m['coverage']:.3f} · abstain: {m['abstained']} · akurasi prediksi diterima: {accepted_accuracy}",
              "", "Per kelas (prediksi kandidat sebelum abstention):", "", "| Kelas | Precision | Recall | F1 | Jumlah uji |", "|---|---|---|---|---|"]
        L += [f"| {s} | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | {v['support']} |" for s, v in m["per_class"].items()]
        L += ["", "Confusion matrix (baris=sebenarnya, kolom=prediksi):", "", "```"] + [f"{slugs[i]:>14} " + " ".join(f"{c:4d}" for c in row) for i, row in enumerate(m["confusion_matrix"])] + ["```"]
        L += ["", f"Contoh salah klasifikasi ({min(10, m['n_misclassified'])} dari {m['n_misclassified']}):", ""]
        L += [f"- `{w['filepath']}`: benar **{w['true']}**, diprediksi **{w['predicted']}** (conf {w['confidence']})" for w in m["misclassified"][:10]] or ["- (tidak ada)"]
    (out / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Evaluasi selesai -> {out}")
    for n, m in res["models"].items():
        print(f"  {n}: acc {m['accuracy']:.3f} macroF1 {m['macro_f1']:.3f}")


if __name__ == "__main__":
    main()
