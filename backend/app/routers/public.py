"""Endpoint publik: galeri, detail, gambar, verifikasi blockchain, konfigurasi, kesehatan."""
from __future__ import annotations

import hashlib

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import BlockchainAsset, Category, Dish, DishImage, DishStatus, User
from ..security import bearer, get_optional_user
from ..serializers import PUBLIC_STATUSES, asset_out, can_view, dish_card, dish_detail
from ..services import ai_client, chain, ipfs

router = APIRouter(prefix="/api", tags=["publik"])


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/system/status")
def system_status():
    s = get_settings()
    chain_ok, chain_err = True, None
    try:
        chain.w3()
    except chain.ChainUnavailable as e:
        chain_ok, chain_err = False, str(e)
    from ..services.llm import get_provider, LLMNotConfigured

    try:
        get_provider()
        llm_ok = True
    except LLMNotConfigured:
        llm_ok = False
    return {
        "ai_service": ai_client.health(),
        "llm_configured": llm_ok,
        "ipfs": ipfs.provider_info(),
        "chain": {**chain.public_config(), "rpc_reachable": chain_ok, "error": chain_err},
        "env": s.app_env,
    }


@router.get("/chain/config")
def chain_config():
    return chain.public_config()


@router.get("/gallery")
def gallery(
    q: str | None = Query(default=None, max_length=100),
    category: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=48),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Dish)
        .outerjoin(BlockchainAsset, Dish.id == BlockchainAsset.dish_id)
        .where(Dish.status.in_(PUBLIC_STATUSES))
    )
    if q:
        q_clean = q.strip()
        like = f"%{q_clean}%"
        search_filters = [
            Dish.name.ilike(like),
            Dish.origin_region.ilike(like),
            Dish.work_id.ilike(like),
            BlockchainAsset.creator_address.ilike(like),
            BlockchainAsset.curator_address.ilike(like),
        ]
        q_token = q_clean.lstrip("#")
        if q_token.isdigit():
            search_filters.append(BlockchainAsset.token_id == int(q_token))
        stmt = stmt.where(or_(*search_filters))
    if category:
        stmt = stmt.join(Category, Dish.category_id == Category.id).where(Category.slug == category)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Dish.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [dish_card(d) for d in rows]}


@router.get("/gallery/{work_id}")
def gallery_detail(work_id: str, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Dish).where(Dish.work_id == work_id))
    if not d or not can_view(d, user):
        raise HTTPException(404, "Karya tidak ditemukan.")
    full = bool(user and (d.creator_id == user.id or user.role.value == "curator"))
    return dish_detail(d, user, full=False if d.status in PUBLIC_STATUSES and not full else full)


def _optional_user_lenient(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """Ambil user jika token valid; jangan gagal jika token kedaluwarsa agar aset publik tetap terbuka."""
    if not cred:
        return None
    try:
        return get_optional_user(cred, db)
    except HTTPException:
        return None


@router.get("/images/{image_id}")
def image(image_id: int, token_user: User | None = Depends(_optional_user_lenient), db: Session = Depends(get_db)):
    img = db.get(DishImage, image_id)
    if not img:
        raise HTTPException(404, "Gambar tidak ditemukan.")
    # Gambar karya publik (approved/publishing/published) selalu 100% publik tanpa bergantung token/cookie
    if img.dish.status not in PUBLIC_STATUSES and not can_view(img.dish, token_user):
        raise HTTPException(404, "Gambar tidak ditemukan.")
    path = get_settings().storage_dir / "images" / img.filename
    if not path.exists():
        from ..config import BACKEND_ROOT, REPO_ROOT
        for alt_base in (
            BACKEND_ROOT / "backend" / "storage",
            REPO_ROOT / "backend" / "storage",
            BACKEND_ROOT / "storage",
        ):
            alt_file = alt_base / "images" / img.filename
            if alt_file.exists():
                path = alt_file
                break
        else:
            raise HTTPException(410, "Berkas gambar hilang.")
    return FileResponse(
        path,
        media_type=img.mime,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Cross-Origin-Resource-Policy": "cross-origin",
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
            "X-Content-Type-Options": "nosniff",
        },
    )


def _detect_ipfs_media_type(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    stripped = data.lstrip()
    if stripped[:1] in (b"{", b"["):
        return "application/json; charset=utf-8"
    return "application/octet-stream"


@router.get("/ipfs-local/{cid}")
def ipfs_local(cid: str):
    """Gateway sederhana untuk penyedia 'local' (DEV). Tidak aktif untuk penyedia lain."""
    if get_settings().ipfs_provider.lower() != "local":
        raise HTTPException(404, "Gateway lokal hanya aktif pada IPFS_PROVIDER=local.")
    try:
        data = ipfs.fetch_bytes(cid)
    except ipfs.IPFSUnavailable as e:
        raise HTTPException(404, str(e))
    media_type = _detect_ipfs_media_type(data)
    return Response(
        data,
        media_type=media_type,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Cross-Origin-Resource-Policy": "cross-origin",
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
            "X-Content-Type-Options": "nosniff",
        },
    )


def _check_object(cid: str | None, expected_sha: str | None, what: str) -> dict:
    """Ambil berkas berdasarkan CID lalu bandingkan SHA-256 dengan nilai yang dicatat saat penerbitan; juga status pin."""
    res = {"cid": cid, "state": "unknown", "pinned": None}
    if not cid or not expected_sha:
        res.update(state="unknown", error=f"CID/hash {what} tidak tercatat.")
        return res
    try:
        data = ipfs.fetch_bytes(cid)
        res["state"] = "ok" if hashlib.sha256(data).hexdigest() == expected_sha else "changed"
        if res["state"] == "changed":
            res["warning"] = f"Isi {what} pada CID tidak sama dengan yang tercatat saat penerbitan."
    except ipfs.IPFSUnavailable as e:
        res.update(state="unreachable", error=str(e))
    try:
        res["pinned"] = ipfs.check_pinned(cid)
    except ipfs.IPFSUnavailable as e:
        res["pin_error"] = str(e)  # status pin tidak diketahui (bukan berarti tidak dipin)
    return res


def _check_ipfs(d: Dish) -> dict:
    prim = next((i for i in d.images if i.is_primary), d.images[0] if d.images else None)
    meta = _check_object(d.metadata_cid, d.metadata_sha256, "metadata")
    img = _check_object(prim.cid if prim else None, prim.sha256 if prim else None, "foto")
    overall = "ok" if meta["state"] == img["state"] == "ok" else ("changed" if "changed" in (meta["state"], img["state"]) else ("unreachable" if "unreachable" in (meta["state"], img["state"]) else "unknown"))
    out = {"metadata_cid": d.metadata_cid, "state": meta["state"], "overall": overall, "metadata": meta, "image": img}
    for k in ("warning", "error"):
        if k in meta:
            out[k] = meta[k]
    return out


@router.get("/verify/{work_id}")
def verify(work_id: str, check_ipfs: bool = False, db: Session = Depends(get_db)):
    """Halaman verifikasi: hanya menampilkan data yang benar-benar tersedia. Tidak ada data blockchain palsu."""
    d = db.scalar(select(Dish).where(Dish.work_id == work_id))
    if not d or d.status not in PUBLIC_STATUSES:
        raise HTTPException(404, "Karya tidak ditemukan.")
    out = {
        "work_id": d.work_id,
        "name": d.name,
        "status": d.status.value,
        "is_demo": d.is_demo,
        "published": d.status == DishStatus.published and d.asset is not None,
        "asset": asset_out(d),
        "onchain": None,
        "ipfs": None,
        "ipfs_provider": ipfs.provider_info(),
    }
    if not out["published"]:
        out["message"] = "Karya ini belum diterbitkan sebagai token ERC-721; tidak ada bukti blockchain."
        return out
    a = d.asset
    try:
        out["onchain"] = {
            "ok": True,
            **chain.read_token(
                a.token_id,
                contract_address=a.contract_address,
                expected_chain_id=a.chain_id,
            ),
        }
        if out["onchain"]["work_id"] != d.work_id:
            out["onchain"]["ok"] = False
            out["onchain"]["warning"] = "ID karya on-chain berbeda dari database."
    except chain.TokenNotFoundOnChain as e:
        out["onchain"] = {"ok": False, "error": str(e)}
    except chain.ChainUnavailable as e:
        out["onchain"] = {"ok": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        out["onchain"] = {"ok": False, "error": f"Pembacaan on-chain gagal ({type(e).__name__})."}
    if check_ipfs:
        out["ipfs"] = _check_ipfs(d)
    return out
