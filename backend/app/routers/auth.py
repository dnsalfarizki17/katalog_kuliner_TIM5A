from __future__ import annotations

import secrets
from datetime import datetime, timezone

from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from web3 import Web3

from ..config import get_settings
from ..db import get_db
from ..models import Role, User
from ..schemas import LoginIn, RegisterIn, TokenOut, UserOut, WalletVerifyIn
from ..security import create_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_out(u: User) -> UserOut:
    return UserOut(
        id=u.id, email=u.email, display_name=u.display_name, role=u.role.value,
        wallet_address=u.wallet_address, wallet_verified=u.wallet_verified_at is not None,
    )


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email sudah terdaftar.")
    u = User(email=email, password_hash=hash_password(body.password), display_name=body.display_name.strip(), role=Role(body.role))
    db.add(u)
    db.commit()
    return TokenOut(access_token=create_token(u), user=user_out(u))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Email atau kata sandi salah.")
    return TokenOut(access_token=create_token(u), user=user_out(u))


@router.post("/logout", status_code=204)
def logout(_: User = Depends(get_current_user)):
    # JWT bersifat stateless; klien menghapus token. Endpoint ini ada agar alur logout eksplisit & dapat diaudit.
    return None


@router.get("/me", response_model=UserOut)
def me(u: User = Depends(get_current_user)):
    return user_out(u)


def _challenge_message(user: User, nonce: str) -> str:
    return f"Katalog Kuliner Lokal: hubungkan wallet ke akun #{user.id}. Nonce: {nonce}"


@router.post("/wallet/challenge")
def wallet_challenge(u: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if u.role not in (Role.creator, Role.curator, Role.visitor):
        raise HTTPException(403, "Peran akun tidak dikenali.")
    u.wallet_nonce = secrets.token_hex(16)
    db.commit()
    return {"message": _challenge_message(u, u.wallet_nonce)}


@router.post("/wallet/verify", response_model=UserOut)
def wallet_verify(body: WalletVerifyIn, u: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Membuktikan penguasaan alamat: tanda tangan pesan (EIP-191) atas nonce sekali pakai. Tanpa private key."""
    if not u.wallet_nonce:
        raise HTTPException(400, "Minta challenge terlebih dahulu.")
    if not Web3.is_address(body.address):
        raise HTTPException(422, "Alamat wallet tidak valid.")
    try:
        recovered = Account.recover_message(encode_defunct(text=_challenge_message(u, u.wallet_nonce)), signature=body.signature)
    except Exception:
        raise HTTPException(400, "Tanda tangan tidak valid.")
    if Web3.to_checksum_address(recovered) != Web3.to_checksum_address(body.address):
        raise HTTPException(400, "Tanda tangan tidak cocok dengan alamat.")
    addr = Web3.to_checksum_address(body.address)
    s = get_settings()
    if u.role == Role.creator and s.required_creator_wallet and addr.lower() != s.required_creator_wallet.lower():
        raise HTTPException(403, f"Akun Kreator wajib menggunakan alamat wallet {s.required_creator_wallet}.")
    if u.role == Role.curator and s.required_curator_wallet and addr.lower() != s.required_curator_wallet.lower():
        raise HTTPException(403, f"Akun Kurator wajib menggunakan alamat wallet {s.required_curator_wallet}.")
    has_designated_wallet = (
        (u.role == Role.creator and bool(s.required_creator_wallet))
        or (u.role == Role.curator and bool(s.required_curator_wallet))
    )
    if not has_designated_wallet:
        other = db.scalar(select(User).where(User.wallet_address == addr, User.id != u.id, User.role == u.role))
        if other:
            raise HTTPException(409, "Alamat wallet sudah dipakai akun lain.")
    u.wallet_address = addr
    u.wallet_verified_at = datetime.now(timezone.utc)
    u.wallet_nonce = None  # nonce sekali pakai
    db.commit()
    return user_out(u)
