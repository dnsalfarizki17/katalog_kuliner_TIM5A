#!/usr/bin/env python
"""Audit dataset: manifest, berkas, duplikasi (persis & hampir-sama), label, sumber/lisensi, grup/sesi.

Input : AI/dataset/manifest.csv (lihat AI/dataset/MANIFEST_SPEC.md dan manifest.template.csv)
        kolom wajib : filepath (relatif ke dataset/raw), label (slug kategori), group_id (objek/sesi/sumber), source, license
        kolom opsional: contributor, session, background, notes
Output: AI/dataset/audit_report.json (+ exit code 1 bila ada ERROR)

Mode --manifest-only: hanya memeriksa metadata manifest (tanpa membuka foto) -> berguna saat manifest disusun
sebelum foto lengkap. Mode ini TIDAK cukup untuk membuat split (make_splits selalu menjalankan audit penuh).
Tidak ada data yang dibuat/diubah; skrip hanya memeriksa.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (VALID_EXT, add_path_args, dump_json, load_class_slugs, load_license_codes, now_iso, paths_from, sha256_file)  # noqa: E402

REQUIRED = ["filepath", "label", "group_id", "source", "license"]
OPTIONAL = ["contributor", "session", "background", "notes"]
NEAR_DUP_HAMMING = 5
CONFLICT_ERROR_HAMMING = 2  # label berbeda + jarak <= ini => hampir pasti foto yang sama -> ERROR; di atasnya hanya peringatan
MIN_PER_CLASS_RECOMMENDED = 30  # 10 test + >=5 val + sisa train; di bawah ini hampir pasti tidak layak


DHASH_EPS = 2  # selisih abu-abu minimum agar bit=1; tanpa margin, area datar membuat salinan yang dikompres ulang lolos (terukur: jarak 10 vs 3)


def dhash(im: Image.Image, n: int = 8) -> int:
    g = im.convert("L").resize((n + 1, n), Image.LANCZOS)
    a = np.asarray(g, dtype=np.int16)
    bits = ((a[:, 1:] - a[:, :-1]) > DHASH_EPS).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def near_duplicate_pairs(files: list[str], hashes: dict[str, int], sha: dict[str, str], thr: int = NEAR_DUP_HAMMING) -> list[list[str]]:
    """Pasangan dengan jarak Hamming dHash <= thr, bukan duplikat persis. Vektorisasi numpy (aman untuk ribuan foto)."""
    if len(files) < 2:
        return []
    arr = np.array([hashes[f] for f in files], dtype=np.uint64)
    out = []
    for i in range(len(files) - 1):
        x = arr[i + 1:] ^ arr[i]
        dist = np.unpackbits(x.view(np.uint8).reshape(-1, 8), axis=1).sum(axis=1)
        for j in np.nonzero(dist <= thr)[0]:
            f2 = files[i + 1 + int(j)]
            if sha[files[i]] != sha[f2]:
                out.append([files[i], f2])
    return out


def _safe_relpath(fp: str) -> bool:
    pp = PurePosixPath(fp.replace("\\", "/"))
    return not pp.is_absolute() and ".." not in pp.parts and not (len(fp) > 1 and fp[1] == ":")


def audit(paths, min_side: int = 64, manifest_only: bool = False) -> dict:
    slugs = load_class_slugs(paths.categories)
    license_codes = load_license_codes()
    errors, warnings = [], []
    rep = {"generated_at": now_iso(), "classes": slugs, "manifest_only": manifest_only, "errors": errors, "warnings": warnings}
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
    if len(df) == 0:
        errors.append("manifest kosong (hanya header); isi sesuai MANIFEST_SPEC.md")
        rep["ok"] = False
        return rep

    # ---- validasi metadata (tanpa membuka foto) ----
    for c in REQUIRED:
        bad = df[df[c].str.strip() == ""]
        if len(bad):
            errors.append(f"{len(bad)} baris dengan kolom '{c}' kosong (contoh: {bad['filepath'].head(3).tolist()})")
    bad_lab = df[~df["label"].isin(slugs)]
    if len(bad_lab):
        errors.append(f"label di luar kategori konfigurasi: {sorted(bad_lab['label'].unique())[:10]}")
    if json.loads(paths.categories.read_text(encoding="utf-8")).get("provisional"):
        warnings.append("config/categories.json masih bertanda sementara (provisional): kategori final belum diputuskan kelompok")
    if df["filepath"].duplicated().any():
        errors.append(f"filepath duplikat pada manifest: {df[df['filepath'].duplicated()]['filepath'].head(3).tolist()}")
    unsafe = [f for f in df["filepath"] if f.strip() and not _safe_relpath(f)]
    if unsafe:
        errors.append(f"filepath tidak aman (absolut atau memuat '..'): {unsafe[:3]}")
    bad_lic = df[(df["license"].str.strip() != "") & ~df["license"].isin(license_codes)]
    if len(bad_lic):
        errors.append(f"kode lisensi tidak dikenal {sorted(bad_lic['license'].unique())[:5]}; kode yang valid (config/licenses.json): {license_codes}")
    # label vs folder (jika foto diletakkan di raw/<slug>/...)
    for fp, lab in zip(df["filepath"], df["label"]):
        top = PurePosixPath(fp.replace("\\", "/")).parts[0] if fp.strip() else ""
        if top in slugs and lab in slugs and top != lab:
            errors.append(f"label '{lab}' tidak sama dengan folder '{top}': {fp}")
    if "contributor" not in df.columns:
        warnings.append("kolom 'contributor' tidak ada: pemilik/kontributor foto wajib dicatat (proposal bagian 8)")
    elif (df["contributor"].str.strip() == "").any():
        warnings.append(f"{int((df['contributor'].str.strip() == '').sum())} baris tanpa contributor")
    if "IZIN-PEMILIK" in set(df["license"]):
        no_note = df[(df["license"] == "IZIN-PEMILIK") & (df.get("notes", pd.Series([""] * len(df))).str.strip() == "")]
        if len(no_note):
            warnings.append(f"{len(no_note)} baris IZIN-PEMILIK tanpa catatan bukti izin (kolom notes)")

    per_class = {s: int((df["label"] == s).sum()) for s in slugs}
    gpc = {s: int(df[df["label"] == s]["group_id"].nunique()) for s in slugs}
    rep["per_class"], rep["groups_per_class"] = per_class, gpc
    rep["sources"] = sorted(df["source"].unique().tolist())
    rep["licenses"] = sorted(df["license"].unique().tolist())
    lab_per_group = df.groupby("group_id")["label"].nunique()
    multi = sorted(lab_per_group[lab_per_group > 1].index.tolist())
    rep["groups_spanning_classes"] = multi
    if multi:
        warnings.append(f"{len(multi)} group_id mencakup lebih dari satu kelas (mis. satu sesi memotret beberapa hidangan): make_splits menempatkan seluruh grup di split yang sama ({multi[:3]})")
    nz = [v for v in per_class.values() if v > 0]
    if nz and max(nz) / min(nz) > 3:
        warnings.append(f"kelas tidak seimbang (rasio {max(nz) / min(nz):.1f}:1): {per_class}")
    for s in slugs:
        if per_class[s] < MIN_PER_CLASS_RECOMMENDED:
            warnings.append(f"kelas '{s}' hanya {per_class[s]} foto (< {MIN_PER_CLASS_RECOMMENDED}): test>=10 + val + train kemungkinan tidak layak")
        if gpc[s] < 5:
            warnings.append(f"kelas '{s}' hanya {gpc[s]} grup: split bebas-kebocoran dengan test >=10 sampel mungkin tidak mungkin")
    if "background" in df.columns:
        bpc = {s: int(df[(df["label"] == s) & (df["background"].str.strip() != "")]["background"].nunique()) for s in slugs}
        rep["backgrounds_per_class"] = bpc
        for s, v in bpc.items():
            if v < 2:
                warnings.append(f"kelas '{s}': variasi latar < 2 (proposal: uji foto dengan latar berbeda)")
    else:
        warnings.append("kolom 'background' tidak ada: variasi latar tidak dapat diaudit (proposal bagian 4)")

    if manifest_only:
        warnings.append("MODE --manifest-only: berkas foto, kerusakan, dan duplikasi TIDAK diperiksa")
        rep["ok"] = not errors
        return rep

    # ---- pemeriksaan berkas foto ----
    sha, hashes, ok_rows = {}, {}, []
    for _, r in df.iterrows():
        if not _safe_relpath(r["filepath"]):
            continue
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
    near = near_duplicate_pairs(list(hashes), hashes, sha)
    if near:
        warnings.append(f"{len(near)} pasangan hampir-duplikat; split akan menggabungkannya ke satu grup (contoh: {near[:3]})")
        cross = [p for p in near if groups[p[0]] != groups[p[1]]]
        if cross:
            warnings.append(f"{len(cross)} pasangan hampir-duplikat berbeda group_id -> digabung otomatis saat split agar tidak bocor")
        conflict = [(p, hamming(hashes[p[0]], hashes[p[1]])) for p in near if labels[p[0]] != labels[p[1]]]
        strict = [p for p, d in conflict if d <= CONFLICT_ERROR_HAMMING]
        loose = [p for p, d in conflict if d > CONFLICT_ERROR_HAMMING]
        if strict:
            errors.append(f"{len(strict)} pasangan hampir-identik (jarak dHash <= {CONFLICT_ERROR_HAMMING}) dengan label BERBEDA (foto sama dilabeli dua kelas): {strict[:3]}")
        if loose:
            warnings.append(f"{len(loose)} pasangan mirip (jarak dHash {CONFLICT_ERROR_HAMMING + 1}-{NEAR_DUP_HAMMING}) dengan label berbeda: periksa manual apakah label ambigu ({loose[:3]})")

    rep["n_valid_files"] = len(ok_rows)
    rep["exact_duplicate_sets"] = exact
    rep["near_duplicate_pairs"] = near
    rep["ok"] = not errors
    return rep


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--manifest-only", action="store_true", help="periksa metadata manifest saja (tanpa membuka foto)")
    a = ap.parse_args()
    paths = paths_from(a)
    rep = audit(paths, manifest_only=a.manifest_only)
    dump_json(paths.audit_report, rep)
    print(f"Audit{' (manifest-only)' if a.manifest_only else ''}: {rep.get('n_rows', 0)} baris | {len(rep['errors'])} ERROR | {len(rep['warnings'])} peringatan -> {paths.audit_report}")
    for e in rep["errors"]:
        print("  ERROR  :", e)
    for w in rep["warnings"][:25]:
        print("  PERINGATAN:", w)
    sys.exit(0 if rep["ok"] else 1)


if __name__ == "__main__":
    main()
