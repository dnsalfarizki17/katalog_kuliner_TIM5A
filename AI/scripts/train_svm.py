#!/usr/bin/env python
"""Latih SVM pembanding (histogram warna HSV + GLCM). Split SAMA dengan CNN; hanya train & val dibaca.
Hyperparameter dipilih dengan macro-F1 pada VALIDASI (PredefinedSplit); model akhir di-fit pada train saja."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, PredefinedSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import features as F  # noqa: E402
from common import DEFAULT_CONFIDENCE_THRESHOLD, add_path_args, class_counts, dataset_provenance, dump_json, load_class_slugs, now_iso, paths_from, preprocess_path, read_splits, sha256_file  # noqa: E402


def featurize(paths, df):
    X = np.stack([F.extract(preprocess_path(paths.raw / fp)[0]) for fp in df["filepath"]])
    return X


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    paths = paths_from(a)
    out = a.out or paths.models_dir / "svm.joblib"
    slugs = load_class_slugs(paths.categories)
    df = read_splits(paths, ("train", "val"))
    tr, va = df[df["split"] == "train"], df[df["split"] == "val"]
    print("train:", class_counts(tr, slugs), "| val:", class_counts(va, slugs))
    t0 = time.time()
    Xtr, Xva = featurize(paths, tr), featurize(paths, va)
    ytr, yva = tr["label"].map(slugs.index).values, va["label"].map(slugs.index).values
    X, y = np.vstack([Xtr, Xva]), np.concatenate([ytr, yva])
    ps = PredefinedSplit(np.concatenate([-np.ones(len(ytr)), np.zeros(len(yva))]))
    pipe = make_pipeline(StandardScaler(), SVC(kernel="rbf", probability=True, class_weight="balanced", random_state=a.seed))
    grid = {"svc__C": [0.1, 1, 10, 100], "svc__gamma": ["scale", 0.001, 0.01]}
    gs = GridSearchCV(pipe, grid, scoring="f1_macro", cv=ps, refit=False, n_jobs=1)
    gs.fit(X, y)
    best = gs.best_params_
    pipe.set_params(**best)
    pipe.fit(Xtr, ytr)  # fit akhir pada TRAIN saja; validasi tetap independen
    pv = pipe.predict(Xva)
    pv_probs = pipe.predict_proba(Xva)
    accepted = pv_probs.max(axis=1) >= DEFAULT_CONFIDENCE_THRESHOLD
    val = {
        "accuracy": float(accuracy_score(yva, pv)),
        "macro_f1": float(f1_score(yva, pv, average="macro", zero_division=0)),
        "confidence_threshold": DEFAULT_CONFIDENCE_THRESHOLD,
        "coverage": float(accepted.mean()),
        "abstained": int((~accepted).sum()),
        "accepted_accuracy": float(accuracy_score(yva[accepted], pv[accepted])) if accepted.any() else None,
        "confusion_matrix": confusion_matrix(yva, pv, labels=range(len(slugs))).tolist(),
        "classification_report": classification_report(
            yva, pv, labels=range(len(slugs)), target_names=slugs, output_dict=True, zero_division=0,
        ),
    }
    splits_sha = sha256_file(paths.splits)
    meta = {
        "kind": "svm", "classes": slugs, "features": F.FEATURE_SPEC, "n_features": F.N_FEATURES, "best_params": {k: (v if not isinstance(v, np.generic) else v.item()) for k, v in best.items()},
        "grid": grid, "val_metrics": val, "seed": a.seed, "splits_sha256": splits_sha, "sklearn_version": sklearn.__version__, "created_at": now_iso(),
        "confidence_threshold": DEFAULT_CONFIDENCE_THRESHOLD, **dataset_provenance(df),
        "train_seconds": round(time.time() - t0, 1), "selection_criterion": "macro-F1 validasi (test tidak dipakai)",
        "model_version": f"svm-rbf-hsv+glcm-{splits_sha[:8]}",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipe, "meta": meta}, out)
    dump_json(out.with_suffix(".meta.json"), meta)
    print(f"SVM tersimpan: {out} | params {meta['best_params']} | val macro-F1 {val['macro_f1']:.3f}")


if __name__ == "__main__":
    main()
