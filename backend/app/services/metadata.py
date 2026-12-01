"""Pembuat metadata JSON final (standar ERC-721 + properti katalog).

Hanya memuat informasi publik yang memang diperlukan. TIDAK memuat email, kata sandi,
catatan internal kurator, atau lokasi. Nama kontributor hanya dimuat jika ada persetujuan publikasi.
"""
from __future__ import annotations

import json

from ..models import Dish

METADATA_SCHEMA = "katalog-kuliner/metadata/v1"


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
    return {
        "schema": METADATA_SCHEMA,
        "name": dish.name,
        "description": dish.story or "",
        "image": image_url or f"ipfs://{image_cid}",
        "image_mime": image_mime,
        "external_url": None,
        "attributes": [
            {"trait_type": "ID Karya", "value": dish.work_id},
            {"trait_type": "Kategori", "value": dish.category.name if dish.category else None},
            {"trait_type": "Asal Daerah", "value": dish.origin_region},
        ],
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
