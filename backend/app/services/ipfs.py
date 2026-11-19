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
from dataclasses import dataclass
from pathlib import Path

import httpx

from ..config import get_settings


class IPFSUnavailable(RuntimeError):
    pass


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
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise IPFSUnavailable(f"Kubo IPFS tidak dapat dipakai: {type(e).__name__}") from e
        return PinResult(cid, "kubo", len(data), sha, publicly_pinned=True)
    if provider == "pinata":
        if not s.ipfs_pinata_jwt:
            raise IPFSUnavailable("IPFS_PINATA_JWT belum dikonfigurasi.")
        try:
            r = httpx.post(
                "https://api.pinata.cloud/pinning/pinFileToIPFS",
                headers={"Authorization": f"Bearer {s.ipfs_pinata_jwt}"},
                files={"file": (filename, data)},
                data={"pinataOptions": '{"cidVersion": 1}'},
                timeout=s.ipfs_timeout,
            )
            r.raise_for_status()
            cid = r.json()["IpfsHash"]
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise IPFSUnavailable(f"Pinata tidak dapat dipakai: {type(e).__name__}") from e
        return PinResult(cid, "pinata", len(data), sha, publicly_pinned=True)
    raise IPFSUnavailable(f"IPFS_PROVIDER tidak dikenal: {provider}")


def fetch_bytes(cid: str) -> bytes:
    """Ambil konten berdasarkan CID. local -> storage; lainnya -> gateway publik (dapat gagal = CID tidak terjangkau)."""
    s = get_settings()
    if s.ipfs_provider.lower() == "local":
        if not cid.isalnum():
            raise IPFSUnavailable("CID tidak valid.")
        p = _local_dir() / cid
        if not p.exists():
            raise IPFSUnavailable("CID tidak ditemukan pada penyimpanan lokal.")
        return p.read_bytes()
    try:
        r = httpx.get(f"{s.ipfs_gateway_url.rstrip('/')}/{cid}", timeout=s.ipfs_timeout, follow_redirects=True)
        r.raise_for_status()
        return r.content
    except httpx.HTTPError as e:
        raise IPFSUnavailable(f"CID tidak dapat diakses lewat gateway ({type(e).__name__}).") from e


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
