"""AI Service (FastAPI): Gemini multimodal vision untuk klasifikasi visual kuliner."""
from __future__ import annotations

import io
import json
import logging
import os
import sys
import time
from pathlib import Path

from dotenv import dotenv_values, load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

AI_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_ROOT))
import common  # noqa: E402
from service import gemini_vision  # noqa: E402

CATEGORIES = Path(os.environ.get("AI_CATEGORIES", common.REPO_ROOT / "config" / "categories.json"))
MAX_BYTES = int(os.environ.get("AI_MAX_UPLOAD_BYTES", 8 * 1024 * 1024))
MAX_IMAGE_PIXELS = 40_000_000
ALLOWED_IMAGE_FORMATS = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}
CONFIDENCE_THRESHOLD = 70
Image.MAX_IMAGE_PIXELS = 40_000_000
logger = logging.getLogger(__name__)

SLUG_DISPLAY_NAMES = {
    "nasi-kuning-samarinda": "Nasi Kuning Samarinda",
    "ayam-cincane": "Ayam Cincane",
    "amplang-samarinda": "Amplang Samarinda",
}
SLUG_SENSORY_TAGS = {
    "nasi-kuning-samarinda": ["Kuning Kunyit & Santan", "Lauk Bumbu Habang", "Nasi Gurih"],
    "ayam-cincane": ["Bumbu Merah Cincane", "Ayam Bakar Kampung", "Rempah Khas Kutai"],
    "amplang-samarinda": ["Ikan Tenggiri / Belida", "Tekstur Renyah", "Bentuk Kuku Macan"],
}

from contextlib import asynccontextmanager  # noqa: E402


def _sensory_tags_for(candidate_slug: str | None, description: str = "") -> list[str]:
    if candidate_slug and candidate_slug in SLUG_SENSORY_TAGS:
        return list(SLUG_SENSORY_TAGS[candidate_slug])
    desc = (description or "").lower()
    tags: list[str] = []
    keyword_map = [
        ("kuning", "Warna Kuning"),
        ("kunyit", "Aroma Kunyit"),
        ("santan", "Gurih Santan"),
        ("merah", "Bumbu Merah"),
        ("bakar", "Aroma Panggang/Bakar"),
        ("panggang", "Tekstur Panggang"),
        ("renyah", "Tekstur Renyah"),
        ("kerupuk", "Kerupuk Gurih"),
        ("ikan", "Olahan Ikan"),
        ("ayam", "Olahan Ayam"),
        ("pedas", "Cita Rasa Pedas"),
        ("kuah", "Hidangan Berkuah"),
    ]
    for kw, tag in keyword_map:
        if kw in desc and tag not in tags:
            tags.append(tag)
        if len(tags) >= 3:
            break
    return tags


def _load_local_models() -> None:
    models_dir = Path(os.environ.get("AI_MODELS_DIR", AI_ROOT / "models"))
    STATE.update(
        cnn_model=None,
        cnn_meta=None,
        svm_pipeline=None,
        svm_meta=None,
        preprocess=None,
        local_model_error=None,
    )
    errors_list: list[str] = []
    prep_path = models_dir / "preprocess.json"
    if prep_path.exists():
        try:
            STATE["preprocess"] = json.loads(prep_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            errors_list.append(f"preprocess.json: {type(exc).__name__}")

    cnn_path = models_dir / "cnn.pt"
    if cnn_path.exists():
        try:
            import cnn as cnnlib  # noqa: E402

            model, meta = cnnlib.load_checkpoint(cnn_path)
            STATE["cnn_model"] = model
            STATE["cnn_meta"] = meta
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gagal memuat cnn.pt lokal: %s", exc)
            errors_list.append(f"cnn.pt: {type(exc).__name__}")

    svm_path = models_dir / "svm.joblib"
    if svm_path.exists():
        try:
            import joblib  # noqa: E402

            bundle = joblib.load(svm_path)
            if isinstance(bundle, dict) and "pipeline" in bundle and "meta" in bundle:
                STATE["svm_pipeline"] = bundle["pipeline"]
                STATE["svm_meta"] = bundle["meta"]
            else:
                errors_list.append("svm.joblib: format bundle tidak sesuai")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gagal memuat svm.joblib lokal: %s", exc)
            errors_list.append(f"svm.joblib: {type(exc).__name__}")

    if errors_list:
        STATE["local_model_error"] = "; ".join(errors_list)


def _configure_client() -> None:
    STATE.update(
        client=None,
        provider=None,
        error=None,
        api_verified=False,
        provider_error=None,
        slugs=common.load_class_slugs(CATEGORIES),
    )
    _load_local_models()
    model_name = gemini_vision.get_model_name()
    if not (model_name.startswith("gemini-") or model_name in gemini_vision.MODEL_FALLBACKS):
        STATE["error"] = f"GEMINI_MODEL '{model_name}' tidak didukung."
        return
    if not gemini_vision.schema_ready():
        STATE["error"] = "Schema output Gemini belum lengkap."
        return
    try:
        client, provider = gemini_vision.create_client(os.environ.get("GEMINI_API_KEY", ""))
    except gemini_vision.GeminiConfigurationError as exc:
        STATE["error"] = str(exc)
        return
    STATE.update(client=client, provider=provider)


def _load_gemini_environment() -> None:
    env_file = common.REPO_ROOT / ".env"
    load_dotenv(env_file, override=False)
    values = dotenv_values(env_file)
    for key in ("GEMINI_API_KEY", "GEMINI_MODEL"):
        if not os.environ.get(key, "").strip():
            value = values.get(key)
            if value and value.strip():
                os.environ[key] = value.strip()


@asynccontextmanager
async def lifespan(_app):
    _load_gemini_environment()
    _configure_client()
    try:
        yield
    finally:
        client = STATE["client"]
        if client is not None:
            await client.aio.aclose()
            client.close()


app = FastAPI(title="Katalog Kuliner - AI Service", version="0.1.0", lifespan=lifespan)
STATE: dict = {
    "client": None,
    "provider": None,
    "error": "GEMINI_API_KEY belum dikonfigurasi.",
    "api_verified": False,
    "provider_error": None,
    "slugs": None,
    "cnn_model": None,
    "cnn_meta": None,
    "svm_pipeline": None,
    "svm_meta": None,
    "preprocess": None,
    "local_model_error": None,
}


@app.get("/health")
def health():
    schema_ready = gemini_vision.schema_ready()
    model_name = gemini_vision.get_model_name()
    configured = (
        STATE["client"] is not None
        and STATE["provider"] is not None
        and schema_ready
        and (model_name.startswith("gemini-") or model_name in gemini_vision.MODEL_FALLBACKS)
    )
    cnn_loaded = STATE["cnn_model"] is not None
    svm_loaded = STATE["svm_pipeline"] is not None
    local_available = cnn_loaded or svm_loaded
    error = STATE["error"]
    provider_error = STATE["provider_error"]
    return {
        "status": (
            "not_configured" if (not configured and not local_available)
            else "degraded" if (not configured or provider_error)
            else "ok"
        ),
        "engine": "gemini_vision" if configured else ("local_fallback" if local_available else "gemini_vision"),
        "gemini_vision": configured,
        "provider": STATE["provider"],
        "model": gemini_vision.get_model_name(),
        "mode": "real" if (configured or local_available) else None,
        "structured_output_ready": schema_ready,
        "schema_fields": list(gemini_vision.REQUIRED_SCHEMA_FIELDS),
        "key_configured": STATE["client"] is not None,
        "api_verified": STATE["api_verified"],
        "provider_error": provider_error,
        "cnn": {"model_version": (STATE["cnn_meta"] or {}).get("model_version")} if cnn_loaded else None,
        "svm": {"model_version": (STATE["svm_meta"] or {}).get("model_version")} if svm_loaded else None,
        "local_models": {
            "available": local_available,
            "cnn_loaded": cnn_loaded,
            "cnn_version": (STATE["cnn_meta"] or {}).get("model_version"),
            "svm_loaded": svm_loaded,
            "svm_version": (STATE["svm_meta"] or {}).get("model_version"),
            "preprocess_loaded": STATE["preprocess"] is not None,
            "error": STATE["local_model_error"],
        },
        "legacy_models_loaded": local_available,
        "error": error,
        "errors": {"gemini": error} if error else {},
        "classes": STATE["slugs"],
    }


@app.get("/status")
def status():
    return health()


@app.post("/reload")
async def reload():
    old_client = STATE["client"]
    if old_client is not None:
        await old_client.aio.aclose()
        old_client.close()
    _load_gemini_environment()
    _configure_client()
    return health()


def _clean_image_bytes(data: bytes) -> bytes:
    """Strip base64 data URI header if present."""
    if data.startswith(b"data:image/"):
        import base64

        _, _, encoded = data.partition(b",")
        try:
            return base64.b64decode(encoded)
        except Exception:
            return data
    return data


def _validate_image(data: bytes, mime_type: str) -> None:
    expected_format = ALLOWED_IMAGE_FORMATS.get(mime_type)
    if not expected_format:
        raise HTTPException(415, "Format gambar harus JPEG, PNG, atau WebP.")
    try:
        with Image.open(io.BytesIO(data)) as image:
            actual_format = image.format
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS:
                raise HTTPException(422, "Resolusi gambar melebihi batas yang diizinkan.")
            image.verify()
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "Berkas bukan gambar yang valid atau gambar rusak.") from exc
    if actual_format != expected_format:
        raise HTTPException(415, "Tipe MIME tidak sesuai dengan format gambar sebenarnya.")


def _category_candidate(food_name: str, is_food: bool, slugs: list[str]) -> str | None:
    if not is_food:
        return None
    normalized = " ".join("".join(c.lower() if c.isalnum() else " " for c in food_name).split())
    if normalized.startswith("nasi kuning"):
        candidate = "nasi-kuning-samarinda"
    elif normalized.startswith("ayam cincane"):
        candidate = "ayam-cincane"
    elif normalized.startswith("amplang") or "kuku macan" in normalized:
        candidate = "amplang-samarinda"
    else:
        return None
    return candidate if candidate in slugs else None


def _classify_local(data: bytes, validation_ms: float, reason: str | None = None) -> dict:
    """Fallback inferensi menggunakan model lokal (cnn.pt & svm.joblib) saat Gemini tidak tersedia."""
    arr, pre_ms = common.preprocess_bytes(data)
    slugs = STATE["slugs"] or common.load_class_slugs(CATEGORIES)
    cnn_res = None
    svm_res = None

    if STATE["cnn_model"] is not None and STATE["cnn_meta"] is not None:
        import torch  # noqa: E402

        meta = STATE["cnn_meta"]
        mean = meta.get("mean") or (STATE["preprocess"] or {}).get("mean") or [0.5, 0.5, 0.5]
        std = meta.get("std") or (STATE["preprocess"] or {}).get("std") or [0.25, 0.25, 0.25]
        t0 = time.perf_counter()
        x = torch.from_numpy(common.normalize(arr, mean, std)).unsqueeze(0)
        with torch.no_grad():
            probs = torch.softmax(STATE["cnn_model"](x), 1)[0].numpy()
        inf_ms = (time.perf_counter() - t0) * 1000
        model_slugs = meta.get("classes") or slugs
        pred = common.prediction_from_probabilities(probs, model_slugs, threshold=common.DEFAULT_CONFIDENCE_THRESHOLD)
        cand = pred["candidate_label"]
        cnn_res = {
            **pred,
            "analysis": {
                "is_food": True,
                "food_name": SLUG_DISPLAY_NAMES.get(cand, cand) if pred["status"] == "classified" else "Kandidat Lokal",
                "confidence": int(round(pred["confidence"] * 100)),
                "description": f"Prediksi fallback model CNN lokal ({meta.get('arch', 'cnn')}).",
                "sensory_tags": _sensory_tags_for(cand),
                "category_candidate": cand,
                "status": pred["status"],
                "fallback_reason": reason,
            },
            "inference_ms": round(inf_ms, 2),
            "model_version": meta.get("model_version", "cnn-local"),
        }

    if STATE["svm_pipeline"] is not None and STATE["svm_meta"] is not None:
        import features as F  # noqa: E402

        meta = STATE["svm_meta"]
        t0 = time.perf_counter()
        feat = F.extract(arr)
        probs = STATE["svm_pipeline"].predict_proba(feat[None])[0]
        inf_ms = (time.perf_counter() - t0) * 1000
        model_slugs = meta.get("classes") or slugs
        pred = common.prediction_from_probabilities(probs, model_slugs, threshold=common.DEFAULT_CONFIDENCE_THRESHOLD)
        cand = pred["candidate_label"]
        svm_res = {
            **pred,
            "analysis": {
                "is_food": True,
                "food_name": SLUG_DISPLAY_NAMES.get(cand, cand) if pred["status"] == "classified" else "Kandidat Lokal",
                "confidence": int(round(pred["confidence"] * 100)),
                "description": "Prediksi fallback model SVM lokal (HSV+GLCM+LBP).",
                "sensory_tags": _sensory_tags_for(cand),
                "category_candidate": cand,
                "status": pred["status"],
                "fallback_reason": reason,
            },
            "inference_ms": round(inf_ms, 2),
            "model_version": meta.get("model_version", "svm-local"),
        }

    return {
        "mode": "real",
        "engine": "local_fallback",
        "gemini_vision": False,
        "fallback_used": True,
        "fallback_reason": reason,
        "provider": "local_models",
        "model": (STATE["cnn_meta"] or {}).get("model_version") or (STATE["svm_meta"] or {}).get("model_version"),
        "structured_output_ready": True,
        "api_verified": False,
        "preprocess_ms": round(validation_ms + pre_ms, 2),
        "gemini": None,
        "cnn": cnn_res,
        "svm": svm_res,
        "classes": slugs,
        "note": "Menggunakan fallback model lokal (CNN/SVM) karena layanan Gemini Vision tidak tersedia.",
    }


@app.post("/classify")
async def classify(file: UploadFile = File(...)):
    client = STATE["client"]
    local_available = STATE["cnn_model"] is not None or STATE["svm_pipeline"] is not None
    if client is None and not local_available:
        raise HTTPException(503, STATE["error"] or "GEMINI_API_KEY belum dikonfigurasi.")
    mime_type = (file.content_type or "image/jpeg").split(";")[0].strip().lower()
    raw_data = await file.read(MAX_BYTES + 1)
    if not raw_data or len(raw_data) > MAX_BYTES:
        raise HTTPException(422, "Berkas kosong atau terlalu besar.")
    data = _clean_image_bytes(raw_data)
    start = time.perf_counter()
    _validate_image(data, mime_type)
    validation_ms = (time.perf_counter() - start) * 1000
    if client is None:
        return _classify_local(data, validation_ms, reason=STATE["error"] or "GEMINI_API_KEY tidak tersedia")

    started = time.perf_counter()
    try:
        analysis = await gemini_vision.analyze_image(client, data, mime_type)
    except gemini_vision.GeminiRateLimitError as exc:
        STATE.update(api_verified=False, provider_error=str(exc))
        if local_available:
            logger.warning("Gemini rate-limited (429), menggunakan fallback model lokal.")
            return _classify_local(data, validation_ms, reason=str(exc))
        raise HTTPException(429, str(exc)) from exc
    except gemini_vision.GeminiConnectionError as exc:
        STATE.update(api_verified=False, provider_error=str(exc))
        logger.warning("Gemini connection error: %s", type(exc).__name__)
        if local_available:
            logger.warning("Gemini offline/connection error, menggunakan fallback model lokal.")
            return _classify_local(data, validation_ms, reason=str(exc))
        raise HTTPException(502, detail=str(exc)) from exc
    except gemini_vision.GeminiProviderError as exc:
        STATE.update(api_verified=False, provider_error=str(exc))
        logger.error("Gemini response error: %s", exc)
        if local_available:
            logger.warning("Gemini provider error, menggunakan fallback model lokal.")
            return _classify_local(data, validation_ms, reason=str(exc))
        original_code = getattr(exc.__cause__, "code", None) if exc.__cause__ else None
        status_code = original_code if isinstance(original_code, int) and 400 <= original_code < 500 else 502
        raise HTTPException(status_code, detail=str(exc)) from exc
    inference_ms = (time.perf_counter() - started) * 1000
    STATE.update(api_verified=True, provider_error=None)

    food_name = analysis.food_name.strip()
    if not analysis.is_food:
        food_name = "Bukan Makanan"
    candidate = _category_candidate(food_name, analysis.is_food, STATE["slugs"])
    if not analysis.is_food:
        status = "not_food"
    elif food_name.casefold() == "tidak dikenali" or (candidate and analysis.confidence < CONFIDENCE_THRESHOLD):
        status = "uncertain"
    elif candidate:
        status = "classified"
    else:
        status = "other_food"
    sensory_tags = _sensory_tags_for(candidate, analysis.description) if analysis.is_food else []
    details = {
        **analysis.model_dump(),
        "food_name": food_name,
        "category_candidate": candidate,
        "sensory_tags": sensory_tags,
        "status": status,
    }
    result = {
        "label": candidate if status == "classified" else None,
        "candidate_label": candidate,
        "status": status,
        "confidence": analysis.confidence / 100,
        "confidence_threshold": CONFIDENCE_THRESHOLD / 100,
        "probabilities": {},
        "analysis": details,
        "inference_ms": round(inference_ms, 2),
        "model_version": gemini_vision.get_model_name(),
    }
    logger.info(
        "Gemini status=%s candidate=%s confidence=%d",
        status, candidate, analysis.confidence,
    )
    return {
        "mode": "real",
        "engine": "gemini_vision",
        "gemini_vision": True,
        "provider": STATE["provider"],
        "model": gemini_vision.get_model_name(),
        "structured_output_ready": gemini_vision.schema_ready(),
        "api_verified": STATE["api_verified"],
        "preprocess_ms": round(validation_ms, 2),
        "gemini": result,
        "cnn": None,
        "svm": None,
        "classes": STATE["slugs"],
        "note": "Saran visual Gemini; confidence bukan probabilitas terkalibrasi dan estimasi kalori hanya perkiraan.",
    }
