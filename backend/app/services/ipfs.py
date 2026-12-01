"""Layanan IPFS dengan penyedia yang dapat dikonfigurasi.

  local  : DEV saja. Menyimpan berkas di storage/ipfs-local dan menghitung CIDv1 (raw, sha2-256).
           BUKAN pinning ke jaringan IPFS publik -> CID tidak akan terjangkau dari gateway publik.
  kubo   : Kubo RPC (`/api/v0/add?pin=true&cid-version=1`) - node sendiri atau layanan kompatibel.
  pinata : Pinata pinFileToIPFS dengan JWT.

Semua penyedia mengembalikan `PinResult` dengan flag `publicly_pinned` yang jujur.
"""
from __future__ import annotations

import base64
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import httpx

from ..config import get_settings


class IPFSUnavailable(RuntimeError):
    pass


# CIDv0 (Qm..., base58, 46 karakter) atau CIDv1 base32 huruf kecil (b...). Bentuk saja; BUKAN bukti isi sesuai.
CID_RE = re.compile(r"^(Qm[1-9A-HJ-NP-Za-km-z]{44}|b[a-z2-7]{50,120})$")


def is_valid_cid(cid: str | None) -> bool:
    return bool(cid) and bool(CID_RE.fullmatch(cid))


@dataclass
class PinResult:
    cid: str
    provider: str
    size: int
    sha256: str
    publicly_pinned: bool


def cid_v1_raw(data: bytes) -> str:
    """CIDv1, codec raw (0x55), multihash sha2-256 (0x12 0x20), multibase base32 lower ('b')."""
    digest = hashlib.sha256(data).digest()
    cid_bytes = bytes([0x01, 0x55, 0x12, 0x20]) + digest
    return "b" + base64.b32encode(cid_bytes).decode("ascii").lower().rstrip("=")


def _local_dir() -> Path:
    d = get_settings().storage_dir / "ipfs-local"
    d.mkdir(parents=True, exist_ok=True)
    return d


def pin_bytes(data: bytes, filename: str = "file") -> PinResult:
    s = get_settings()
    sha = hashlib.sha256(data).hexdigest()
    provider = s.ipfs_provider.lower()
    if provider == "local":
        cid = cid_v1_raw(data)
        (_local_dir() / cid).write_bytes(data)
        return PinResult(cid, "local", len(data), sha, publicly_pinned=False)
    if provider == "kubo":
        try:
            r = httpx.post(
                f"{s.ipfs_kubo_api_url.rstrip('/')}/api/v0/add",
                params={"pin": "true", "cid-version": "1", "raw-leaves": "true"},
                files={"file": (filename, data)},
                timeout=s.ipfs_timeout,
            )
            r.raise_for_status()
            cid = r.json()["Hash"]
        except (httpx.HTTPError, KeyError, ValueError, TypeError) as e:
            raise IPFSUnavailable(f"Kubo IPFS tidak dapat dipakai: {type(e).__name__}") from e
        if not is_valid_cid(cid):
            raise IPFSUnavailable("Kubo mengembalikan CID dengan bentuk tidak valid.")
        return PinResult(cid, "kubo", len(data), sha, publicly_pinned=True)
    if provider == "pinata":
        if not s.ipfs_pinata_jwt:
            raise IPFSUnavailable("IPFS_PINATA_JWT belum dikonfigurasi.")
        try:
            r = httpx.post(
                f"{s.ipfs_pinata_api_url.rstrip('/')}/pinning/pinFileToIPFS",
                headers={"Authorization": f"Bearer {s.ipfs_pinata_jwt}"},
                files={"file": (filename, data)},
                data={"pinataOptions": '{"cidVersion": 1}'},
                timeout=s.ipfs_timeout,
            )
            r.raise_for_status()
            cid = r.json()["IpfsHash"]
        except (httpx.HTTPError, KeyError, ValueError, TypeError) as e:
            raise IPFSUnavailable(f"Pinata tidak dapat dipakai: {type(e).__name__}") from e
        if not is_valid_cid(cid):
            raise IPFSUnavailable("Pinata mengembalikan CID dengan bentuk tidak valid.")
        return PinResult(cid, "pinata", len(data), sha, publicly_pinned=True)
    raise IPFSUnavailable(f"IPFS_PROVIDER tidak dikenal: {provider}")


def fetch_bytes(cid: str) -> bytes:
    """Ambil konten berdasarkan CID. local -> storage; lainnya -> gateway publik (dapat gagal = CID tidak terjangkau)."""
    s = get_settings()
    if not is_valid_cid(cid):
        raise IPFSUnavailable("CID tidak valid.")
    if s.ipfs_provider.lower() == "local":
        p = _local_dir() / cid
        if not p.exists():
            from ..config import BACKEND_ROOT, REPO_ROOT
            for alt_base in (
                BACKEND_ROOT / "backend" / "storage" / "ipfs-local",
                REPO_ROOT / "backend" / "storage" / "ipfs-local",
                BACKEND_ROOT / "storage" / "ipfs-local",
            ):
                alt_file = alt_base / cid
                if alt_file.exists():
                    p = alt_file
                    break
            else:
                raise IPFSUnavailable("CID tidak ditemukan pada penyimpanan lokal.")
        return p.read_bytes()
    try:
        r = httpx.get(f"{s.ipfs_gateway_url.rstrip('/')}/{cid}", timeout=s.ipfs_timeout, follow_redirects=True)
        r.raise_for_status()
        return r.content
    except httpx.HTTPError as e:
        raise IPFSUnavailable(f"CID tidak dapat diakses lewat gateway ({type(e).__name__}).") from e


def check_pinned(cid: str) -> bool:
    """Apakah CID saat ini dipin pada penyedia? local -> False (bukan pinning publik).
    kubo: POST /api/v0/pin/ls ; pinata: GET /data/pinList. Kegagalan layanan -> IPFSUnavailable (status tidak diketahui, bukan 'tidak dipin')."""
    s = get_settings()
    provider = s.ipfs_provider.lower()
    if not is_valid_cid(cid):
        raise IPFSUnavailable("CID tidak valid.")
    if provider == "local":
        return False
    if provider == "kubo":
        try:
            r = httpx.post(f"{s.ipfs_kubo_api_url.rstrip('/')}/api/v0/pin/ls", params={"arg": cid, "type": "all"}, timeout=s.ipfs_timeout)
            if r.status_code == 500 and "not pinned" in r.text.lower():
                return False
            r.raise_for_status()
            return cid in (r.json().get("Keys") or {})
        except (httpx.HTTPError, ValueError, AttributeError) as e:
            raise IPFSUnavailable(f"Status pin Kubo tidak dapat dibaca: {type(e).__name__}") from e
    if provider == "pinata":
        if not s.ipfs_pinata_jwt:
            raise IPFSUnavailable("IPFS_PINATA_JWT belum dikonfigurasi.")
        try:
            r = httpx.get(f"{s.ipfs_pinata_api_url.rstrip('/')}/data/pinList", params={"hashContains": cid, "status": "pinned"},
                          headers={"Authorization": f"Bearer {s.ipfs_pinata_jwt}"}, timeout=s.ipfs_timeout)
            r.raise_for_status()
            return any(row.get("ipfs_pin_hash") == cid for row in r.json().get("rows", []))
        except (httpx.HTTPError, ValueError, AttributeError) as e:
            raise IPFSUnavailable(f"Status pin Pinata tidak dapat dibaca: {type(e).__name__}") from e
    raise IPFSUnavailable(f"IPFS_PROVIDER tidak dikenal: {provider}")


def provider_info() -> dict:
    s = get_settings()
    p = s.ipfs_provider.lower()
    return {
        "provider": p,
        "publicly_pinned": p in ("kubo", "pinata"),
        "dev_only": p == "local",
        "gateway": s.ipfs_gateway_url,
        "warning": "Penyedia 'local' hanya untuk pengembangan: berkas TIDAK dipin ke jaringan IPFS publik." if p == "local" else None,
    }
