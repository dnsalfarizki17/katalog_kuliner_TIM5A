"""Klien HTTP untuk Gemini Vision AI Service. Backend tidak memuat model sendiri."""
from __future__ import annotations

import httpx

from ..config import get_settings

GEMINI_MODELS = {
    "gemini-2.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
}
GEMINI_PROVIDERS = {"vertex_ai_express", "gemini_api"}
GEMINI_SCHEMA_FIELDS = (
    "is_food",
    "food_name",
    "confidence",
    "description",
    "estimated_calories",
)


class AIUnavailable(RuntimeError):
    """AI Service Gemini tidak siap atau tidak dapat dipakai."""


class AIRateLimited(AIUnavailable):
    """AI Service menolak permintaan karena kuota atau rate limit."""


def _is_local_fallback_ready(service_health: dict) -> bool:
    local = service_health.get("local_models")
    return isinstance(local, dict) and local.get("available") is True


def _is_gemini_ready(service_health: dict) -> bool:
    provider = service_health.get("provider")
    schema_fields = service_health.get("schema_fields")
    model_name = str(service_health.get("model", ""))
    return (
        service_health.get("status") in {"ok", "degraded"}
        and service_health.get("mode") == "real"
        and service_health.get("engine") == "gemini_vision"
        and service_health.get("gemini_vision") is True
        and (model_name in GEMINI_MODELS or model_name.startswith("gemini-"))
        and isinstance(provider, str)
        and provider in GEMINI_PROVIDERS
        and service_health.get("structured_output_ready") is True
        and isinstance(schema_fields, list)
        and all(field in schema_fields for field in GEMINI_SCHEMA_FIELDS)
    )


def classify(image_bytes: bytes, filename: str = "image", mime_type: str = "image/jpeg") -> dict:
    s = get_settings()
    service_health = health()
    if not _is_gemini_ready(service_health) and not _is_local_fallback_ready(service_health):
        detail = service_health.get("provider_error") or service_health.get("error") or service_health.get("errors")
        detail = f" ({detail})" if detail else ""
        raise AIUnavailable(f"Klasifikasi AI belum tersedia{detail}")
    try:
        r = httpx.post(
            f"{s.ai_service_url.rstrip('/')}/classify",
            files={"file": (filename, image_bytes, mime_type)},
            timeout=s.ai_service_timeout,
        )
    except httpx.HTTPError as e:
        raise AIUnavailable(f"AI Service tidak dapat dihubungi ({type(e).__name__}).") from e
    if r.status_code == 503:
        detail = _detail(r)
        raise AIUnavailable(detail or "Model AI belum tersedia.")
    if r.status_code == 429:
        detail = _detail(r)
        raise AIRateLimited(detail or "Kuota AI habis atau permintaan terlalu sering.")
    if r.status_code != 200:
        detail_text = _detail(r)
        # Propagate 4xx errors from AI Service (e.g. 403 Forbidden, 400 Bad Request)
        # so the frontend sees the real Gemini error instead of a generic 503.
        if 400 <= r.status_code < 500:
            raise AIUnavailable(f"AI Service (HTTP {r.status_code}): {detail_text}")
        raise AIUnavailable(f"AI Service mengembalikan status {r.status_code}: {detail_text}")
    return r.json()


def health() -> dict:
    s = get_settings()
    try:
        r = httpx.get(f"{s.ai_service_url.rstrip('/')}/health", timeout=5)
        if r.status_code != 200:
            return {"status": "error", "http": r.status_code}
        result = r.json()
        if result.get("status") == "ok" and not _is_gemini_ready(result) and not _is_local_fallback_ready(result):
            return {
                **result,
                "status": "legacy_service",
                "error": (
                    "Kontrak readiness AI tidak cocok dengan engine Gemini yang diharapkan. "
                    "Restart service AI untuk memuat konfigurasi terbaru."
                ),
            }
        return result
    except httpx.HTTPError as e:
        return {"status": "unreachable", "error": type(e).__name__}


def _detail(r: httpx.Response) -> str:
    try:
        d = r.json().get("detail")
        return d if isinstance(d, str) else str(d)
    except Exception:
        return r.text[:200]
