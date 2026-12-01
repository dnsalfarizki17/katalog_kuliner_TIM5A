"""Pengajuan karya oleh kreator: CRUD draf, upload foto, klasifikasi AI, draf narasi LLM, pengajuan."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import (
    AIGeneratedStory, AIPrediction, Category, Contributor, Dish, DishFact, DishImage, DishStatus, License, Review, Role, Source, User,
)
from ..schemas import CorrectCategoryIn, DishIn, StoryAcceptIn, StoryGenerateIn
from ..security import get_current_user, require_creator
from ..serializers import EDITABLE, dish_card, dish_detail
from ..services import ai_client, llm
from ..services.images import InvalidImage, sanitize_image

router = APIRouter(prefix="/api", tags=["kreator"])


def own_dish(db: Session, dish_id: int, user: User) -> Dish:
    d = db.get(Dish, dish_id)
    if not d or (d.creator_id != user.id and user.role != Role.curator):
        raise HTTPException(404, "Karya tidak ditemukan.")
    return d


def own_editable(db: Session, dish_id: int, user: User) -> Dish:
    d = db.get(Dish, dish_id)
    if not d or d.creator_id != user.id:
        raise HTTPException(404, "Karya tidak ditemukan.")
    if d.status not in EDITABLE:
        raise HTTPException(409, f"Karya berstatus '{d.status.value}' dan tidak dapat diubah.")
    return d


def _apply_dish_in(db: Session, d: Dish, body: DishIn, user: User):
    d.name = body.name.strip()
    d.origin_region = body.origin_region
    d.story = body.story
    d.permission_note = body.permission_note
    if body.category_slug:
        cat = db.scalar(select(Category).where(Category.slug == body.category_slug))
        if not cat:
            raise HTTPException(422, "Kategori tidak dikenal.")
        d.category_id = cat.id
    else:
        d.category_id = None
    if body.license_code:
        lic = db.scalar(select(License).where(License.code == body.license_code))
        if not lic:
            raise HTTPException(422, "Lisensi tidak dikenal.")
        d.license_id = lic.id
    else:
        d.license_id = None
    if body.contributor_name:
        c = d.contributor or Contributor(user_id=user.id)
        c.name, c.role_description, c.public_consent = body.contributor_name.strip(), body.contributor_role, body.public_consent
        d.contributor = c
    # ganti seluruh sumber & fakta (karya masih draf/revisi)
    d.fact_items.clear()
    d.facts.clear()
    db.flush()
    srcs = []
    for s in body.sources:
        src = Source(citation=s.citation.strip(), url=s.url, source_type=s.source_type)
        d.facts.append(src)
        srcs.append(src)
    db.flush()
    for f in body.facts:
        if f.source_index is not None and f.source_index >= len(srcs):
            raise HTTPException(422, "source_index pada fakta di luar daftar sumber.")
        d.fact_items.append(DishFact(kind=f.kind, text=f.text.strip(), source_id=srcs[f.source_index].id if f.source_index is not None else None))


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    from ..config import categories_provisional

    rows = db.scalars(select(Category).order_by(Category.sort_order)).all()
    return {"provisional": categories_provisional(), "categories": [{"id": c.id, "slug": c.slug, "name": c.name, "description": c.description, "is_provisional": c.is_provisional} for c in rows]}


@router.get("/licenses")
def licenses(db: Session = Depends(get_db)):
    return [{"code": l.code, "name": l.name, "url": l.url} for l in db.scalars(select(License)).all()]


@router.post("/dishes", status_code=201)
def create_dish(body: DishIn, user: User = Depends(require_creator), db: Session = Depends(get_db)):
    d = Dish(work_id=f"TMP-{uuid.uuid4().hex[:12]}", name=body.name.strip(), creator_id=user.id, status=DishStatus.draft)
    db.add(d)
    db.flush()
    d.work_id = f"FOOD-{d.id:03d}"
    _apply_dish_in(db, d, body, user)
    db.commit()
    db.refresh(d)
    return dish_detail(d, user, full=True)


@router.put("/dishes/{dish_id}")
def update_dish(dish_id: int, body: DishIn, user: User = Depends(require_creator), db: Session = Depends(get_db)):
    d = own_editable(db, dish_id, user)
    _apply_dish_in(db, d, body, user)
    db.commit()
    db.refresh(d)
    return dish_detail(d, user, full=True)


@router.get("/me/dishes")
def my_dishes(user: User = Depends(require_creator), db: Session = Depends(get_db)):
    rows = db.scalars(select(Dish).where(Dish.creator_id == user.id).order_by(Dish.id.desc())).all()
    return [{**dish_card(d), "curator_note": d.curator_note, "updated_at": d.updated_at.isoformat()} for d in rows]


@router.get("/me/dishes/{dish_id}")
def my_dish_detail(dish_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = own_dish(db, dish_id, user)
    if user.role == Role.curator and d.status == DishStatus.draft:
        raise HTTPException(404, "Karya tidak ditemukan.")
    return dish_detail(d, user, full=True)


# ---------- foto ----------
@router.post("/dishes/{dish_id}/images", status_code=201)
async def upload_image(dish_id: int, file: UploadFile = File(...), user: User = Depends(require_creator), db: Session = Depends(get_db)):
    d = own_editable(db, dish_id, user)
    s = get_settings()
    raw = await file.read(s.max_upload_bytes + 1)
    try:
        clean = sanitize_image(raw)
    except InvalidImage as e:
        raise HTTPException(422, str(e))
    if any(i.sha256 == clean.sha256 for i in d.images):
        raise HTTPException(409, "Foto yang sama sudah diunggah pada karya ini.")
    fname = f"{clean.sha256[:24]}-{uuid.uuid4().hex[:8]}.{clean.ext}"
    (s.storage_dir / "images").mkdir(parents=True, exist_ok=True)
    (s.storage_dir / "images" / fname).write_bytes(clean.data)
    img = DishImage(
        dish_id=d.id, filename=fname, original_name=(file.filename or "")[:255], mime=clean.mime, width=clean.width, height=clean.height,
        size_bytes=len(clean.data), sha256=clean.sha256, is_primary=not d.images,
    )
    db.add(img)
    db.commit()
    return {"id": img.id, "url": f"/api/images/{img.id}", "sha256": img.sha256, "is_primary": img.is_primary, "width": img.width, "height": img.height}


@router.delete("/dishes/{dish_id}/images/{image_id}", status_code=204)
def delete_image(dish_id: int, image_id: int, user: User = Depends(require_creator), db: Session = Depends(get_db)):
    d = own_editable(db, dish_id, user)
    img = next((i for i in d.images if i.id == image_id), None)
    if not img:
        raise HTTPException(404, "Foto tidak ditemukan.")
    (get_settings().storage_dir / "images" / img.filename).unlink(missing_ok=True)
    was_primary = img.is_primary
    d.images.remove(img)
    db.flush()
    if was_primary and d.images:
        d.images[0].is_primary = True
    db.commit()


# ---------- AI klasifikasi ----------
def run_classification(db: Session, d: Dish, image: DishImage) -> list[AIPrediction]:
    path = get_settings().storage_dir / "images" / image.filename
    if not path.exists():
        from ..config import BACKEND_ROOT, REPO_ROOT
        for alt_base in (
            BACKEND_ROOT / "backend" / "storage",
            REPO_ROOT / "backend" / "storage",
            BACKEND_ROOT / "storage",
        ):
            alt_file = alt_base / "images" / image.filename
            if alt_file.exists():
                path = alt_file
                break
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        raise HTTPException(410, "Berkas foto hilang dari penyimpanan.")
    try:
        res = ai_client.classify(data, image.filename, image.mime)
    except ai_client.AIRateLimited as e:
        raise HTTPException(429, {"code": "ai_rate_limited", "message": str(e)})
    except ai_client.AIUnavailable as e:
        # Propagate the original HTTP status when it's a 4xx client error
        # (e.g. 403 from invalid/misconfigured API key) so the UI can show it.
        msg = str(e)
        code = 503
        for c in (403, 401, 400):
            if f"HTTP {c}" in msg:
                code = c
                break
        raise HTTPException(code, {"code": "ai_unavailable", "message": msg})
    out = []
    for kind in ("gemini", "cnn", "svm"):
        r = res.get(kind)
        if not r:
            continue
        p = AIPrediction(
            dish_id=d.id, image_id=image.id, model_kind=kind, model_version=r.get("model_version"),
            predicted_slug=r.get("label"), confidence=r.get("confidence"), probabilities=r.get("probabilities"),
            details=r.get("analysis"),
            preprocess_ms=res.get("preprocess_ms"), inference_ms=r.get("inference_ms"), service_mode=res.get("mode", "real"),
        )
        db.add(p)
        out.append(p)
    if not out:
        raise HTTPException(503, {"code": "ai_unavailable", "message": "AI Service tidak mengembalikan prediksi (model belum tersedia)."})
    db.commit()
    return out


@router.post("/dishes/{dish_id}/classify")
def classify_dish(dish_id: int, image_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = own_dish(db, dish_id, user)
    if user.role == Role.creator and d.status not in EDITABLE:
        raise HTTPException(409, "Karya tidak dapat diubah pada status ini.")
    image = next((i for i in d.images if (i.id == image_id if image_id else i.is_primary)), None)
    if not image:
        raise HTTPException(422, "Unggah foto utama terlebih dahulu.")
    preds = run_classification(db, d, image)
    from ..serializers import prediction_out

    return {"predictions": [prediction_out(p) for p in preds], "note": "Hasil AI hanyalah saran kategori visual dan harus ditinjau manusia."}


@router.post("/dishes/{dish_id}/category")
def correct_category(dish_id: int, body: CorrectCategoryIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Koreksi kategori oleh kreator (saat draf/revisi) atau kurator (saat ditinjau). Dicatat."""
    d = own_dish(db, dish_id, user)
    if user.role == Role.creator and d.status not in EDITABLE:
        raise HTTPException(409, "Karya tidak dapat diubah pada status ini.")
    if user.role == Role.curator and d.status not in (DishStatus.submitted, DishStatus.reviewing):
        raise HTTPException(409, "Kurator hanya dapat mengoreksi kategori saat karya diajukan/ditinjau.")
    cat = db.scalar(select(Category).where(Category.slug == body.category_slug))
    if not cat:
        raise HTTPException(422, "Kategori tidak dikenal.")
    old = d.category.slug if d.category else None
    d.category_id = cat.id
    now = datetime.now(timezone.utc)
    q = [p for p in d.predictions if (body.prediction_id is None or p.id == body.prediction_id)]
    for p in q[-2:] if body.prediction_id is None else q:
        p.corrected_category_id, p.corrected_by, p.corrected_at = cat.id, user.id, now
    db.add(Review(dish_id=d.id, reviewer_id=user.id, action="correct_category", note=f"{old or '-'} -> {cat.slug}"))
    db.commit()
    return {"category": {"slug": cat.slug, "name": cat.name}}


# ---------- LLM ----------
def _story_history(d: Dish) -> list[dict]:
    return [{"instruction": s.instruction, "text": s.text} for s in d.stories if s.status in ("draft", "accepted")]


@router.post("/dishes/{dish_id}/story/generate")
def generate_story(dish_id: int, body: StoryGenerateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = own_dish(db, dish_id, user)
    if user.role == Role.creator and d.status not in EDITABLE:
        raise HTTPException(409, "Karya tidak dapat diubah pada status ini.")
    if user.role == Role.curator and d.status not in (DishStatus.submitted, DishStatus.reviewing):
        raise HTTPException(409, "Kurator hanya dapat membuat draf saat karya diajukan/ditinjau.")
    try:
        res = llm.generate_draft(d, body.instruction, _story_history(d))
    except llm.LLMNotConfigured as e:
        raise HTTPException(503, {"code": "llm_not_configured", "message": str(e)})
    except llm.InsufficientFacts as e:
        raise HTTPException(422, {"code": "insufficient_facts", "message": str(e)})
    except llm.LLMError as e:
        raise HTTPException(502, {"code": "llm_failed", "message": str(e)})
    version = (max((s.version for s in d.stories), default=0)) + 1
    row = AIGeneratedStory(
        dish_id=d.id, version=version, instruction=body.instruction, text=res.text, status="draft" if res.kind == "draft" else "refused",
        provider=res.provider, model_name=res.model_name, system_prompt=res.system_prompt, user_prompt=res.user_prompt,
        context_json=res.context, params=res.params, created_by=user.id,
    )
    db.add(row)
    db.commit()
    return {"id": row.id, "version": version, "kind": res.kind, "text": res.text, "provider": res.provider, "model_name": res.model_name}


@router.post("/dishes/{dish_id}/story/accept")
def accept_story(dish_id: int, body: StoryAcceptIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Manusia memeriksa dan menerima (boleh menyunting) draf; baru setelah itu menjadi narasi karya."""
    d = own_dish(db, dish_id, user)
    if user.role == Role.creator and d.status not in EDITABLE:
        raise HTTPException(409, "Karya tidak dapat diubah pada status ini.")
    if user.role == Role.curator and d.status not in (DishStatus.submitted, DishStatus.reviewing):
        raise HTTPException(409, "Status karya tidak memungkinkan.")
    story = next((s for s in d.stories if s.id == body.story_id and s.status == "draft"), None) if body.story_id else None
    if body.story_id and not story:
        raise HTTPException(404, "Draf tidak ditemukan atau bukan draf yang dapat diterima.")
    text = (body.text or (story.text if story else "")).strip()
    if not text:
        raise HTTPException(422, "Teks narasi kosong.")
    for s in d.stories:
        if s.status == "accepted":
            s.status = "discarded"
    if story:
        story.status = "accepted"
    d.story, d.story_ai_assisted = text, bool(story)
    db.commit()
    return {"story": d.story, "ai_assisted": d.story_ai_assisted, "edited_after_draft": bool(story and story.text.strip() != text)}


# ---------- pengajuan ----------
def _validate_submission(d: Dish, creator: User) -> list[str]:
    errs = []
    if not d.images:
        errs.append("Unggah minimal satu foto.")
    if not d.category_id:
        errs.append("Pilih kategori hidangan (boleh mengikuti saran AI setelah Anda tinjau).")
    if not d.origin_region:
        errs.append("Isi asal daerah.")
    if not (d.story or "").strip():
        errs.append("Cerita kuliner belum diisi.")
    if not d.facts:
        errs.append("Cantumkan minimal satu sumber informasi.")
    if not d.fact_items:
        errs.append("Cantumkan minimal satu fakta (bahan/ciri khas).")
    elif any(f.source_id is None for f in d.fact_items):
        errs.append("Setiap fakta harus merujuk pada sumber.")
    if not d.license_id:
        errs.append("Pilih lisensi/izin penggunaan.")
    elif d.license.code == "IZIN-PEMILIK" and not (d.permission_note or "").strip():
        errs.append("Jelaskan izin pemilik karya pada catatan izin.")
    if not d.contributor or not d.contributor.name:
        errs.append("Isi identitas kontributor.")
    if not creator.wallet_verified_at:
        errs.append("Hubungkan dan verifikasi wallet kreator (penerima token) terlebih dahulu.")
    else:
        req_creator = get_settings().required_creator_wallet
        if req_creator and (not creator.wallet_address or creator.wallet_address.lower() != req_creator.lower()):
            errs.append(f"Wallet kreator harus menggunakan alamat {req_creator}.")
    return errs


@router.post("/dishes/{dish_id}/submit")
def submit_dish(dish_id: int, user: User = Depends(require_creator), db: Session = Depends(get_db)):
    d = own_editable(db, dish_id, user)
    errs = _validate_submission(d, user)
    if errs:
        raise HTTPException(422, {"code": "incomplete", "message": "Pengajuan belum lengkap.", "errors": errs})
    d.status, d.submitted_at = DishStatus.submitted, datetime.now(timezone.utc)
    db.add(Review(dish_id=d.id, reviewer_id=user.id, action="submitted", note=None))
    db.commit()
    return dish_detail(d, user, full=True)
