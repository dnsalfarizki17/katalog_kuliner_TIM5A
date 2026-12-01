"""AI Service (FastAPI): Gemini multimodal vision untuk klasifikasi visual kuliner."""
from __future__ import annotations

import io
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

from contextlib import asynccontextmanager  # noqa: E402


def _configure_client() -> None:
    STATE.update(
        client=None,
        provider=None,
        error=None,
        api_verified=False,
        provider_error=None,
        slugs=common.load_class_slugs(CATEGORIES),
    )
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
    error = STATE["error"]
    provider_error = STATE["provider_error"]
    return {
        "status": (
            "not_configured" if not configured
            else "degraded" if provider_error
            else "ok"
        ),
        "engine": "gemini_vision",
        "gemini_vision": configured,
        "provider": STATE["provider"],
        "model": gemini_vision.get_model_name(),
        "mode": "real" if configured else None,
        "structured_output_ready": schema_ready,
        "schema_fields": list(gemini_vision.REQUIRED_SCHEMA_FIELDS),
        "key_configured": STATE["client"] is not None,
        "api_verified": STATE["api_verified"],
        "provider_error": provider_error,
        "cnn": None,
        "svm": None,
        "legacy_models_loaded": False,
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


@app.post("/classify")
async def classify(file: UploadFile = File(...)):
    client = STATE["client"]
    if client is None:
        raise HTTPException(503, STATE["error"] or "GEMINI_API_KEY belum dikonfigurasi.")
    mime_type = (file.content_type or "image/jpeg").split(";")[0].strip().lower()
    raw_data = await file.read(MAX_BYTES + 1)
    if not raw_data or len(raw_data) > MAX_BYTES:
        raise HTTPException(422, "Berkas kosong atau terlalu besar.")
    data = _clean_image_bytes(raw_data)
    start = time.perf_counter()
    _validate_image(data, mime_type)
    validation_ms = (time.perf_counter() - start) * 1000
    started = time.perf_counter()
    try:
        analysis = await gemini_vision.analyze_image(client, data, mime_type)
    except gemini_vision.GeminiRateLimitError as exc:
        STATE.update(api_verified=False, provider_error=str(exc))
        raise HTTPException(429, str(exc)) from exc
    except gemini_vision.GeminiConnectionError as exc:
        STATE.update(api_verified=False, provider_error=str(exc))
        logger.warning("Gemini connection error: %s", type(exc).__name__)
        raise HTTPException(502, detail=str(exc)) from exc
    except gemini_vision.GeminiProviderError as exc:
        STATE.update(api_verified=False, provider_error=str(exc))
        logger.error("Gemini response error: %s", exc)
        # Preserve the original HTTP status from Gemini when meaningful
        # (e.g. 403 Forbidden, 400 Bad Request) instead of masking as 502.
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
    details = {
        **analysis.model_dump(),
        "food_name": food_name,
        "category_candidate": candidate,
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
