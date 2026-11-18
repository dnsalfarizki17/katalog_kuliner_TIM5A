"""Klien HTTP untuk AI Service (AI/service). Backend tidak memuat model sendiri."""
from __future__ import annotations

import httpx

from ..config import get_settings


class AIUnavailable(RuntimeError):
    """AI Service/model tidak dapat dipakai (service mati, model belum dilatih, dsb.)."""


def classify(image_bytes: bytes, filename: str = "image") -> dict:
    s = get_settings()
    try:
        r = httpx.post(
            f"{s.ai_service_url.rstrip('/')}/classify",
            files={"file": (filename, image_bytes, "application/octet-stream")},
            timeout=s.ai_service_timeout,
        )
    except httpx.HTTPError as e:
        raise AIUnavailable(f"AI Service tidak dapat dihubungi ({type(e).__name__}).") from e
    if r.status_code == 503:
        detail = _detail(r)
        raise AIUnavailable(detail or "Model AI belum tersedia.")
    if r.status_code != 200:
        raise AIUnavailable(f"AI Service mengembalikan status {r.status_code}: {_detail(r)}")
    return r.json()


def health() -> dict:
    s = get_settings()
    try:
        r = httpx.get(f"{s.ai_service_url.rstrip('/')}/health", timeout=5)
        return r.json() if r.status_code == 200 else {"status": "error", "http": r.status_code}
    except httpx.HTTPError as e:
        return {"status": "unreachable", "error": type(e).__name__}


def _detail(r: httpx.Response) -> str:
    try:
        d = r.json().get("detail")
        return d if isinstance(d, str) else str(d)
    except Exception:
        return r.text[:200]
