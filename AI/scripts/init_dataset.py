#!/usr/bin/env python
"""Menyiapkan struktur direktori dataset dari config/categories.json: raw/<slug>/ + manifest.csv (header saja).
Tidak membuat/mengunduh foto apa pun dan tidak menimpa manifest yang sudah ada."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import add_path_args, load_class_slugs, paths_from  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    a = ap.parse_args()
    paths = paths_from(a)
    slugs = load_class_slugs(paths.categories)
    for s in slugs:
        (paths.raw / s).mkdir(parents=True, exist_ok=True)
        print("folder:", paths.raw / s)
    template = Path(__file__).resolve().parents[1] / "dataset" / "manifest.template.csv"
    if paths.manifest.exists():
        print(f"manifest sudah ada, tidak ditimpa: {paths.manifest}")
    else:
        paths.manifest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(template, paths.manifest)
        print(f"manifest (header saja) dibuat: {paths.manifest}")
    print("Berikutnya: letakkan foto di folder kelas, isi manifest.csv (lihat dataset/MANIFEST_SPEC.md), lalu jalankan audit_dataset.py.")


if __name__ == "__main__":
    main()
