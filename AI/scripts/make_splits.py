#!/usr/bin/env python
"""Split train/val/test berbasis GRUP (objek/sesi/sumber), stratifikasi per kelas, sebelum augmentasi.

 * Foto dengan group_id sama tidak pernah terpisah. Duplikat persis dan hampir-duplikat (dHash) digabung ke satu grup efektif.
 * Test independen: >= min_test_per_class (default 10) per kelas dan >= 30 total, atau skrip GAGAL (tidak diam-diam melonggarkan).
 * Seed tetap -> reproduksibel. Output: splits.csv, split_meta.json (hash manifest, seed, jumlah per kelas).
 * Normalisasi (mean/std) dihitung dari TRAIN saja dan disimpan ke models/preprocess.json.
"""
from __future__ import annotations

import argparse
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_dataset import NEAR_DUP_HAMMING, audit, dhash, hamming  # noqa: E402
from common import IMG_SIZE, add_path_args, class_counts, dump_json, load_class_slugs, load_image_rgb, now_iso, paths_from, preprocess_path, sha256_file  # noqa: E402


class UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def effective_groups(paths, df, rep) -> dict[str, str]:
    uf = UF()
    for fp, g in zip(df["filepath"], df["group_id"]):
        uf.union(fp, f"G::{g}")
    for s in rep["exact_duplicate_sets"]:
        for f in s[1:]:
            uf.union(s[0], f)
    for a, b in rep["near_duplicate_pairs"]:
        uf.union(a, b)
    return {fp: uf.find(fp) for fp in df["filepath"]}


def split(df: pd.DataFrame, slugs, seed, val_frac, test_frac, min_test, min_val):
    """Penempatan GLOBAL per grup efektif (bukan per kelas) agar grup/sesi yang mencakup beberapa kelas
    tetap utuh di satu split. Untuk grup satu-kelas perilakunya sama dengan pembagian per kelas:
    test diisi dulu sampai target kelas, lalu val, sisanya train."""
    rng = random.Random(seed)
    n_cls = {s: int((df["label"] == s).sum()) for s in slugs}
    t_target = {s: max(min_test, round(n_cls[s] * test_frac)) for s in slugs}
    v_target = {s: max(min_val, round(n_cls[s] * val_frac)) for s in slugs}
    groups: dict[str, dict] = defaultdict(lambda: {"files": [], "cls": defaultdict(int)})
    for fp, g, lab in zip(df["filepath"], df["eff_group"], df["label"]):
        groups[g]["files"].append(fp)
        groups[g]["cls"][lab] += 1
    for s in slugs:
        n_groups = sum(1 for g in groups.values() if s in g["cls"])
        if n_groups < 3:
            raise SystemExit(f"Kelas '{s}' hanya punya {n_groups} grup efektif; butuh >= 3 grup untuk split train/val/test tanpa kebocoran.")
    keys = sorted(groups)
    rng.shuffle(keys)
    keys.sort(key=lambda k: -len(groups[k]["cls"]))  # grup lintas-kelas (lebih sulit ditempatkan) lebih dulu; stabil
    counts = {"test": defaultdict(int), "val": defaultdict(int)}
    assign: dict[str, str] = {}
    for k in keys:
        g = groups[k]
        if any(counts["test"][c] < t_target[c] for c in g["cls"]):
            tgt = "test"
        elif any(counts["val"][c] < v_target[c] for c in g["cls"]):
            tgt = "val"
        else:
            tgt = "train"
        if tgt != "train":
            for c, n in g["cls"].items():
                counts[tgt][c] += n
        for fp in g["files"]:
            assign[fp] = tgt
    for s in slugs:
        if not any(assign[fp] == "train" for fp in df[df["label"] == s]["filepath"]):
            raise SystemExit(f"Kelas '{s}': data terlalu sedikit/terlalu sedikit grup untuk menyisakan train setelah test>={min_test}, val>={min_val}.")
    return assign


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--val-frac", type=float, default=0.15)
    ap.add_argument("--test-frac", type=float, default=0.20)
    ap.add_argument("--min-test-per-class", type=int, default=10)
    ap.add_argument("--min-val-per-class", type=int, default=5)
    ap.add_argument("--allow-warnings", action="store_true", default=True)
    a = ap.parse_args()
    paths = paths_from(a)
    slugs = load_class_slugs(paths.categories)

    rep = audit(paths)
    if not rep["ok"]:
        for e in rep["errors"]:
            print("ERROR:", e)
        raise SystemExit("Audit dataset gagal; perbaiki sebelum membuat split.")
    df = pd.read_csv(paths.manifest, dtype=str).fillna("")
    eff = effective_groups(paths, df, rep)
    df["eff_group"] = df["filepath"].map(eff)

    assign = split(df, slugs, a.seed, a.val_frac, a.test_frac, a.min_test_per_class, a.min_val_per_class)
    df["split"] = df["filepath"].map(assign)

    # ---- validasi keras ----
    g2s = df.groupby("eff_group")["split"].nunique()
    assert (g2s == 1).all(), "BUG: ada grup tersebar di lebih dari satu split"
    test = df[df["split"] == "test"]
    per = {s: int((test["label"] == s).sum()) for s in slugs}
    if len(test) < 30 or min(per.values()) < a.min_test_per_class:
        raise SystemExit(f"Test set tidak memenuhi syarat proposal (>=30 total, >={a.min_test_per_class}/kelas): {per}. Tambah data/grup; tidak dilonggarkan otomatis.")
    for sp in ("train", "val"):
        c = class_counts(df[df["split"] == sp], slugs)
        if min(c.values()) == 0:
            raise SystemExit(f"Split {sp} kehilangan sebuah kelas: {c}")

    df[["filepath", "label", "group_id", "eff_group", "split", "source", "license"]].to_csv(paths.splits, index=False)

    # ---- mean/std dari TRAIN saja ----
    train = df[df["split"] == "train"]
    acc, acc2, n = np.zeros(3), np.zeros(3), 0
    for fp in train["filepath"]:
        arr, _ = preprocess_path(paths.raw / fp)
        x = arr.astype(np.float64) / 255.0
        acc += x.mean(axis=(0, 1))
        acc2 += (x ** 2).mean(axis=(0, 1))
        n += 1
    mean = acc / n
    std = np.sqrt(np.maximum(acc2 / n - mean ** 2, 1e-12))
    dump_json(paths.preprocess_json, {"mean": mean.tolist(), "std": std.tolist(), "img_size": IMG_SIZE, "computed_from": "train split only", "n_train_images": n, "created_at": now_iso()})
    meta = {
        "created_at": now_iso(), "seed": a.seed, "manifest_sha256": sha256_file(paths.manifest), "splits_sha256": sha256_file(paths.splits),
        "counts": {sp: class_counts(df[df["split"] == sp], slugs) for sp in ("train", "val", "test")},
        "n_groups": {sp: int(df[df["split"] == sp]["eff_group"].nunique()) for sp in ("train", "val", "test")},
        "audit_warnings": rep["warnings"],
    }
    dump_json(paths.split_meta, meta)
    print("Split selesai:", meta["counts"], "| grup:", meta["n_groups"])


if __name__ == "__main__":
    main()
