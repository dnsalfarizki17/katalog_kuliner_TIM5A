"""Pembuat metadata JSON final (standar ERC-721 + properti katalog).

Hanya memuat informasi publik yang memang diperlukan. TIDAK memuat email, kata sandi,
catatan internal kurator, atau lokasi. Nama kontributor hanya dimuat jika ada persetujuan publikasi.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from ..models import Dish

METADATA_SCHEMA = "katalog-kuliner/metadata/v1"


def _sensory_attribute(dish: Dish, category_prediction: dict | None) -> str | None:
    pred_tags = (category_prediction or {}).get("sensory_tags")
    if isinstance(pred_tags, list) and pred_tags:
        joined = ", ".join(str(t).strip() for t in pred_tags if str(t).strip())
        if joined:
            return joined
    ciri = [f.text.strip() for f in dish.fact_items if f.kind in ("ciri-khas", "bahan") and f.text.strip()]
    if ciri:
        return "; ".join(ciri[:2])[:140]
    return None


def build_metadata(
    dish: Dish,
    image_cid: str,
    image_mime: str,
    creator_address: str,
    category_prediction: dict | None,
    story_info: dict,
    image_url: str | None = None,
) -> dict:
    contributor = dish.contributor
    contrib_name = contributor.name if contributor and contributor.public_consent else None
    created_dt = dish.created_at or datetime.now(timezone.utc)
    if created_dt.tzinfo is None:
        created_dt = created_dt.replace(tzinfo=timezone.utc)
    created_iso = created_dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    attributes = [
        {"trait_type": "ID Karya", "value": dish.work_id},
        {"trait_type": "Kategori", "value": dish.category.name if dish.category else None},
        {"trait_type": "Asal Daerah", "value": dish.origin_region},
    ]
    if category_prediction and category_prediction.get("confidence") is not None:
        conf_val = float(category_prediction["confidence"])
        conf_pct = round(conf_val * 100 if conf_val <= 1.0 else conf_val, 1)
        attributes.append({"trait_type": "Keyakinan AI", "value": f"{conf_pct}%"})
    sensory_val = _sensory_attribute(dish, category_prediction)
    if sensory_val:
        attributes.append({"trait_type": "Atribut Sensorik", "value": sensory_val})
    if dish.license:
        attributes.append({"trait_type": "Lisensi", "value": dish.license.name or dish.license.code})

    return {
        "schema": METADATA_SCHEMA,
        "standard": "ERC-721 Metadata JSON Schema",
        "createdAt": created_iso,
        "name": dish.name,
        "description": dish.story or "",
        "image": image_url or f"ipfs://{image_cid}",
        "image_mime": image_mime,
        "external_url": None,
        "attributes": attributes,
        "properties": {
            "work_id": dish.work_id,
            "category": {
                "slug": dish.category.slug if dish.category else None,
                "name": dish.category.name if dish.category else None,
                "provisional": bool(dish.category.is_provisional) if dish.category else None,
            },
            "origin_region": dish.origin_region,
            "creator": {"address": creator_address, "attribution_name": contrib_name},
            "facts": [
                {
                    "kind": f.kind,
                    "text": f.text,
                    "source": f.source.citation if f.source else None,
                }
                for f in dish.fact_items
            ],
            "sources": [{"citation": s.citation, "url": s.url, "type": s.source_type} for s in dish.facts],
            "license": {
                "code": dish.license.code if dish.license else None,
                "name": dish.license.name if dish.license else None,
                "url": dish.license.url if dish.license else None,
                "permission_note": dish.permission_note,
            },
            "ai_assistance": {
                "category_prediction": category_prediction,
                "story": story_info,
                "note": "Keluaran AI adalah saran yang ditinjau manusia; bukan kepastian fakta.",
            },
            "demo": bool(dish.is_demo),
        },
    }


def canonical_json(obj: dict) -> bytes:
    """Serialisasi deterministik agar CID dan sha256 dapat direproduksi."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
