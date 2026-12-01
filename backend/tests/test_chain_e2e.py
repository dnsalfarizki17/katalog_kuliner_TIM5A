"""Uji integrasi dengan node Hardhat lokal NYATA (kontrak sungguhan di-deploy, transaksi sungguhan ditandatangani).

Kunci penanda tangan berasal dari mnemonic Hardhat publik dan hanya ada di kode uji ini; aplikasi tidak
menyimpannya. Jaringan = Hardhat lokal (chainId 31337), BUKAN Sepolia. Tes dilewati jika node tidak dapat dijalankan.
"""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest
from web3 import Web3

from app.config import REPO_ROOT, get_settings
from app.services import ai_client  # noqa: F401

from .helpers import auth, create_ready_dish, hardhat_account, link_wallet, login, make_curator, register

BC = REPO_ROOT / "blockchain"
RPC = "http://127.0.0.1:8545"


@pytest.fixture(scope="module")
def node():
    npx_bin = shutil.which("npx.cmd") if os.name == "nt" else shutil.which("npx")
    if not npx_bin or not (BC / "node_modules").exists():
        pytest.skip("npx/hardhat tidak tersedia")
    env = {**os.environ, "HARDHAT_NO_THROW": "1"}
    proc = subprocess.Popen([npx_bin, "hardhat", "node", "--hostname", "127.0.0.1", "--port", "8545"], cwd=BC, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w3 = Web3(Web3.HTTPProvider(RPC))
    for _ in range(90):
        try:
            if w3.is_connected():
                break
        except Exception:
            pass
        time.sleep(1)
    else:
        proc.kill()
        pytest.skip("node Hardhat tidak dapat dijalankan")
    dep = subprocess.run([npx_bin, "hardhat", "run", "scripts/deploy.js", "--network", "localhost"], cwd=BC, env=env, capture_output=True, text=True, timeout=180)
    assert dep.returncode == 0, dep.stdout + dep.stderr
    info = json.loads((BC / "deployments" / "localhost-31337.json").read_text())
    s = get_settings()
    s.contract_address, s.chain_id, s.chain_rpc_url = info["address"], 31337, RPC
    yield {"w3": w3, "address": info["address"], "deploy": info}
    proc.terminate()
    try:
        proc.wait(10)
    except Exception:
        proc.kill()


def contract(w3, address):
    abi = json.loads((BC / "abi" / "KatalogKuliner.json").read_text())
    return w3.eth.contract(address=address, abi=abi)


def send(w3, fn, acct, gas=None):
    tx = fn.build_transaction({"from": acct.address, "nonce": w3.eth.get_transaction_count(acct.address), "gas": gas or 500000, "gasPrice": w3.eth.gas_price, "chainId": 31337})
    signed = acct.sign_transaction(tx)
    return w3.eth.send_raw_transaction(signed.raw_transaction).to_0x_hex() if hasattr(signed.raw_transaction, "to_0x_hex") else "0x" + w3.eth.send_raw_transaction(signed.raw_transaction).hex()


_PAD = {"next": 100}


def pad_ids(email):
    """Chain persisten antar-tes sedangkan DB di-reset: geser ID karya agar ID on-chain tidak bertabrakan
    (kontrak memang menolak ID karya yang sudah diterbitkan - itu perilaku yang diuji di Hardhat test)."""
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import Dish, User

    with SessionLocal() as db:
        uid = db.scalar(select(User.id).where(User.email == email.lower()))
        db.add(Dish(id=_PAD["next"], work_id=f"PAD-{_PAD['next']}", name="pad", creator_id=uid))
        db.commit()
    _PAD["next"] += 100


def approved_dish(client, node, email_suffix="", pad=True):
    """Kreator (akun #1) -> kurator (akun #0) -> status approved."""
    ctok = register(client, f"kreator{email_suffix}@uji.id")
    if pad:
        pad_ids(f"kreator{email_suffix}@uji.id")
    link_wallet(client, ctok, hardhat_account(1))
    make_curator(f"kurator{email_suffix}@uji.id")
    ktok = login(client, f"kurator{email_suffix}@uji.id")
    link_wallet(client, ktok, hardhat_account(0))
    did = create_ready_dish(client, ctok)
    assert client.post(f"/api/dishes/{did}/submit", headers=auth(ctok)).status_code == 200
    client.post(f"/api/curation/dishes/{did}/start-review", headers=auth(ktok))
    assert client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ktok), json={}).json()["status"] == "approved"
    return ctok, ktok, did


def prepare(client, ktok, did):
    r = client.post(f"/api/curation/dishes/{did}/publish/prepare", headers=auth(ktok))
    assert r.status_code == 200, r.text
    return r.json()


def test_deploy_record_is_real(node):
    d = node["deploy"]
    assert d["status"] == "success" and d["chainId"] == 31337 and int(d["gasUsed"]) > 0 and d["network"] == "localhost"
    assert "BUKAN bukti Sepolia" in d["note"]


def test_scenario1_success_full_flow_then_verify_and_transfer(client, node):
    w3 = node["w3"]
    ctok, ktok, did = approved_dish(client, node, pad=False)
    prep = prepare(client, ktok, did)
    assert client.get(f"/api/gallery/FOOD-{did:03d}").json()["status"] == "publishing"  # belum published
    m = prep["mint"]
    assert m["creator"] == hardhat_account(1).address and "/api/ipfs-local/" in m["token_uri"]
    c = contract(w3, prep["contract_address"])
    txh = send(w3, c.functions.mint(m["creator"], m["work_id"], m["token_uri"]), hardhat_account(0))
    r = client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": txh})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["state"] == "confirmed" and body["dish_status"] == "published"
    a = body["dish"]["asset"]
    assert a["token_id"] == 1 and a["mint_tx_hash"] == txh.lower() and a["gas_used"] > 0 and a["chain_id"] == 31337
    # galeri & verifikasi menampilkan bukti NYATA
    v = client.get(f"/api/verify/FOOD-{did:03d}?check_ipfs=true").json()
    assert v["published"] and v["onchain"]["ok"] and v["onchain"]["owner"] == hardhat_account(1).address
    assert v["onchain"]["token_uri"] == a["token_uri"] and v["ipfs"]["state"] == "ok"
    # metadata IPFS memuat atribusi, sumber, lisensi, bantuan AI; tidak memuat email
    meta = json.loads(client.get(f"/api/ipfs-local/{body['dish']['metadata_cid']}").content)
    assert meta["properties"]["work_id"] == f"FOOD-{did:03d}" and meta["properties"]["license"]["code"] == "CC-BY-4.0"
    assert meta["properties"]["sources"] and "ai_assistance" in meta["properties"] and "/api/ipfs-local/" in meta["image"]
    assert "@" not in json.dumps(meta)
    # transfer ERC-721 oleh pemilik; verifikasi mengikuti pemilik baru
    tx2 = send(w3, c.functions.transferFrom(hardhat_account(1).address, hardhat_account(3).address, 1), hardhat_account(1))
    w3.eth.wait_for_transaction_receipt(tx2)
    assert client.get(f"/api/verify/FOOD-{did:03d}").json()["onchain"]["owner"] == hardhat_account(3).address
    # tx yang sama tidak dapat dipakai untuk karya lain / diulang
    assert client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": txh}).status_code == 409


def test_scenario5_user_rejects_or_wrong_network_returns_to_approved(client, node):
    ctok, ktok, did = approved_dish(client, node, "5")
    prepare(client, ktok, did)
    r = client.post(f"/api/curation/dishes/{did}/publish/abort", headers=auth(ktok), json={"reason": "user_rejected"})
    assert r.status_code == 200 and r.json()["status"] == "approved" and r.json()["asset"] is None
    assert r.json()["transactions"][-1]["status"] == "rejected"
    prepare(client, ktok, did)
    r = client.post(f"/api/curation/dishes/{did}/publish/abort", headers=auth(ktok), json={"reason": "wrong_network", "detail": "wallet di chainId 1"})
    assert r.json()["status"] == "approved" and "wrong_network" in r.json()["transactions"][-1]["error"]
    # tidak ada klaim published/bukti
    assert client.get(f"/api/verify/FOOD-{did:03d}").json()["published"] is False
    # abort tanpa penerbitan aktif ditolak
    assert client.post(f"/api/curation/dishes/{did}/publish/abort", headers=auth(ktok), json={}).status_code == 409


def test_reverted_tx_is_failed_never_published(client, node):
    w3 = node["w3"]
    ctok, ktok, did = approved_dish(client, node, "R")
    prep = prepare(client, ktok, did)
    m = prep["mint"]
    c = contract(w3, prep["contract_address"])
    # akun #5 tidak memiliki CURATOR_ROLE -> transaksi ditambang dengan status 0 (revert)
    txh = send(w3, c.functions.mint(m["creator"], m["work_id"], m["token_uri"]), hardhat_account(5), gas=300000)
    rc = w3.eth.wait_for_transaction_receipt(txh)
    assert rc["status"] == 0
    r = client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": txh}).json()
    assert r["state"] == "reverted" and r["dish_status"] == "failed"
    assert client.get(f"/api/gallery/FOOD-{did:03d}").status_code == 404  # 'failed' tidak tampil di galeri publik
    det = client.get(f"/api/curation/dishes/{did}", headers=auth(ktok)).json()
    assert det["asset"] is None and det["status"] == "failed" and det["transactions"][-1]["status"] == "reverted"
    # coba lagi: kembali approved, siapkan ulang, kali ini berhasil dengan akun kurator
    assert client.post(f"/api/curation/dishes/{did}/publish/retry", headers=auth(ktok)).json()["status"] == "approved"
    prep = prepare(client, ktok, did)
    txh2 = send(w3, c.functions.mint(m["creator"], m["work_id"], prep["mint"]["token_uri"]), hardhat_account(0))
    r2 = client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": txh2}).json()
    assert r2["dish_status"] == "published"


def test_tx_for_other_work_is_rejected_as_mismatch(client, node):
    w3 = node["w3"]
    ctok, ktok, did = approved_dish(client, node, "M")
    prep = prepare(client, ktok, did)
    c = contract(w3, prep["contract_address"])
    # transaksi sah di kontrak, tetapi untuk ID karya lain -> tidak boleh membuat karya ini 'published'
    txh = send(w3, c.functions.mint(hardhat_account(1).address, "FOOD-LAIN-999", "ipfs://lain"), hardhat_account(0))
    w3.eth.wait_for_transaction_receipt(txh)
    r = client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": txh}).json()
    assert r["state"] == "mismatch" and r["dish_status"] == "failed"


def test_unknown_tx_hash_stays_publishing_and_rpc_down_is_503(client, node):
    ctok, ktok, did = approved_dish(client, node, "U")
    prepare(client, ktok, did)
    r = client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": "0x" + "ab" * 32}).json()
    assert r["state"] == "not_found" and r["dish_status"] == "publishing" and r["tx_status"] == "pending"
    reviews_before = client.get(f"/api/curation/dishes/{did}", headers=auth(ktok)).json()["reviews"]
    for _ in range(2):
        status = client.get(f"/api/curation/dishes/{did}/publish/status", headers=auth(ktok)).json()
        assert status["state"] == "not_found" and status["tx_status"] == "pending"
    reviews_after = client.get(f"/api/curation/dishes/{did}", headers=auth(ktok)).json()["reviews"]
    assert len(reviews_after) == len(reviews_before)  # polling pending tidak menggandakan riwayat audit
    s = get_settings()
    old = s.chain_rpc_url
    s.chain_rpc_url = "http://127.0.0.1:9"
    try:
        r = client.get(f"/api/curation/dishes/{did}/publish/status", headers=auth(ktok))
        assert r.status_code == 503 and r.json()["detail"]["code"] == "chain_unavailable"
    finally:
        s.chain_rpc_url = old
    assert client.get(f"/api/gallery/FOOD-{did:03d}").json()["status"] == "publishing"  # tidak berubah


def test_wrong_network_rpc_detected(client, node):
    from app.services import chain

    s = get_settings()
    s.chain_id = 1
    try:
        v = chain.verify_mint("0x" + "cd" * 32, "FOOD-001", hardhat_account(1).address, "ipfs://x")
        assert v.state == "wrong_network"
    finally:
        s.chain_id = 31337


def test_scenario6_ipfs_media_changed_or_missing_detected(client, node):
    w3 = node["w3"]
    ctok, ktok, did = approved_dish(client, node, "I")
    prep = prepare(client, ktok, did)
    c = contract(w3, prep["contract_address"])
    m = prep["mint"]
    txh = send(w3, c.functions.mint(m["creator"], m["work_id"], m["token_uri"]), hardhat_account(0))
    assert client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": txh}).json()["dish_status"] == "published"
    path = get_settings().storage_dir / "ipfs-local" / prep["ipfs"]["metadata_cid"]
    original = path.read_bytes()
    path.write_bytes(original.replace(b"Hidangan Uji", b"Hidangan Palsu"))
    v = client.get(f"/api/verify/FOOD-{did:03d}?check_ipfs=true").json()
    assert v["ipfs"]["state"] == "changed" and "tidak sama" in v["ipfs"]["warning"]
    path.unlink()
    v = client.get(f"/api/verify/FOOD-{did:03d}?check_ipfs=true").json()
    assert v["ipfs"]["state"] == "unreachable"
    assert v["published"] is True and v["onchain"]["ok"]  # bukti on-chain tetap terbaca terpisah dari IPFS


def test_scenario6_photo_media_changed_or_missing_detected(client, node):
    """Skenario 6 untuk MEDIA (foto): berkas foto di IPFS berubah / hilang harus terdeteksi walau metadata utuh."""
    w3 = node["w3"]
    ctok, ktok, did = approved_dish(client, node, "J")
    prep = prepare(client, ktok, did)
    c = contract(w3, prep["contract_address"])
    m = prep["mint"]
    txh = send(w3, c.functions.mint(m["creator"], m["work_id"], m["token_uri"]), hardhat_account(0))
    assert client.post(f"/api/curation/dishes/{did}/publish/submit-tx", headers=auth(ktok), json={"tx_hash": txh}).json()["dish_status"] == "published"
    url = f"/api/verify/FOOD-{did:03d}?check_ipfs=true"
    v = client.get(url).json()
    assert v["ipfs"]["overall"] == "ok" and v["ipfs"]["image"]["state"] == "ok" and v["ipfs"]["image"]["cid"] == prep["ipfs"]["image_cid"]
    assert v["ipfs"]["image"]["pinned"] is False  # penyedia local: jujur menyatakan tidak dipin publik
    path = get_settings().storage_dir / "ipfs-local" / prep["ipfs"]["image_cid"]
    original = path.read_bytes()
    path.write_bytes(original + b"\x00tampered")
    v = client.get(url).json()
    assert v["ipfs"]["overall"] == "changed" and v["ipfs"]["image"]["state"] == "changed" and v["ipfs"]["metadata"]["state"] == "ok"
    path.unlink()
    v = client.get(url).json()
    assert v["ipfs"]["overall"] == "unreachable" and v["ipfs"]["image"]["state"] == "unreachable" and v["ipfs"]["metadata"]["state"] == "ok"
    assert v["published"] is True and v["onchain"]["ok"]


def test_ipfs_unavailable_blocks_prepare_and_keeps_approved(client, node):
    ctok, ktok, did = approved_dish(client, node, "P")
    s = get_settings()
    old = (s.ipfs_provider, s.ipfs_kubo_api_url)
    s.ipfs_provider, s.ipfs_kubo_api_url = "kubo", "http://127.0.0.1:9"
    try:
        r = client.post(f"/api/curation/dishes/{did}/publish/prepare", headers=auth(ktok))
        assert r.status_code == 503 and r.json()["detail"]["code"] == "ipfs_unavailable"
    finally:
        s.ipfs_provider, s.ipfs_kubo_api_url = old
    assert client.get(f"/api/curation/dishes/{did}", headers=auth(ktok)).json()["status"] == "approved"


def test_cannot_publish_when_wallets_missing(client, node):
    ctok = register(client, "kw@uji.id")
    link_wallet(client, ctok, hardhat_account(1))
    make_curator("kk@uji.id")
    ktok = login(client, "kk@uji.id")  # kurator belum verifikasi wallet
    did = create_ready_dish(client, ctok)
    client.post(f"/api/dishes/{did}/submit", headers=auth(ctok))
    client.post(f"/api/curation/dishes/{did}/start-review", headers=auth(ktok))
    client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ktok), json={})
    r = client.post(f"/api/curation/dishes/{did}/publish/prepare", headers=auth(ktok))
    assert r.status_code == 422 and "wallet kurator" in r.json()["detail"]
