"""Fungsi bersama AI: jalur berkas, kategori, preprocessing yang SAMA untuk CNN dan SVM, I/O split.

Prinsip validitas (proposal bagian 4):
  * Split berbasis grup/sesi dibuat SEBELUM augmentasi; augmentasi hanya pada train.
  * Parameter normalisasi dipelajari dari train saja.
  * Data test hanya dibaca oleh evaluate.py (tidak oleh skrip training / pemilihan model).
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

AI_ROOT = Path(__file__).resolve().parent
REPO_ROOT = AI_ROOT.parent
IMG_SIZE = 224
RESIZE_SHORT = 256
DEFAULT_CONFIDENCE_THRESHOLD = 0.65
VALID_EXT = {".jpg", ".jpeg", ".png", ".webp"}
SPLITS = ("train", "val", "test")


def load_class_slugs(path: Path | None = None) -> list[str]:
    path = path or REPO_ROOT / "config" / "categories.json"
    return [c["slug"] for c in json.loads(path.read_text(encoding="utf-8"))["categories"]]


def load_license_codes(path: Path | None = None) -> list[str]:
    path = path or REPO_ROOT / "config" / "licenses.json"
    return [c["code"] for c in json.loads(path.read_text(encoding="utf-8"))["licenses"]]


@dataclass
class Paths:
    data_root: Path = AI_ROOT / "dataset"
    models_dir: Path = AI_ROOT / "models"
    eval_dir: Path = AI_ROOT / "evaluation"
    categories: Path = REPO_ROOT / "config" / "categories.json"

    @property
    def raw(self) -> Path:
        return self.data_root / "raw"

    @property
    def manifest(self) -> Path:
        return self.data_root / "manifest.csv"

    @property
    def splits(self) -> Path:
        return self.data_root / "splits.csv"

    @property
    def split_meta(self) -> Path:
        return self.data_root / "split_meta.json"

    @property
    def preprocess_json(self) -> Path:
        return self.models_dir / "preprocess.json"

    @property
    def audit_report(self) -> Path:
        return self.data_root / "audit_report.json"


def add_path_args(ap):
    ap.add_argument("--data-root", type=Path, default=AI_ROOT / "dataset", help="folder berisi raw/, manifest.csv, splits.csv")
    ap.add_argument("--models-dir", type=Path, default=AI_ROOT / "models")
    ap.add_argument("--eval-dir", type=Path, default=AI_ROOT / "evaluation")
    ap.add_argument("--categories", type=Path, default=REPO_ROOT / "config" / "categories.json")


def paths_from(args) -> Paths:
    return Paths(args.data_root, args.models_dir, args.eval_dir, args.categories)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_image_rgb(path: Path) -> Image.Image:
    im = Image.open(path)
    im.load()
    im = ImageOps.exif_transpose(im)
    return im.convert("RGB")


def resize_center(im: Image.Image, size: int = IMG_SIZE, short: int = RESIZE_SHORT) -> np.ndarray:
    """Resize sisi pendek ke `short` lalu center-crop `size` -> uint8 HxWx3. Dipakai CNN (eval) dan SVM."""
    w, h = im.size
    scale = short / min(w, h)
    im = im.resize((max(size, round(w * scale)), max(size, round(h * scale))), Image.BILINEAR)
    w, h = im.size
    l, t = (w - size) // 2, (h - size) // 2
    return np.asarray(im.crop((l, t, l + size, t + size)), dtype=np.uint8)


def preprocess_path(path: Path) -> tuple[np.ndarray, float]:
    t = time.perf_counter()
    arr = resize_center(load_image_rgb(path))
    return arr, (time.perf_counter() - t) * 1000


def preprocess_bytes(data: bytes) -> tuple[np.ndarray, float]:
    import io

    t = time.perf_counter()
    im = Image.open(io.BytesIO(data))
    im.load()
    im = ImageOps.exif_transpose(im).convert("RGB")
    arr = resize_center(im)
    return arr, (time.perf_counter() - t) * 1000


def normalize(arr: np.ndarray, mean, std) -> np.ndarray:
    """uint8 HWC -> float32 CHW ternormalisasi memakai mean/std (dipelajari dari train)."""
    x = arr.astype(np.float32) / 255.0
    x = (x - np.asarray(mean, dtype=np.float32)) / np.asarray(std, dtype=np.float32)
    return np.ascontiguousarray(x.transpose(2, 0, 1))


def read_splits(paths: Paths, which: tuple[str, ...]):
    """Baca splits.csv HANYA untuk bagian yang diminta. Skrip training memanggil dengan ('train','val')."""
    import pandas as pd

    if not paths.splits.exists():
        raise SystemExit(f"{paths.splits} tidak ada. Jalankan scripts/make_splits.py terlebih dahulu.")
    df = pd.read_csv(paths.splits)
    return df[df["split"].isin(which)].reset_index(drop=True)


def class_counts(df, slugs):
    return {s: int((df["label"] == s).sum()) for s in slugs}


def dataset_provenance(df) -> dict:
    sources = sorted({str(source).strip() for source in df.get("source", []) if str(source).strip()})
    synthetic = any(is_synthetic_source(source) for source in sources)
    return {"dataset_sources": sources, "contains_synthetic_data": synthetic}


def is_synthetic_source(source: str) -> bool:
    normalized = str(source).strip().upper().replace("_", "-").replace(" ", "-")
    return (
        "SINTETIS" in normalized
        or "SYNTHETIC" in normalized
        or normalized in {"SMOKE", "SMOKE-TEST"}
        or normalized.startswith("SMOKE-")
        or normalized.endswith("-SMOKE")
        or "SMOKE-TEST" in normalized
    )


def prediction_from_probabilities(probabilities, slugs, threshold=DEFAULT_CONFIDENCE_THRESHOLD) -> dict:
    probs = np.asarray(probabilities, dtype=np.float64).reshape(-1)
    if len(probs) != len(slugs) or not slugs:
        raise ValueError("Jumlah probabilitas harus sama dengan jumlah kelas.")
    if not np.isfinite(probs).all():
        raise ValueError("Probabilitas harus berupa angka finite.")
    if not 0.0 <= float(threshold) <= 1.0:
        raise ValueError("Confidence threshold harus berada pada rentang 0 sampai 1.")

    i = int(np.argmax(probs))
    confidence = float(probs[i])
    accepted = confidence >= float(threshold)
    return {
        "label": slugs[i] if accepted else None,
        "candidate_label": slugs[i],
        "status": "classified" if accepted else "uncertain",
        "confidence": confidence,
        "confidence_threshold": float(threshold),
        "probabilities": {slug: float(probs[k]) for k, slug in enumerate(slugs)},
    }


def now_iso() -> str:
    import datetime as dt

    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def dump_json(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
