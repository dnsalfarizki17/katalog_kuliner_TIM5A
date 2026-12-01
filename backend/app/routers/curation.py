"""Dashboard kurator: antrean, tinjauan, persetujuan, penolakan, catatan revisi."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Dish, DishStatus, Review, User
from ..schemas import ReviewIn
from ..security import require_curator
from ..serializers import dish_card, dish_detail
from ..services import chain

router = APIRouter(prefix="/api/curation", tags=["kurator"])

QUEUE = (DishStatus.submitted, DishStatus.reviewing, DishStatus.revision, DishStatus.rejected, DishStatus.approved, DishStatus.publishing, DishStatus.failed, DishStatus.published)


def _get(db: Session, dish_id: int) -> Dish:
    d = db.get(Dish, dish_id)
    if not d or d.status == DishStatus.draft:
        raise HTTPException(404, "Karya tidak ditemukan.")
    return d


def _transition(db: Session, d: Dish, user: User, allowed: tuple[DishStatus, ...], new: DishStatus, action: str, note: str | None, require_note=False):
    if d.status not in allowed:
        raise HTTPException(409, f"Aksi '{action}' tidak dapat dilakukan pada status '{d.status.value}'.")
    if require_note and not (note or "").strip():
        raise HTTPException(422, "Catatan wajib diisi.")
    d.status = new
    if note:
        d.curator_note = note
    db.add(Review(dish_id=d.id, reviewer_id=user.id, action=action, note=note))
    db.commit()


@router.get("/queue")
def queue(status: str | None = None, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    q = select(Dish).where(Dish.status.in_(QUEUE)).order_by(Dish.updated_at.desc())
    if status:
        try:
            q = q.where(Dish.status == DishStatus(status))
        except ValueError:
            raise HTTPException(422, "Status tidak dikenal.")
    rows = db.scalars(q).all()
    return [{**dish_card(d), "submitted_at": d.submitted_at.isoformat() if d.submitted_at else None, "curator_note": d.curator_note} for d in rows]


@router.get("/dishes/{dish_id}")
def detail(dish_id: int, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    return dish_detail(_get(db, dish_id), user, full=True)


@router.post("/dishes/{dish_id}/start-review")
def start_review(dish_id: int, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    d = _get(db, dish_id)
    _transition(db, d, user, (DishStatus.submitted,), DishStatus.reviewing, "start_review", None)
    return dish_detail(d, user, full=True)


@router.post("/dishes/{dish_id}/approve")
def approve(dish_id: int, body: ReviewIn, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    d = _get(db, dish_id)
    if d.status == DishStatus.reviewing:
        # pemeriksaan minimum sebelum disetujui (kurator memeriksa kategori, fakta, cerita, sumber, lisensi)
        missing = []
        if not d.category_id:
            missing.append("kategori")
        if not (d.story or "").strip():
            missing.append("cerita")
        if not d.license_id:
            missing.append("lisensi")
        if not d.facts:
            missing.append("sumber")
        if missing:
            raise HTTPException(422, f"Tidak dapat menyetujui; belum lengkap: {', '.join(missing)}.")
    _transition(db, d, user, (DishStatus.reviewing,), DishStatus.approved, "approve", body.note)
    return dish_detail(d, user, full=True)


@router.post("/dishes/{dish_id}/request-revision")
def request_revision(dish_id: int, body: ReviewIn, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    d = _get(db, dish_id)
    _transition(db, d, user, (DishStatus.reviewing, DishStatus.submitted), DishStatus.revision, "request_revision", body.note, require_note=True)
    return dish_detail(d, user, full=True)


@router.post("/dishes/{dish_id}/reject")
def reject(dish_id: int, body: ReviewIn, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    d = _get(db, dish_id)
    _transition(db, d, user, (DishStatus.reviewing, DishStatus.submitted), DishStatus.rejected, "reject", body.note, require_note=True)
    return dish_detail(d, user, full=True)


@router.post("/sync-chain")
def sync_chain(user: User = Depends(require_curator), db: Session = Depends(get_db)):
    """Sinkronkan status hidangan & aset lokal dengan state kontrak Hardhat yang aktif."""
    return chain.sync_local_chain_state(db, reviewer_id=user.id)
