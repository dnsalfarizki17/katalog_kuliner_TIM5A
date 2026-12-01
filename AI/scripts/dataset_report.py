#!/usr/bin/env python
"""Membuat DATASET_REPORT.md dan dataset_report.json dari audit_report.json + split_meta.json + manifest.csv + splits.csv.

Bagian statistik diisi otomatis dari berkas nyata; bagian yang hanya diketahui kelompok ditandai [DIISI KELOMPOK]
dan TIDAK ditebak. Bila dataset masih kosong atau audit/split belum selesai, menghasilkan laporan yang secara jujur
menyatakan belum ada foto kuliner nyata yang dimasukkan (tidak mengarang angka/data).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import add_path_args, is_synthetic_source, load_class_slugs, now_iso, paths_from, sha256_file  # noqa: E402

TBD = "**[DIISI KELOMPOK]**"


def table(rows, headers):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def build_report_data(paths) -> tuple[str, dict]:
    slugs = load_class_slugs(paths.categories)
    cats = json.loads(paths.categories.read_text(encoding="utf-8"))
    
    # Periksa ketersediaan manifest
    if not paths.manifest.exists():
        raise SystemExit(f"manifest.csv belum ada di {paths.manifest}.")

    mf = pd.DataFrame()
    if paths.manifest.exists():
        try:
            mf = pd.read_csv(paths.manifest, dtype=str).fillna("")
        except Exception:
            mf = pd.DataFrame()

    has_audit = paths.audit_report.exists()
    audit = json.loads(paths.audit_report.read_text(encoding="utf-8")) if has_audit else {}
    sources = audit.get("sources", [])
    contains_synthetic = any(is_synthetic_source(source) for source in sources)
    has_splits = paths.splits.exists() and paths.split_meta.exists()
    meta = json.loads(paths.split_meta.read_text(encoding="utf-8")) if has_splits else {}
    sp = pd.read_csv(paths.splits) if has_splits else pd.DataFrame()

    total_photos = len(mf)
    
    # Kasus 1: Dataset masih kosong (hanya header atau belum ada split)
    if total_photos == 0 or not has_splits:
        rep_json = {
            "generated_at": now_iso(),
            "status": "empty_dataset",
            "message": "Dataset masih kosong (menunggu pengumpulan foto kuliner nyata oleh kelompok).",
            "total_photos": 0,
            "classes": slugs,
            "per_class": {s: 0 for s in slugs},
            "sources": [],
            "n_groups": 0,
            "n_sessions": 0,
            "exact_duplicates": 0,
            "near_duplicates": 0,
            "corrupt_files": 0,
            "invalid_labels": 0,
            "missing_permissions": 0,
            "splits": {"train": 0, "val": 0, "test": 0},
            "data_leakage_detected": False,
            "audit_ok": audit.get("ok", False) if has_audit else False,
            "audit_errors": audit.get("errors", ["Audit belum dijalankan"]),
            "audit_warnings": audit.get("warnings", [])
        }
        L = [
            f"# Laporan Dataset — dibuat otomatis {now_iso()}",
            "",
            "> **STATUS: DATASET BELUM DIISI (0 FOTO)**",
            "> Konfigurasi 3 kategori kuliner resmi telah dikunci, namun berkas foto nyata belum dimasukkan ke dalam `AI/dataset/raw/`.",
            "",
            "## 1. Kategori Resmi Terdaftar",
            "",
            table([(c["slug"], c.get("name", "")) for c in cats["categories"]], ["Slug kelas", "Nama Resmi"]),
            "",
            "## 2. Status Infrastruktur Dataset",
            "",
            "- **Total foto:** 0",
            "- **Manifest:** Tersedia (`AI/dataset/manifest.csv`)",
            "- **Direktori kelas:**",
        ]
        for s in slugs:
            L.append(f"  - `AI/dataset/raw/{s}/`")
        L.extend([
            "",
            "## 3. Langkah Berikutnya oleh Kelompok 7",
            "",
            "1. Masukkan foto nyata ke dalam direktori kelas masing-masing (minimal 30 foto/kelas, ≥5 grup berbeda).",
            "2. Isi metadata pada `AI/dataset/manifest.csv` (lihat `AI/dataset/README.md`).",
            "3. Jalankan `python AI/scripts/audit_dataset.py` untuk memvalidasi integritas data.",
            "4. Jalankan `python AI/scripts/make_splits.py` untuk pembagian train/val/test berbasis grup.",
            "5. Jalankan ulang skrip ini untuk menghasilkan metrik dataset lengkap.",
            ""
        ])
        return "\n".join(L), rep_json

    # Kasus 2: Dataset sudah berisi foto dan split telah dibuat
    stale = []
    if meta.get("manifest_sha256") != sha256_file(paths.manifest):
        stale.append("manifest.csv berubah setelah split dibuat")
    if meta.get("splits_sha256") != sha256_file(paths.splits):
        stale.append("splits.csv tidak sama dengan yang tercatat di split_meta.json")

    L = [f"# Laporan Dataset — dibuat otomatis {now_iso()}", ""]
    if contains_synthetic:
        L += ["> **PERINGATAN: dataset hanya berisi data sintetis/SMOKE, bukan foto kuliner nyata; metriknya tidak mewakili kemampuan pengenalan makanan.**", ""]
    if stale:
        L += ["> **PERINGATAN: laporan tidak konsisten — " + "; ".join(stale) + ". Jalankan ulang make_splits.py.**", ""]
    if audit.get("manifest_only"):
        L += ["> **PERINGATAN: audit_report.json berasal dari mode --manifest-only; jalankan audit penuh.**", ""]
    if cats.get("provisional"):
        L += ["> **PERINGATAN: kategori masih bertanda sementara (provisional) di config/categories.json.**", ""]
    
    L += ["## 1. Kategori dan sumber", "", table([(c["slug"], c.get("name", "")) for c in cats["categories"]], ["Slug kelas", "Nama"]), "",
          f"- Sumber (kolom `source`): {', '.join(sources) or '-'}",
          f"- Lisensi yang muncul: {', '.join(audit.get('licenses', [])) or '-'}",
          f"- Cara pengumpulan data / persetujuan kontributor: {TBD}", ""]
    L += ["## 2. Jumlah per kelas dan per split", ""]
    rows = []
    per_class_counts = {}
    for s in slugs:
        tr = int(((sp.label == s) & (sp.split == "train")).sum())
        va = int(((sp.label == s) & (sp.split == "val")).sum())
        te = int(((sp.label == s) & (sp.split == "test")).sum())
        tot = int((sp.label == s).sum())
        per_class_counts[s] = {"train": tr, "val": va, "test": te, "total": tot}
        rows.append((s, tr, va, te, tot, audit.get("groups_per_class", {}).get(s, "?")))
    L += [table(rows, ["Kelas", "Train", "Val", "Test", "Total", "Grup (manifest)"]), ""]
    tcount = {s: int(((sp.label == s) & (sp.split == "test")).sum()) for s in slugs}
    ok_test = sum(tcount.values()) >= 30 and min(tcount.values()) >= 10
    L += [f"- Syarat test set independen (≥30 total, ≥10/kelas): **{'TERPENUHI' if ok_test else 'TIDAK TERPENUHI'}** ({tcount})",
          f"- Seed split: {meta.get('seed', '-')} · jumlah grup efektif per split: {meta.get('n_groups', '-')}", ""]
    L += ["## 3. Pencegahan kebocoran data", ""]
    leak = sp.groupby("eff_group")["split"].nunique()
    n_leak = int((leak > 1).sum())
    L += [f"- Grup efektif yang tersebar di >1 split: **{n_leak}** (harus 0)",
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
    L += ["## 5. Hasil audit", "", f"- ERROR: {len(audit.get('errors', []))} · peringatan: {len(audit.get('warnings', []))}"]
    L += [f"  - ERROR: {e}" for e in audit.get("errors", [])] + [f"  - Peringatan: {w}" for w in audit.get("warnings", [])[:30]]
    L += ["", "## 6. Keterbatasan dan etika", "",
          f"- Keterbatasan dataset (ukuran, bias latar/pencahayaan, cakupan daerah): {TBD}",
          f"- Foto tidak memuat wajah/data pribadi/lokasi GPS (EXIF dibersihkan sebelum publikasi): {TBD}",
          f"- Persetujuan penggunaan oleh kontributor: {TBD}", "",
          "## 7. Bukti reproduksibilitas", "",
          f"- SHA-256 manifest: `{sha256_file(paths.manifest)}`", f"- SHA-256 splits: `{sha256_file(paths.splits)}`", ""]

    rep_json = {
        "generated_at": now_iso(),
        "status": "synthetic_smoke" if contains_synthetic else "split_ready",
        "contains_synthetic_data": contains_synthetic,
        "total_photos": len(mf),
        "classes": slugs,
        "per_class": per_class_counts,
        "sources": sources,
        "licenses": audit.get("licenses", []),
        "n_groups": meta.get("n_groups", 0),
        "exact_duplicates": len(audit.get("exact_duplicate_sets", [])),
        "near_duplicates": len(audit.get("near_duplicate_pairs", [])),
        "corrupt_files": len(audit.get("corrupt_files", [])),
        "groups_spanning_classes": audit.get("groups_spanning_classes", []),
        "splits_summary": {k: int((sp.split == k).sum()) for k in ("train", "val", "test")},
        "test_set_requirements_met": ok_test,
        "data_leakage_detected": n_leak > 0,
        "manifest_sha256": sha256_file(paths.manifest),
        "splits_sha256": sha256_file(paths.splits)
    }

    return "\n".join(L), rep_json


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--json-out", type=Path, default=None)
    a = ap.parse_args()
    paths = paths_from(a)
    out_md = a.out or paths.data_root / "DATASET_REPORT.md"
    out_json = a.json_out or paths.data_root / "dataset_report.json"
    
    md_content, json_data = build_report_data(paths)
    out_md.write_text(md_content, encoding="utf-8")
    out_json.write_text(json.dumps(json_data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Laporan dataset MD   ->", out_md)
    print("Laporan dataset JSON ->", out_json)


if __name__ == "__main__":
    main()
