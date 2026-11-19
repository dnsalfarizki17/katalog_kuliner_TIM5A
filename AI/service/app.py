"""AI Service (FastAPI): inferensi CNN & SVM untuk backend.

  uvicorn service.app:app --app-dir AI --port 8100

Mode selalu 'real': hanya checkpoint hasil training sungguhan yang dimuat. Jika checkpoint belum ada -> 503 jelas.
Keluaran adalah SARAN kategori visual + confidence score; bukan kepastian fakta, dan tidak menyimpulkan gizi/alergi/keamanan.
"""
from __future__ import annotations

import io
import os
import sys
import time
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image

AI_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_ROOT))
import common  # noqa: E402

MODELS_DIR = Path(os.environ.get("AI_MODELS_DIR", AI_ROOT / "models"))
CATEGORIES = Path(os.environ.get("AI_CATEGORIES", common.REPO_ROOT / "config" / "categories.json"))
MAX_BYTES = int(os.environ.get("AI_MAX_UPLOAD_BYTES", 8 * 1024 * 1024))
Image.MAX_IMAGE_PIXELS = 40_000_000

from contextlib import asynccontextmanager  # noqa: E402


@asynccontextmanager
async def lifespan(_app):
    load_models()
    yield


app = FastAPI(title="Katalog Kuliner - AI Service", version="0.1.0", lifespan=lifespan)
STATE: dict = {"cnn": None, "svm": None, "errors": {}, "slugs": None}


def load_models():
    STATE.update(cnn=None, svm=None, errors={}, slugs=common.load_class_slugs(CATEGORIES))
    slugs = STATE["slugs"]
    cnn_path, svm_path = MODELS_DIR / "cnn.pt", MODELS_DIR / "svm.joblib"
    if cnn_path.exists():
        try:
            import cnn as cnnlib

            model, meta = cnnlib.load_checkpoint(cnn_path)
            if meta["classes"] != slugs:
                raise ValueError(f"kelas checkpoint {meta['classes']} != config/categories.json {slugs}")
            STATE["cnn"] = (model, meta)
        except Exception as e:  # noqa: BLE001
            STATE["errors"]["cnn"] = f"{type(e).__name__}: {e}"
    else:
        STATE["errors"]["cnn"] = "checkpoint cnn.pt belum ada (model belum dilatih)"
    if svm_path.exists():
        try:
            import joblib

            d = joblib.load(svm_path)
            if d["meta"]["classes"] != slugs:
                raise ValueError("kelas SVM tidak cocok dengan config/categories.json")
            STATE["svm"] = (d["pipeline"], d["meta"])
        except Exception as e:  # noqa: BLE001
            STATE["errors"]["svm"] = f"{type(e).__name__}: {e}"
    else:
        STATE["errors"]["svm"] = "model svm.joblib belum ada (model belum dilatih)"


@app.get("/health")
def health():
    return {
        "status": "ok" if (STATE["cnn"] or STATE["svm"]) else "no_models",
        "cnn": STATE["cnn"][1]["model_version"] if STATE["cnn"] else None,
        "svm": STATE["svm"][1]["model_version"] if STATE["svm"] else None,
        "errors": STATE["errors"],
        "classes": STATE["slugs"],
    }


@app.post("/reload")
def reload():
    load_models()
    return health()


@app.post("/classify")
async def classify(file: UploadFile = File(...)):
    if not (STATE["cnn"] or STATE["svm"]):
        raise HTTPException(503, "Model AI belum tersedia: " + "; ".join(f"{k}: {v}" for k, v in STATE["errors"].items()))
    data = await file.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise HTTPException(422, "Berkas kosong atau terlalu besar.")
    try:
        arr, pre_ms = common.preprocess_bytes(data)
    except Exception:
        raise HTTPException(422, "Berkas bukan gambar yang valid.")
    slugs = STATE["slugs"]
    out = {"mode": "real", "preprocess_ms": round(pre_ms, 2), "cnn": None, "svm": None, "classes": slugs,
           "note": "Saran kategori visual; bukan kepastian fakta."}
    if STATE["cnn"]:
        import torch

        model, meta = STATE["cnn"]
        t = time.perf_counter()
        with torch.no_grad():
            p = torch.softmax(model(torch.from_numpy(common.normalize(arr, meta["mean"], meta["std"])).unsqueeze(0)), 1)[0].numpy()
        ms = (time.perf_counter() - t) * 1000
        i = int(p.argmax())
        out["cnn"] = {"label": slugs[i], "confidence": float(p[i]), "probabilities": {s: float(p[k]) for k, s in enumerate(slugs)}, "inference_ms": round(ms, 2), "model_version": meta["model_version"]}
    if STATE["svm"]:
        import features as F

        pipe, meta = STATE["svm"]
        t = time.perf_counter()
        p = pipe.predict_proba(F.extract(arr)[None])[0]
        ms = (time.perf_counter() - t) * 1000
        i = int(np.argmax(p))
        out["svm"] = {"label": slugs[i], "confidence": float(p[i]), "probabilities": {s: float(p[k]) for k, s in enumerate(slugs)}, "inference_ms": round(ms, 2), "model_version": meta["model_version"]}
    return out
