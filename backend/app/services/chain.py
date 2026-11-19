"""Pembacaan blockchain (read-only) dengan web3.py. Tidak ada private key di sini."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from web3 import Web3
from web3.exceptions import TransactionNotFound
from web3.logs import DISCARD

from ..config import REPO_ROOT, get_settings

ABI_PATH = REPO_ROOT / "blockchain" / "abi" / "KatalogKuliner.json"


class ChainUnavailable(RuntimeError):
    pass


def _abi() -> list:
    if not ABI_PATH.exists():
        raise ChainUnavailable("ABI belum ada. Jalankan deploy (blockchain/scripts/deploy.js) terlebih dahulu.")
    return json.loads(ABI_PATH.read_text())


def _contract_address() -> str:
    s = get_settings()
    if s.contract_address:
        return Web3.to_checksum_address(s.contract_address)
    # fallback: berkas deployment untuk chain ini
    for p in (REPO_ROOT / "blockchain" / "deployments").glob(f"*-{s.chain_id}.json"):
        return Web3.to_checksum_address(json.loads(p.read_text())["address"])
    raise ChainUnavailable("CONTRACT_ADDRESS belum dikonfigurasi dan tidak ada berkas deployment untuk chain ini.")


def w3() -> Web3:
    s = get_settings()
    w = Web3(Web3.HTTPProvider(s.chain_rpc_url, request_kwargs={"timeout": 15}))
    try:
        ok = w.is_connected()
    except Exception as e:  # noqa: BLE001
        raise ChainUnavailable(f"RPC tidak dapat dihubungi: {type(e).__name__}") from e
    if not ok:
        raise ChainUnavailable("RPC tidak dapat dihubungi.")
    return w


def contract(web: Web3 | None = None):
    web = web or w3()
    return web.eth.contract(address=_contract_address(), abi=_abi())


def public_config() -> dict:
    s = get_settings()
    try:
        addr = _contract_address()
    except ChainUnavailable:
        addr = None
    return {
        "chain_id": s.chain_id,
        "chain_name": s.chain_name,
        "contract_address": addr,
        "explorer_tx_url": s.explorer_tx_url,
        "explorer_address_url": s.explorer_address_url,
        "abi_available": ABI_PATH.exists(),
    }


@dataclass
class MintVerification:
    state: str  # confirmed | pending | reverted | not_found | mismatch | wrong_network
    detail: str = ""
    block_number: int | None = None
    gas_used: int | None = None
    from_address: str | None = None
    token_id: int | None = None
    creator: str | None = None
    curator: str | None = None
    token_uri: str | None = None
    receipt: dict | None = None


def verify_mint(tx_hash: str, work_id: str, creator: str, token_uri: str) -> MintVerification:
    """Verifikasi transaksi mint dari RPC: receipt.status==1 dan event WorkMinted yang cocok."""
    s = get_settings()
    web = w3()
    if web.eth.chain_id != s.chain_id:
        return MintVerification("wrong_network", f"RPC berada di chainId {web.eth.chain_id}, diharapkan {s.chain_id}.")
    try:
        tx = web.eth.get_transaction(tx_hash)
    except TransactionNotFound:
        return MintVerification("not_found", "Transaksi tidak ditemukan pada jaringan ini.")
    c = contract(web)
    if tx["to"] is None or Web3.to_checksum_address(tx["to"]) != c.address:
        return MintVerification("mismatch", "Transaksi tidak ditujukan ke kontrak katalog.")
    try:
        rc = web.eth.get_transaction_receipt(tx_hash)
    except TransactionNotFound:
        return MintVerification("pending", "Transaksi belum masuk blok.")
    base = dict(block_number=rc["blockNumber"], gas_used=rc["gasUsed"], from_address=Web3.to_checksum_address(rc["from"]))
    receipt_view = {
        "status": rc["status"],
        "blockNumber": rc["blockNumber"],
        "gasUsed": rc["gasUsed"],
        "from": rc["from"],
        "to": rc["to"],
        "transactionHash": web.to_hex(rc["transactionHash"]),
        "effectiveGasPrice": int(rc.get("effectiveGasPrice", 0)),
    }
    if rc["status"] != 1:
        return MintVerification("reverted", "Transaksi revert pada jaringan.", receipt=receipt_view, **base)
    events = c.events.WorkMinted().process_receipt(rc, errors=DISCARD)
    if not events:
        return MintVerification("mismatch", "Event WorkMinted tidak ditemukan pada receipt.", receipt=receipt_view, **base)
    ev = events[0]["args"]
    if ev["workId"] != work_id or Web3.to_checksum_address(ev["creator"]) != Web3.to_checksum_address(creator) or ev["tokenURI"] != token_uri:
        return MintVerification("mismatch", "Event tidak cocok dengan ID karya/kreator/URI yang disiapkan.", receipt=receipt_view, **base)
    return MintVerification(
        "confirmed",
        "Terkonfirmasi.",
        token_id=int(ev["tokenId"]),
        creator=Web3.to_checksum_address(ev["creator"]),
        curator=Web3.to_checksum_address(ev["curator"]),
        token_uri=ev["tokenURI"],
        receipt=receipt_view,
        **base,
    )


def read_token(token_id: int) -> dict:
    """Baca data on-chain terkini (pemilik saat ini, URI)."""
    c = contract()
    work_id, creator, owner, uri = c.functions.getWork(token_id).call()
    return {"work_id": work_id, "creator": creator, "owner": owner, "token_uri": uri}
