#!/usr/bin/env python
"""Membuat DATASET_REPORT.md dari audit_report.json + split_meta.json + manifest.csv + splits.csv.

Bagian statistik diisi otomatis dari berkas nyata; bagian yang hanya diketahui kelompok ditandai [DIISI KELOMPOK]
dan TIDAK ditebak. Bila audit/split belum dijalankan, skrip berhenti dengan pesan jelas (tidak membuat laporan kosong-berangka).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import add_path_args, load_class_slugs, now_iso, paths_from, sha256_file  # noqa: E402

TBD = "**[DIISI KELOMPOK]**"


def table(rows, headers):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def build(paths) -> str:
    for p in (paths.manifest, paths.audit_report, paths.splits, paths.split_meta):
        if not p.exists():
            raise SystemExit(f"{p.name} belum ada. Jalankan audit_dataset.py dan make_splits.py terlebih dahulu.")
    slugs = load_class_slugs(paths.categories)
    cats = json.loads(paths.categories.read_text(encoding="utf-8"))
    audit = json.loads(paths.audit_report.read_text(encoding="utf-8"))
    meta = json.loads(paths.split_meta.read_text(encoding="utf-8"))
    sp = pd.read_csv(paths.splits)
    mf = pd.read_csv(paths.manifest, dtype=str).fillna("")
    stale = []
    if meta.get("manifest_sha256") != sha256_file(paths.manifest):
        stale.append("manifest.csv berubah setelah split dibuat")
    if meta.get("splits_sha256") != sha256_file(paths.splits):
        stale.append("splits.csv tidak sama dengan yang tercatat di split_meta.json")
    L = [f"# Laporan Dataset — dibuat otomatis {now_iso()}", ""]
    if stale:
        L += ["> **PERINGATAN: laporan tidak konsisten — " + "; ".join(stale) + ". Jalankan ulang make_splits.py.**", ""]
    if audit.get("manifest_only"):
        L += ["> **PERINGATAN: audit_report.json berasal dari mode --manifest-only; jalankan audit penuh.**", ""]
    if cats.get("provisional"):
        L += ["> **PERINGATAN: kategori masih bertanda sementara (provisional) di config/categories.json.**", ""]
    L += ["## 1. Kategori dan sumber", "", table([(c["slug"], c.get("name", "")) for c in cats["categories"]], ["Slug kelas", "Nama"]), "",
          f"- Sumber (kolom `source`): {', '.join(audit.get('sources', [])) or '-'}",
          f"- Lisensi yang muncul: {', '.join(audit.get('licenses', [])) or '-'}",
          f"- Cara pengumpulan data / persetujuan kontributor: {TBD}", ""]
    L += ["## 2. Jumlah per kelas dan per split", ""]
    rows = []
    for s in slugs:
        rows.append((s, *(int(((sp.label == s) & (sp.split == k)).sum()) for k in ("train", "val", "test")), int((sp.label == s).sum()), audit["groups_per_class"].get(s, "?")))
    L += [table(rows, ["Kelas", "Train", "Val", "Test", "Total", "Grup (manifest)"]), ""]
    tcount = {s: int(((sp.label == s) & (sp.split == "test")).sum()) for s in slugs}
    ok_test = sum(tcount.values()) >= 30 and min(tcount.values()) >= 10
    L += [f"- Syarat test set independen (≥30 total, ≥10/kelas): **{'TERPENUHI' if ok_test else 'TIDAK TERPENUHI'}** ({tcount})",
          f"- Seed split: {meta['seed']} · jumlah grup efektif per split: {meta['n_groups']}", ""]
    L += ["## 3. Pencegahan kebocoran data", ""]
    leak = sp.groupby("eff_group")["split"].nunique()
    L += [f"- Grup efektif yang tersebar di >1 split: **{int((leak > 1).sum())}** (harus 0)",
          f"- Grup lintas kelas: {len(audit.get('groups_spanning_classes', []))}",
          f"- Duplikat persis: {len(audit.get('exact_duplicate_sets', []))} himpunan · hampir-duplikat (dHash ≤ 5): {len(audit.get('near_duplicate_pairs', []))} pasangan — digabung ke satu grup saat split",
          "- Mean/std normalisasi dihitung dari split train saja (`AI/models/preprocess.json`).", ""]
    L += ["## 4. Keragaman data", ""]
    if "background" in mf.columns:
        bg = mf[mf.background.str.strip() != ""].groupby(["label", "background"]).size().reset_index(name="n")
        L += [table(bg.values.tolist(), ["Kelas", "Latar", "Jumlah"]) if len(bg) else "Kolom background kosong.", ""]
    else:
        L += ["Kolom `background` tidak ada pada manifest.", ""]
    L += [f"- Hidangan yang mirip antar kelas / kasus sulit yang sengaja disertakan: {TBD}", ""]
    L += ["## 5. Hasil audit", "", f"- ERROR: {len(audit['errors'])} · peringatan: {len(audit['warnings'])}"]
    L += [f"  - ERROR: {e}" for e in audit["errors"]] + [f"  - Peringatan: {w}" for w in audit["warnings"][:30]]
    L += ["", "## 6. Keterbatasan dan etika", "",
          f"- Keterbatasan dataset (ukuran, bias latar/pencahayaan, cakupan daerah): {TBD}",
          f"- Foto tidak memuat wajah/data pribadi/lokasi GPS (EXIF dibersihkan sebelum publikasi): {TBD}",
          f"- Persetujuan penggunaan oleh kontributor: {TBD}", "",
          "## 7. Bukti reproduksibilitas", "",
          f"- SHA-256 manifest: `{sha256_file(paths.manifest)}`", f"- SHA-256 splits: `{sha256_file(paths.splits)}`", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    paths = paths_from(a)
    out = a.out or paths.data_root / "DATASET_REPORT.md"
    out.write_text(build(paths), encoding="utf-8")
    print("Laporan dataset ->", out)


if __name__ == "__main__":
    main()
