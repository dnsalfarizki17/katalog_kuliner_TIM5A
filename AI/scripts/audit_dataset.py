#!/usr/bin/env python
"""Audit dataset: berkas, duplikasi (persis & hampir-sama), label, metadata sumber/lisensi/grup.

Input : AI/dataset/manifest.csv  dengan kolom
        filepath (relatif ke dataset/raw), label (slug kategori), group_id (objek/sesi/sumber), source, license, contributor, notes
Output: AI/dataset/audit_report.json (+ exit code 1 bila ada ERROR)

Tidak ada data yang dibuat/diubah; skrip hanya memeriksa.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import VALID_EXT, add_path_args, dump_json, load_class_slugs, now_iso, paths_from, sha256_file  # noqa: E402

REQUIRED = ["filepath", "label", "group_id", "source", "license"]
NEAR_DUP_HAMMING = 5


def dhash(im: Image.Image, n: int = 8) -> int:
    g = im.convert("L").resize((n + 1, n), Image.LANCZOS)
    a = np.asarray(g, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def audit(paths, min_side: int = 64) -> dict:
    slugs = load_class_slugs(paths.categories)
    errors, warnings = [], []
    rep = {"generated_at": now_iso(), "classes": slugs, "errors": errors, "warnings": warnings}
    if not paths.manifest.exists():
        errors.append(f"manifest tidak ditemukan: {paths.manifest}")
        rep["ok"] = False
        return rep
    df = pd.read_csv(paths.manifest, dtype=str).fillna("")
    miss = [c for c in REQUIRED if c not in df.columns]
    if miss:
        errors.append(f"kolom manifest hilang: {miss}")
        rep["ok"] = False
        return rep
    rep["n_rows"] = len(df)

    for c in REQUIRED:
        bad = df[df[c].str.strip() == ""]
        if len(bad):
            errors.append(f"{len(bad)} baris dengan kolom '{c}' kosong (contoh: {bad['filepath'].head(3).tolist()})")
    bad_lab = df[~df["label"].isin(slugs)]
    if len(bad_lab):
        errors.append(f"label di luar kategori konfigurasi: {sorted(bad_lab['label'].unique())[:10]}")
    if df["filepath"].duplicated().any():
        errors.append(f"filepath duplikat pada manifest: {df[df['filepath'].duplicated()]['filepath'].head(3).tolist()}")

    sha, hashes, ok_rows = {}, {}, []
    for _, r in df.iterrows():
        p = paths.raw / r["filepath"]
        if p.suffix.lower() not in VALID_EXT:
            errors.append(f"ekstensi tidak didukung: {r['filepath']}")
            continue
        if not p.exists():
            errors.append(f"berkas tidak ada: {r['filepath']}")
            continue
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                im.load()
                if min(im.size) < min_side:
                    warnings.append(f"gambar sangat kecil {im.size}: {r['filepath']}")
                hashes[r["filepath"]] = dhash(im)
        except Exception as e:  # noqa: BLE001
            errors.append(f"berkas rusak ({type(e).__name__}): {r['filepath']}")
            continue
        sha[r["filepath"]] = sha256_file(p)
        ok_rows.append(r)

    # duplikat persis
    by_sha = defaultdict(list)
    for f, h in sha.items():
        by_sha[h].append(f)
    labels = dict(zip(df["filepath"], df["label"]))
    groups = dict(zip(df["filepath"], df["group_id"]))
    exact = [v for v in by_sha.values() if len(v) > 1]
    for v in exact:
        if len({labels[f] for f in v}) > 1:
            errors.append(f"duplikat persis dengan label berbeda: {v}")
        else:
            warnings.append(f"duplikat persis (akan digabung ke satu grup saat split): {v}")
    # hampir-duplikat (dHash)
    files = list(hashes)
    near = []
    for i in range(len(files)):
        for j in range(i + 1, len(files)):
            if sha[files[i]] != sha[files[j]] and hamming(hashes[files[i]], hashes[files[j]]) <= NEAR_DUP_HAMMING:
                near.append([files[i], files[j]])
    if near:
        warnings.append(f"{len(near)} pasangan hampir-duplikat; split akan menggabungkannya ke satu grup (contoh: {near[:3]})")
        cross = [p for p in near if groups[p[0]] != groups[p[1]]]
        if cross:
            warnings.append(f"{len(cross)} pasangan hampir-duplikat berbeda group_id -> berisiko kebocoran bila tidak digabung")

    rep["n_valid_files"] = len(ok_rows)
    rep["per_class"] = {s: int((df["label"] == s).sum()) for s in slugs}
    rep["groups_per_class"] = {s: int(df[df["label"] == s]["group_id"].nunique()) for s in slugs}
    rep["sources"] = sorted(df["source"].unique().tolist())
    rep["licenses"] = sorted(df["license"].unique().tolist())
    rep["exact_duplicate_sets"] = exact
    rep["near_duplicate_pairs"] = near
    for s in slugs:
        if rep["groups_per_class"][s] < 5:
            warnings.append(f"kelas '{s}' hanya {rep['groups_per_class'][s]} grup: split bebas-kebocoran dengan test >=10 sampel mungkin tidak mungkin")
    rep["ok"] = not errors
    return rep


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    a = ap.parse_args()
    paths = paths_from(a)
    rep = audit(paths)
    dump_json(paths.audit_report, rep)
    print(f"Audit: {rep.get('n_rows', 0)} baris | {len(rep['errors'])} ERROR | {len(rep['warnings'])} peringatan -> {paths.audit_report}")
    for e in rep["errors"]:
        print("  ERROR  :", e)
    for w in rep["warnings"][:20]:
        print("  PERINGATAN:", w)
    sys.exit(0 if rep["ok"] else 1)


if __name__ == "__main__":
    main()
