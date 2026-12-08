"""Pembacaan blockchain (read-only) dengan web3.py. Tidak ada private key di sini."""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from web3 import Web3
from web3.exceptions import ContractCustomError, ContractLogicError, TransactionNotFound
from web3.logs import DISCARD

from ..config import REPO_ROOT, get_settings

ABI_PATH = REPO_ROOT / "blockchain" / "abi" / "KatalogKuliner.json"
logger = logging.getLogger(__name__)


class ChainUnavailable(RuntimeError):
    pass


class TokenNotFoundOnChain(ChainUnavailable):
    pass


class MintSimulationFailed(RuntimeError):
    pass


def _abi() -> list:
    if not ABI_PATH.exists():
        raise ChainUnavailable("ABI belum ada. Jalankan deploy (blockchain/scripts/deploy.js) terlebih dahulu.")
    return json.loads(ABI_PATH.read_text())


HARDHAT_DEFAULT_CONTRACT = "0x5FbDB2315678afecb367f032d93F642f64180aa3"


def _deployment_file_address(chain_id: int, prefix: str = "*") -> str | None:
    deployments_dir = REPO_ROOT / "blockchain" / "deployments"
    if not deployments_dir.exists():
        return None
    for p in sorted(deployments_dir.glob(f"{prefix}-{chain_id}.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if data.get("address"):
                return Web3.to_checksum_address(data["address"])
        except Exception:
            continue
    return None


def _contract_address() -> str:
    s = get_settings()
    # Pada mode development / lokal (chain 31337), baca berkas deployment terkini
    # agar selalu sinkron dengan node Hardhat yang sedang berjalan.
    if s.chain_id == 31337:
        local_addr = _deployment_file_address(s.chain_id, prefix="localhost")
        if local_addr:
            return local_addr
    if s.contract_address:
        addr = Web3.to_checksum_address(s.contract_address)
        # Jangan pernah memakai alamat default Hardhat lokal ketika target jaringan adalah Sepolia/publik.
        if s.chain_id == 31337 or addr.lower() != HARDHAT_DEFAULT_CONTRACT.lower():
            return addr
    # Fallback: berkas deployment untuk chain aktif (mis. blockchain/deployments/sepolia-11155111.json).
    dep_addr = _deployment_file_address(s.chain_id)
    if dep_addr:
        return dep_addr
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


def _fetch_tx_and_receipt(web: Web3, tx_hash: str, retries: int = 3, delay_sec: float = 2.0):
    """Ambil transaksi & receipt dengan polling singkat untuk propagasi node RPC publik (Sepolia)."""
    tx = None
    for attempt in range(retries):
        try:
            tx = web.eth.get_transaction(tx_hash)
            break
        except TransactionNotFound:
            if attempt + 1 >= retries:
                return None, None
            time.sleep(delay_sec)
    if tx is None:
        return None, None
    for attempt in range(retries):
        try:
            rc = web.eth.get_transaction_receipt(tx_hash)
            return tx, rc
        except TransactionNotFound:
            if attempt + 1 >= retries:
                return tx, None
            time.sleep(delay_sec)
    return tx, None


def verify_mint(tx_hash: str, work_id: str, creator: str, token_uri: str) -> MintVerification:
    """Verifikasi transaksi mint dari RPC: receipt.status==1 dan event WorkMinted/state pada kontrak katalog."""
    s = get_settings()
    web = w3()
    if web.eth.chain_id != s.chain_id:
        return MintVerification("wrong_network", f"RPC berada di chainId {web.eth.chain_id}, diharapkan {s.chain_id}.")
    retries = 3 if s.chain_id != 31337 else 1
    tx, rc = _fetch_tx_and_receipt(web, tx_hash, retries=retries, delay_sec=2.0)
    if tx is None:
        return MintVerification("not_found", "Transaksi tidak ditemukan pada jaringan ini.")
    if rc is None:
        return MintVerification("pending", "Transaksi belum masuk blok.")
    c = contract(web)
    contract_addr_lower = c.address.lower()
    tx_to_matches = bool(tx["to"] and Web3.to_checksum_address(tx["to"]).lower() == contract_addr_lower)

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

    # Filter log hanya dari alamat kontrak katalog (mendukung direct call maupun EIP-7702/Smart Account router)
    contract_logs = [lg for lg in rc.get("logs", []) if lg.get("address", "").lower() == contract_addr_lower]
    rc_contract_only = {**rc, "logs": contract_logs}
    events = c.events.WorkMinted().process_receipt(rc_contract_only, errors=DISCARD) if contract_logs else []

    ev_token_id = None
    ev_work_id = None
    ev_creator = None
    ev_curator = None
    ev_token_uri = None

    if events:
        ev = events[0]["args"]
        ev_token_id = int(ev["tokenId"])
        ev_work_id = ev["workId"]
        ev_creator = Web3.to_checksum_address(ev["creator"])
        ev_curator = Web3.to_checksum_address(ev["curator"])
        ev_token_uri = ev["tokenURI"]
    elif contract_logs:
        # Fallback: cek Transfer dari address(0) oleh kontrak + verifikasi state on-chain tokenIdOfWork & getWork
        transfers = c.events.Transfer().process_receipt(rc_contract_only, errors=DISCARD)
        mint_transfers = [t["args"] for t in transfers if int(t["args"]["from"], 16) == 0]
        if mint_transfers:
            tr_token_id = int(mint_transfers[0]["tokenId"])
            onchain_tid = int(c.functions.tokenIdOfWork(work_id).call())
            if onchain_tid == tr_token_id and onchain_tid != 0:
                w_id, w_creator, _, w_uri = c.functions.getWork(onchain_tid).call()
                ev_token_id = onchain_tid
                ev_work_id = w_id
                ev_creator = Web3.to_checksum_address(w_creator)
                ev_curator = Web3.to_checksum_address(rc["from"])
                ev_token_uri = w_uri

    if ev_token_id is None:
        detail = (
            "Event WorkMinted tidak ditemukan pada receipt."
            if tx_to_matches
            else "Transaksi tidak ditujukan ke kontrak katalog dan tidak memancarkan event WorkMinted dari kontrak katalog."
        )
        return MintVerification("mismatch", detail, receipt=receipt_view, **base)

    if (
        ev_work_id != work_id
        or ev_creator.lower() != Web3.to_checksum_address(creator).lower()
        or ev_token_uri != token_uri
    ):
        return MintVerification("mismatch", "Event tidak cocok dengan ID karya/kreator/URI yang disiapkan.", receipt=receipt_view, **base)

    return MintVerification(
        "confirmed",
        "Terkonfirmasi.",
        token_id=ev_token_id,
        creator=ev_creator,
        curator=ev_curator,
        token_uri=ev_token_uri,
        receipt=receipt_view,
        **base,
    )


def is_work_issued(work_id: str) -> bool:
    """Periksa langsung apakah ID karya sudah pernah diterbitkan pada kontrak aktif."""
    s = get_settings()
    web = w3()
    if web.eth.chain_id != s.chain_id:
        raise ChainUnavailable(f"RPC berada di chainId {web.eth.chain_id}, diharapkan {s.chain_id}.")
    return bool(contract(web).functions.isWorkIssued(work_id).call())


def _extract_revert_hex(err: Exception) -> str | None:
    for arg in getattr(err, "args", ()):
        if isinstance(arg, str) and arg.startswith("0x") and len(arg) >= 10:
            return arg.lower()
    msg = str(err)
    if "0x" in msg:
        idx = msg.find("0x")
        cand = msg[idx:].split("'")[0].split('"')[0].split(",")[0].split(")")[0].strip().lower()
        if len(cand) >= 10 and all(ch in "0123456789abcdef" for ch in cand[2:]):
            return cand
    return None


def _decode_mint_revert(err: Exception, creator: str, work_id: str) -> str:
    data = _extract_revert_hex(err)
    sel = data[:10] if data else ""
    if sel == "0x64a0ae92":
        return (
            f"Alamat wallet kreator ({creator}) ditolak kontrak sebagai penerima ERC-721 (ERC721InvalidReceiver): "
            "alamat tersebut memiliki kode kontrak/EIP-7702 yang tidak mengimplementasikan onERC721Received. "
            "Gunakan alamat wallet EOA MetaMask pribadi yang valid untuk kreator."
        )
    if sel == "0xe2517d3f":
        return "Wallet penanda tangan tidak memiliki CURATOR_ROLE di smart contract."
    known_selectors = {
        Web3.keccak(text="InvalidCreator(address)")[:4].hex(): f"Alamat kreator ({creator}) tidak valid (zero address).",
        Web3.keccak(text="EmptyWorkId()")[:4].hex(): "workId tidak boleh kosong.",
        Web3.keccak(text="WorkIdTooLong(uint256)")[:4].hex(): f"workId '{work_id}' melebihi batas 64 byte.",
        Web3.keccak(text="EmptyTokenURI()")[:4].hex(): "tokenURI tidak boleh kosong.",
        Web3.keccak(text="TokenURITooLong(uint256)")[:4].hex(): "tokenURI melebihi batas 512 byte.",
        Web3.keccak(text="WorkAlreadyIssued(string,uint256)")[:4].hex(): f"ID karya '{work_id}' sudah pernah diterbitkan on-chain.",
    }
    if sel and sel[2:] in known_selectors:
        return known_selectors[sel[2:]]
    return f"Simulasi mint() mengalami revert on-chain: {err}"


def simulate_mint(creator: str, work_id: str, token_uri: str, curator: str | None = None) -> int:
    """Validasi parameter dan simulasi eth_call mint() sebelum popup MetaMask untuk mencegah revert."""
    if not creator or not Web3.is_address(creator):
        raise MintSimulationFailed("Alamat wallet kreator tidak valid.")
    creator_cs = Web3.to_checksum_address(creator)
    if int(creator_cs, 16) == 0:
        raise MintSimulationFailed("Alamat wallet kreator tidak boleh address(0).")
    wid = (work_id or "").strip()
    if not wid:
        raise MintSimulationFailed("ID karya (workId) tidak boleh kosong.")
    if len(wid.encode("utf-8")) > 64:
        raise MintSimulationFailed("ID karya (workId) melebihi batas maksimal 64 byte.")
    uri = (token_uri or "").strip()
    if not uri:
        raise MintSimulationFailed("tokenURI tidak boleh kosong.")
    if len(uri.encode("utf-8")) > 512:
        raise MintSimulationFailed("tokenURI melebihi batas maksimal 512 byte.")

    s = get_settings()
    web = w3()
    if web.eth.chain_id != s.chain_id:
        raise ChainUnavailable(f"RPC berada di chainId {web.eth.chain_id}, diharapkan {s.chain_id}.")

    c = contract(web)
    call_opts = {}
    if curator and Web3.is_address(curator):
        call_opts["from"] = Web3.to_checksum_address(curator)
    try:
        token_id = c.functions.mint(creator_cs, wid, uri).call(call_opts)
        return int(token_id)
    except (ContractCustomError, ContractLogicError) as e:
        raise MintSimulationFailed(_decode_mint_revert(e, creator_cs, wid)) from e


def read_token(
    token_id: int,
    contract_address: str | None = None,
    expected_chain_id: int | None = None,
) -> dict:
    """Baca token pada kontrak dan chain yang tercatat untuk aset."""
    settings = get_settings()
    web = w3()
    expected_chain_id = settings.chain_id if expected_chain_id is None else expected_chain_id
    actual_chain_id = web.eth.chain_id
    if actual_chain_id != expected_chain_id:
        raise ChainUnavailable(
            f"RPC aktif berada di chainId {actual_chain_id}, sedangkan aset tercatat pada chainId {expected_chain_id}."
        )

    try:
        address = Web3.to_checksum_address(contract_address) if contract_address else _contract_address()
    except (TypeError, ValueError) as e:
        raise ChainUnavailable("Alamat smart contract aset tidak valid.") from e

    code = web.eth.get_code(address)
    if not code:
        msg = (
            f"Bytecode kontrak tidak ditemukan pada chainId {actual_chain_id} di alamat {address}. "
            "Periksa RPC/alamat deployment; node Hardhat yang baru di-reset perlu deployment ulang."
        )
        if actual_chain_id == 31337:
            raise TokenNotFoundOnChain(msg)
        raise ChainUnavailable(msg)

    c = web.eth.contract(address=address, abi=_abi())
    try:
        work_id, creator, owner, uri = c.functions.getWork(token_id).call()
    except ContractLogicError as e:
        revert_detail = " ".join(str(e).split())
        logger.warning(
            "On-chain getWork reverted: chain_id=%s contract=%s token_id=%s detail=%s",
            actual_chain_id,
            address,
            token_id,
            revert_detail,
            exc_info=True,
        )
        if "WorkNotFound" in revert_detail or "ERC721NonexistentToken" in revert_detail:
            raise TokenNotFoundOnChain(
                f"Token ID {token_id} tidak ditemukan pada kontrak {address} di chainId {actual_chain_id}; "
                "token belum di-mint pada kontrak ini atau state chain lokal telah berubah."
            ) from e
        raise ChainUnavailable(f"Kontrak menolak pembacaan token ID {token_id} pada {address}.") from e

    return {"work_id": work_id, "creator": creator, "owner": owner, "token_uri": uri}


def sync_local_chain_state(db, reviewer_id: int | None = None) -> dict:
    """Sinkronkan record aset lokal (chain 31337) dengan state kontrak Hardhat yang aktif.

    Menghapus record yatim di blockchain_assets & transactions yang token_id-nya tidak ada di kontrak aktif,
    lalu mengembalikan status hidangan terkait menjadi 'approved' tanpa menghapus data pengajuan/foto.
    """
    from sqlalchemy import select
    from ..models import BlockchainAsset, Dish, DishStatus, Review, Transaction

    s = get_settings()
    if s.chain_id != 31337:
        return {"synced": False, "reason": "not_local_chain", "reset_count": 0, "reset_dishes": []}

    try:
        web = w3()
        if web.eth.chain_id != s.chain_id:
            return {"synced": False, "reason": "wrong_network", "reset_count": 0, "reset_dishes": []}
        active_addr = _contract_address()
    except ChainUnavailable as e:
        return {"synced": False, "reason": str(e), "reset_count": 0, "reset_dishes": []}

    code = web.eth.get_code(active_addr)
    has_code = bool(code)
    total_supply = 0
    c = None
    if has_code:
        c = web.eth.contract(address=active_addr, abi=_abi())
        try:
            total_supply = int(c.functions.totalSupply().call())
        except Exception:  # noqa: BLE001
            total_supply = 0

    assets = db.scalars(select(BlockchainAsset).where(BlockchainAsset.chain_id == 31337)).all()
    reset_dishes: list[str] = []

    for asset in assets:
        orphaned = False
        if not has_code or total_supply == 0:
            orphaned = True
        else:
            try:
                asset_addr = Web3.to_checksum_address(asset.contract_address)
            except Exception:  # noqa: BLE001
                asset_addr = None
            if asset_addr != active_addr:
                orphaned = True
            else:
                try:
                    onchain_work_id, _, _, _ = c.functions.getWork(asset.token_id).call()
                    if asset.dish and onchain_work_id != asset.dish.work_id:
                        orphaned = True
                except ContractLogicError:
                    orphaned = True
                except Exception:  # noqa: BLE001
                    orphaned = False

        if orphaned:
            dish = asset.dish or db.get(Dish, asset.dish_id)
            dish_id = asset.dish_id
            work_id = dish.work_id if dish else f"dish#{dish_id}"
            db.delete(asset)
            db.query(Transaction).filter(
                Transaction.dish_id == dish_id,
                Transaction.chain_id == 31337,
            ).delete(synchronize_session=False)
            if dish:
                dish.status = DishStatus.approved
                dish.metadata_cid = None
                dish.metadata_sha256 = None
                dish.token_uri = None
                if reviewer_id is not None:
                    db.add(
                        Review(
                            dish_id=dish.id,
                            reviewer_id=reviewer_id,
                            action="chain_synced",
                            note="State Hardhat lokal berubah; status dikembalikan ke Disetujui untuk mint ulang.",
                        )
                    )
            reset_dishes.append(work_id)

    # Pulihkan dish berstatus published/publishing tanpa asset jika state chain lokal kosong
    if not has_code or total_supply == 0:
        stale_dishes = db.scalars(
            select(Dish).where(Dish.status.in_([DishStatus.published, DishStatus.publishing]))
        ).all()
        for dish in stale_dishes:
            if dish.asset is None:
                db.query(Transaction).filter(
                    Transaction.dish_id == dish.id,
                    Transaction.chain_id == 31337,
                ).delete(synchronize_session=False)
                dish.status = DishStatus.approved
                dish.metadata_cid = None
                dish.metadata_sha256 = None
                dish.token_uri = None
                if dish.work_id not in reset_dishes:
                    reset_dishes.append(dish.work_id)

    if reset_dishes:
        db.commit()

    return {
        "synced": True,
        "contract_address": active_addr,
        "has_bytecode": has_code,
        "total_supply": total_supply,
        "reset_count": len(reset_dishes),
        "reset_dishes": reset_dishes,
    }
