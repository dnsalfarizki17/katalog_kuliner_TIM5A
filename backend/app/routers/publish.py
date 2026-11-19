"""Penerbitan: IPFS -> (wallet kurator menandatangani) -> verifikasi transaksi dari RPC -> published.

Backend TIDAK menandatangani transaksi. Status `published` hanya diset setelah receipt sukses
dan event WorkMinted yang cocok dibaca langsung dari jaringan.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import AIPrediction, BlockchainAsset, Dish, DishStatus, Review, Transaction, User
from ..schemas import TxAbortIn, TxSubmitIn
from ..security import require_curator
from ..serializers import dish_detail
from ..services import chain, ipfs
from ..services.metadata import build_metadata, canonical_json

router = APIRouter(prefix="/api/curation/dishes", tags=["publikasi"])


def _dish(db: Session, dish_id: int) -> Dish:
    d = db.get(Dish, dish_id)
    if not d:
        raise HTTPException(404, "Karya tidak ditemukan.")
    return d


def _latest_tx(d: Dish) -> Transaction | None:
    return d.transactions[-1] if d.transactions else None


def _prediction_summary(d: Dish) -> dict | None:
    cnn = [p for p in d.predictions if p.model_kind == "cnn" and p.service_mode == "real"]
    if not cnn:
        return None
    p = cnn[-1]
    return {
        "model": "cnn",
        "model_version": p.model_version,
        "predicted": p.predicted_slug,
        "confidence": p.confidence,
        "final_category_slug": d.category.slug if d.category else None,
        "human_corrected": any(x.corrected_category_id for x in d.predictions),
    }


@router.post("/{dish_id}/publish/prepare")
def prepare(dish_id: int, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    d = _dish(db, dish_id)
    if d.status != DishStatus.approved:
        raise HTTPException(409, f"Hanya karya berstatus 'approved' yang dapat disiapkan (saat ini '{d.status.value}').")
    if not user.wallet_verified_at:
        raise HTTPException(422, "Hubungkan dan verifikasi wallet kurator terlebih dahulu.")
    creator = d.creator
    if not creator.wallet_verified_at:
        raise HTTPException(422, "Kreator belum memverifikasi wallet penerima token.")
    prim = next((i for i in d.images if i.is_primary), d.images[0] if d.images else None)
    if not prim:
        raise HTTPException(422, "Karya tidak memiliki foto.")
    cfg = chain.public_config()
    if not cfg["contract_address"]:
        raise HTTPException(503, {"code": "chain_unavailable", "message": "Alamat kontrak belum dikonfigurasi."})

    s = get_settings()
    try:
        img_bytes = (s.storage_dir / "images" / prim.filename).read_bytes()
    except FileNotFoundError:
        raise HTTPException(410, "Berkas foto hilang dari penyimpanan.")
    try:
        img_pin = ipfs.pin_bytes(img_bytes, prim.filename)
        story_info = {"llm_assisted": d.story_ai_assisted, "provider": None, "model": None, "version": None}
        accepted = next((x for x in reversed(d.stories) if x.status == "accepted"), None)
        if accepted:
            story_info.update(provider=accepted.provider, model=accepted.model_name, version=accepted.version)
        meta = build_metadata(d, img_pin.cid, prim.mime, creator.wallet_address, _prediction_summary(d), story_info)
        meta_bytes = canonical_json(meta)
        meta_pin = ipfs.pin_bytes(meta_bytes, f"{d.work_id}.json")
    except ipfs.IPFSUnavailable as e:
        raise HTTPException(503, {"code": "ipfs_unavailable", "message": str(e)})

    prim.cid = img_pin.cid
    d.metadata_cid, d.metadata_sha256, d.token_uri = meta_pin.cid, meta_pin.sha256, f"ipfs://{meta_pin.cid}"
    d.status = DishStatus.publishing
    tx = Transaction(dish_id=d.id, kind="mint", status="prepared", chain_id=cfg["chain_id"], to_address=cfg["contract_address"], created_by=user.id)
    db.add(tx)
    db.add(Review(dish_id=d.id, reviewer_id=user.id, action="publish_prepared", note=f"metadata CID {meta_pin.cid}"))
    db.commit()
    return {
        "transaction_id": tx.id,
        "mint": {"creator": creator.wallet_address, "work_id": d.work_id, "token_uri": d.token_uri},
        "contract_address": cfg["contract_address"],
        "chain_id": cfg["chain_id"],
        "chain_name": cfg["chain_name"],
        "ipfs": {**ipfs.provider_info(), "image_cid": img_pin.cid, "metadata_cid": meta_pin.cid},
        "expected_signer": user.wallet_address,
    }


@router.post("/{dish_id}/publish/abort")
def abort(dish_id: int, body: TxAbortIn, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    """Wallet menolak/terputus/jaringan salah SEBELUM ada transaksi terkirim -> kembali ke 'approved'."""
    d = _dish(db, dish_id)
    tx = _latest_tx(d)
    if d.status != DishStatus.publishing or not tx or tx.status != "prepared":
        raise HTTPException(409, "Tidak ada penerbitan yang dapat dibatalkan (transaksi sudah terkirim atau status tidak sesuai).")
    reason = body.reason if body.reason in ("user_rejected", "wrong_network", "wallet_disconnected", "other") else "other"
    tx.status = "rejected" if reason == "user_rejected" else "failed"
    tx.error = f"{reason}: {body.detail or ''}".strip()
    d.status = DishStatus.approved
    db.add(Review(dish_id=d.id, reviewer_id=user.id, action="publish_aborted", note=tx.error))
    db.commit()
    return dish_detail(d, user, full=True)


def _apply_verification(db: Session, d: Dish, tx: Transaction, user: User) -> dict:
    try:
        v = chain.verify_mint(tx.tx_hash, d.work_id, d.creator.wallet_address, d.token_uri)
    except chain.ChainUnavailable as e:
        raise HTTPException(503, {"code": "chain_unavailable", "message": str(e)})
    tx.block_number, tx.gas_used, tx.from_address = v.block_number, v.gas_used, v.from_address
    tx.receipt_json = v.receipt
    if v.state == "confirmed":
        if user.wallet_address and v.curator and v.curator.lower() != user.wallet_address.lower():
            # transaksi sah di kontrak tapi ditandatangani akun yang bukan wallet kurator terverifikasi ini
            tx.status, tx.error, d.status = "failed", "Penanda tangan transaksi bukan wallet kurator terverifikasi.", DishStatus.failed
        else:
            s = get_settings()
            if db.scalar(select(BlockchainAsset).where(BlockchainAsset.mint_tx_hash == tx.tx_hash)) is None:
                db.add(
                    BlockchainAsset(
                        dish_id=d.id, chain_id=s.chain_id, contract_address=tx.to_address, token_id=v.token_id, token_uri=v.token_uri,
                        creator_address=v.creator, curator_address=v.curator, mint_tx_hash=tx.tx_hash, block_number=v.block_number,
                        gas_used=v.gas_used, metadata_cid=d.metadata_cid, image_cid=next((i.cid for i in d.images if i.is_primary), None),
                    )
                )
            tx.status, tx.error, d.status = "confirmed", None, DishStatus.published
    elif v.state in ("pending", "not_found"):
        tx.status = "pending"
        tx.error = v.detail if v.state == "not_found" else None
    elif v.state == "reverted":
        tx.status, tx.error, d.status = "reverted", v.detail, DishStatus.failed
    else:  # mismatch / wrong_network
        tx.status, tx.error, d.status = ("wrong_network" if v.state == "wrong_network" else "failed"), v.detail, DishStatus.failed
    db.add(Review(dish_id=d.id, reviewer_id=user.id, action=f"tx_{tx.status}", note=tx.error))
    db.commit()
    return {"state": v.state, "detail": v.detail, "dish_status": d.status.value, "tx_status": tx.status}


@router.post("/{dish_id}/publish/submit-tx")
def submit_tx(dish_id: int, body: TxSubmitIn, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    d = _dish(db, dish_id)
    tx = _latest_tx(d)
    if d.status != DishStatus.publishing or not tx or tx.status not in ("prepared", "pending"):
        raise HTTPException(409, "Karya tidak sedang dalam proses penerbitan.")
    dup = db.scalar(select(Transaction).where(Transaction.tx_hash == body.tx_hash, Transaction.id != tx.id))
    if dup:
        raise HTTPException(409, "Transaction hash sudah digunakan pada penerbitan lain.")
    tx.tx_hash = body.tx_hash.lower()
    tx.status = "pending"
    db.commit()
    res = _apply_verification(db, d, tx, user)
    return {**res, "dish": dish_detail(d, user, full=True)}


@router.get("/{dish_id}/publish/status")
def publish_status(dish_id: int, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    """Polling: bila transaksi masih pending, verifikasi ulang dari RPC."""
    d = _dish(db, dish_id)
    tx = _latest_tx(d)
    out = {"dish_status": d.status.value, "tx_status": tx.status if tx else None, "tx_hash": tx.tx_hash if tx else None}
    if d.status == DishStatus.publishing and tx and tx.status == "pending" and tx.tx_hash:
        out.update(_apply_verification(db, d, tx, user))
    return out


@router.post("/{dish_id}/publish/retry")
def retry(dish_id: int, user: User = Depends(require_curator), db: Session = Depends(get_db)):
    """Setelah gagal (revert/mismatch), kembalikan ke 'approved' agar dapat disiapkan ulang. Tidak ada klaim sukses."""
    d = _dish(db, dish_id)
    if d.status != DishStatus.failed:
        raise HTTPException(409, "Hanya karya berstatus 'failed' yang dapat dicoba ulang.")
    d.status = DishStatus.approved
    db.add(Review(dish_id=d.id, reviewer_id=user.id, action="publish_retry", note=None))
    db.commit()
    return dish_detail(d, user, full=True)
