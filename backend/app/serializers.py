from __future__ import annotations

from fastapi import Request

from .config import get_settings
from .models import AIPrediction, Dish, DishStatus, User

PUBLIC_STATUSES = {DishStatus.published}
EDITABLE = {DishStatus.draft, DishStatus.revision}


def status_label(s: DishStatus) -> str:
    return {
        DishStatus.draft: "Draft",
        DishStatus.submitted: "Diajukan",
        DishStatus.reviewing: "Ditinjau",
        DishStatus.revision: "Perlu revisi",
        DishStatus.rejected: "Ditolak",
        DishStatus.approved: "Disetujui (belum diterbitkan)",
        DishStatus.publishing: "Sedang diterbitkan",
        DishStatus.published: "Diterbitkan on-chain",
        DishStatus.failed: "Gagal diterbitkan",
    }[s]


def can_view(d: Dish, user: User | None) -> bool:
    if d.status in PUBLIC_STATUSES:
        return True
    if not user:
        return False
    if user.role.value == "curator" and d.status != DishStatus.draft:
        return True
    return d.creator_id == user.id


def image_out(img) -> dict:
    return {
        "id": img.id,
        "url": f"/api/images/{img.id}",
        "width": img.width,
        "height": img.height,
        "mime": img.mime,
        "is_primary": img.is_primary,
        "sha256": img.sha256,
        "cid": img.cid,
        "is_demo": img.is_demo,
    }


def prediction_out(p: AIPrediction) -> dict:
    probabilities = p.probabilities or {}
    details = p.details or {}
    candidate_slug = details.get("category_candidate") or (max(probabilities, key=probabilities.get) if probabilities else p.predicted_slug)
    status = (
        "unverified" if p.service_mode == "synthetic_test"
        else details.get("status") or ("uncertain" if p.predicted_slug is None else "classified")
    )
    return {
        "id": p.id,
        "image_id": p.image_id,
        "model_kind": p.model_kind,
        "model_version": p.model_version,
        "predicted_slug": p.predicted_slug,
        "candidate_slug": candidate_slug,
        "status": status,
        "confidence": p.confidence,
        "probabilities": probabilities,
        "analysis": details or None,
        "preprocess_ms": p.preprocess_ms,
        "inference_ms": p.inference_ms,
        "service_mode": p.service_mode,
        "corrected_category_id": p.corrected_category_id,
        "corrected_at": p.corrected_at.isoformat() if p.corrected_at else None,
        "created_at": p.created_at.isoformat(),
    }


def asset_out(d: Dish) -> dict | None:
    a = d.asset
    if not a:
        return None
    s = get_settings()
    tx_url = f"{s.explorer_tx_url}{a.mint_tx_hash}" if s.explorer_tx_url else None
    return {
        "token_id": a.token_id,
        "chain_id": a.chain_id,
        "contract_address": a.contract_address,
        "token_uri": a.token_uri,
        "creator_address": a.creator_address,
        "curator_address": a.curator_address,
        "mint_tx_hash": a.mint_tx_hash,
        "block_number": a.block_number,
        "gas_used": a.gas_used,
        "image_cid": a.image_cid,
        "metadata_cid": a.metadata_cid,
        "explorer_tx_url": tx_url,
        "minted_at": a.minted_at.isoformat(),
    }


def dish_card(d: Dish) -> dict:
    prim = next((i for i in d.images if i.is_primary), d.images[0] if d.images else None)
    story_text = (d.story or "").strip()
    story_excerpt = (story_text[:130].rstrip() + "…") if len(story_text) > 130 else (story_text or None)
    return {
        "work_id": d.work_id,
        "id": d.id,
        "name": d.name,
        "category": {"slug": d.category.slug, "name": d.category.name, "is_provisional": d.category.is_provisional} if d.category else None,
        "origin_region": d.origin_region,
        "status": d.status.value,
        "status_label": status_label(d.status),
        "is_demo": d.is_demo,
        "image_url": f"/api/images/{prim.id}" if prim else None,
        "token_id": d.asset.token_id if d.asset else None,
        "story": story_text or None,
        "story_excerpt": story_excerpt,
        "source_summary": d.facts[0].citation if d.facts else None,
        "license": {"code": d.license.code, "name": d.license.name} if d.license else None,
        "owner_address": d.asset.creator_address if d.asset else None,
        "contract_address": d.asset.contract_address if d.asset else None,
        "chain_id": d.asset.chain_id if d.asset else None,
        "mint_tx_hash": d.asset.mint_tx_hash if d.asset else None,
        "token_uri": d.asset.token_uri if d.asset else d.token_uri,
        "minted_at": d.asset.minted_at.isoformat() if d.asset and d.asset.minted_at else None,
    }


def dish_detail(d: Dish, viewer: User | None, full: bool = False) -> dict:
    """full=True untuk pemilik/kurator (memuat catatan internal, prediksi AI, riwayat)."""
    contributor = d.contributor
    out = dish_card(d)
    out.update(
        {
            "story": d.story,
            "story_ai_assisted": d.story_ai_assisted,
            "images": [image_out(i) for i in d.images],
            "sources": [{"id": s.id, "citation": s.citation, "url": s.url, "source_type": s.source_type} for s in d.facts],
            "facts": [
                {"id": f.id, "kind": f.kind, "text": f.text, "source_id": f.source_id, "source": f.source.citation if f.source else None}
                for f in d.fact_items
            ],
            "license": {"code": d.license.code, "name": d.license.name, "url": d.license.url, "permission_note": d.permission_note} if d.license else None,
            "contributor": {
                "name": contributor.name if (contributor and (contributor.public_consent or full)) else None,
                "role_description": contributor.role_description if contributor else None,
                "public_consent": contributor.public_consent if contributor else False,
            },
            "creator_display_name": d.creator.display_name if full else (contributor.name if contributor and contributor.public_consent else None),
            "metadata_cid": d.metadata_cid,
            "token_uri": d.token_uri,
            "asset": asset_out(d),
            "ai": {
                "disclosure": "Kategori dan draf narasi dapat dibantu AI dan selalu ditinjau manusia; keluaran AI adalah saran, bukan kepastian fakta.",
                "story_ai_assisted": d.story_ai_assisted,
            },
            "created_at": d.created_at.isoformat(),
            "updated_at": d.updated_at.isoformat(),
        }
    )
    if full:
        out.update(
            {
                "curator_note": d.curator_note,
                "creator_id": d.creator_id,
                "predictions": [prediction_out(p) for p in d.predictions],
                "stories": [
                    {
                        "id": s.id,
                        "version": s.version,
                        "instruction": s.instruction,
                        "text": s.text,
                        "status": s.status,
                        "provider": s.provider,
                        "model_name": s.model_name,
                        "created_at": s.created_at.isoformat(),
                    }
                    for s in d.stories
                ],
                "reviews": [
                    {"id": r.id, "action": r.action, "note": r.note, "reviewer": r.reviewer.display_name, "created_at": r.created_at.isoformat()}
                    for r in d.reviews
                ],
                "transactions": [
                    {
                        "id": t.id,
                        "kind": t.kind,
                        "status": t.status,
                        "tx_hash": t.tx_hash,
                        "chain_id": t.chain_id,
                        "gas_used": t.gas_used,
                        "error": t.error,
                        "created_at": t.created_at.isoformat(),
                    }
                    for t in d.transactions
                ],
            }
        )
    return out
