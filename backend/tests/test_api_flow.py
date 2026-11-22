import io
import os

import pytest
from PIL import Image

from app.config import get_settings
from app.services import ai_client

from .helpers import (auth, create_ready_dish, dish_payload, hardhat_account, jpeg_bytes, link_wallet, login, make_curator, register)


def creator(client, email="kreator@uji.id", wallet=True):
    t = register(client, email)
    if wallet:
        link_wallet(client, t, hardhat_account(1))
    return t


def curator(client):
    make_curator()
    return login(client, "kurator@uji.id")


# ---------------- autentikasi & otorisasi ----------------
def test_register_login_me_and_curator_cannot_self_register(client):
    r = client.post("/api/auth/register", json={"email": "x@uji.id", "password": "password-uji-1", "display_name": "X", "role": "curator"})
    assert r.status_code == 422  # peran kurator tidak dapat dipilih sendiri
    t = register(client, "a@uji.id")
    me = client.get("/api/auth/me", headers=auth(t)).json()
    assert me["role"] == "creator" and me["wallet_verified"] is False
    assert client.post("/api/auth/login", json={"email": "a@uji.id", "password": "salah-salah"}).status_code == 401
    assert client.post("/api/auth/register", json={"email": "a@uji.id", "password": "password-uji-1", "display_name": "Aa"}).status_code == 409
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=auth("token.palsu.sekali")).status_code == 401


def test_role_enforcement_on_backend(client):
    ctok, ktok = creator(client), curator(client)
    did = create_ready_dish(client, ctok)
    # kreator tidak boleh mengakses API kurator; kurator tidak boleh membuat karya; tanpa login ditolak
    assert client.get("/api/curation/queue", headers=auth(ctok)).status_code == 403
    assert client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ctok), json={}).status_code == 403
    assert client.post("/api/dishes", headers=auth(ktok), json=dish_payload()).status_code == 403
    assert client.get("/api/curation/queue").status_code == 401
    vtok = register(client, "v@uji.id", role="visitor")
    assert client.post("/api/dishes", headers=auth(vtok), json=dish_payload()).status_code == 403
    # kreator lain tidak dapat melihat/mengubah karya orang lain
    other = register(client, "lain@uji.id")
    assert client.get(f"/api/me/dishes/{did}", headers=auth(other)).status_code == 404
    assert client.put(f"/api/dishes/{did}", headers=auth(other), json=dish_payload()).status_code == 404
    # draf tidak tampil di galeri publik maupun detail publik
    assert client.get("/api/gallery").json()["total"] == 0
    assert client.get("/api/gallery/FOOD-001").status_code == 404


def test_wallet_signature_must_match_and_nonce_single_use(client):
    t = register(client, "w@uji.id")
    from eth_account.messages import encode_defunct

    ch = client.post("/api/auth/wallet/challenge", headers=auth(t)).json()["message"]
    wrong = hardhat_account(2).sign_message(encode_defunct(text=ch)).signature.hex()
    r = client.post("/api/auth/wallet/verify", headers=auth(t), json={"address": hardhat_account(1).address, "signature": wrong})
    assert r.status_code == 400  # tanda tangan dari akun lain
    good = hardhat_account(1).sign_message(encode_defunct(text=ch)).signature.hex()
    assert client.post("/api/auth/wallet/verify", headers=auth(t), json={"address": hardhat_account(1).address, "signature": good}).status_code == 200
    # nonce sekali pakai: replay ditolak
    assert client.post("/api/auth/wallet/verify", headers=auth(t), json={"address": hardhat_account(1).address, "signature": good}).status_code == 400


# ---------------- upload & validasi ----------------
def test_upload_validation_corrupt_nonimage_and_exif_stripped(client):
    ctok = creator(client)
    did = client.post("/api/dishes", headers=auth(ctok), json=dish_payload()).json()["id"]
    up = lambda name, data: client.post(f"/api/dishes/{did}/images", headers=auth(ctok), files={"file": (name, data, "image/jpeg")})
    good = jpeg_bytes()
    assert up("rusak.jpg", good[: len(good) // 2]).status_code == 422  # berkas terpotong/rusak
    assert up("x.jpg", b"ini bukan gambar").status_code == 422
    assert up("kosong.jpg", b"").status_code == 422
    assert up("script.jpg", b"<script>alert(1)</script>").status_code == 422
    r = up("ok.jpg", jpeg_bytes(exif=True))
    assert r.status_code == 201
    stored = next((get_settings().storage_dir / "images").iterdir())
    assert not Image.open(stored).getexif().get(271)  # EXIF (Make) sudah dibuang
    assert up("dup.jpg", jpeg_bytes(exif=True)).status_code == 409  # foto identik ditolak
    # ukuran melebihi batas
    big = io.BytesIO()
    Image.new("RGB", (64, 64)).save(big, "PNG")
    s = get_settings()
    old = s.max_upload_bytes
    s.max_upload_bytes = 100
    try:
        assert up("besar.png", jpeg_bytes(size=(600, 600))).status_code == 422
    finally:
        s.max_upload_bytes = old


def test_submit_requires_complete_and_verified_wallet(client):
    ctok = creator(client, wallet=False)
    did = client.post("/api/dishes", headers=auth(ctok), json=dish_payload(license_code="IZIN-PEMILIK", facts=[{"kind": "bahan", "text": "Fakta tanpa sumber", "source_index": None}])).json()["id"]
    r = client.post(f"/api/dishes/{did}/submit", headers=auth(ctok))
    assert r.status_code == 422
    errs = " | ".join(r.json()["detail"]["errors"])
    for expect in ("foto", "merujuk pada sumber", "izin pemilik", "wallet"):
        assert expect in errs
    link_wallet(client, ctok, hardhat_account(1))
    client.put(f"/api/dishes/{did}", headers=auth(ctok), json=dish_payload())
    client.post(f"/api/dishes/{did}/images", headers=auth(ctok), files={"file": ("a.jpg", jpeg_bytes(), "image/jpeg")})
    r = client.post(f"/api/dishes/{did}/submit", headers=auth(ctok))
    assert r.status_code == 200 and r.json()["status"] == "submitted"
    # setelah diajukan, kreator tidak dapat mengubah
    assert client.put(f"/api/dishes/{did}", headers=auth(ctok), json=dish_payload(name="Ubah")).status_code == 409


# ---------------- alur kurasi ----------------
def test_curation_state_machine_and_revision_loop(client):
    ctok, ktok = creator(client), curator(client)
    did = create_ready_dish(client, ctok)
    assert client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ktok), json={}).status_code == 404  # draf tak terlihat kurator
    client.post(f"/api/dishes/{did}/submit", headers=auth(ctok))
    # tidak bisa langsung approve dari submitted
    assert client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ktok), json={}).status_code == 409
    assert client.post(f"/api/curation/dishes/{did}/start-review", headers=auth(ktok)).json()["status"] == "reviewing"
    assert client.post(f"/api/curation/dishes/{did}/request-revision", headers=auth(ktok), json={}).status_code == 422  # catatan wajib
    r = client.post(f"/api/curation/dishes/{did}/request-revision", headers=auth(ktok), json={"note": "Tambahkan sumber kedua."})
    assert r.json()["status"] == "revision"
    mine = client.get("/api/me/dishes", headers=auth(ctok)).json()[0]
    assert mine["status"] == "revision" and "sumber kedua" in mine["curator_note"]
    # kreator merevisi lalu mengajukan ulang
    assert client.put(f"/api/dishes/{did}", headers=auth(ctok), json=dish_payload(story="Cerita direvisi.")).status_code == 200
    assert client.post(f"/api/dishes/{did}/submit", headers=auth(ctok)).json()["status"] == "submitted"
    client.post(f"/api/curation/dishes/{did}/start-review", headers=auth(ktok))
    assert client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ktok), json={"note": "Lengkap."}).json()["status"] == "approved"
    # sudah approved: tidak muncul status published; tidak ada asset
    d = client.get(f"/api/gallery/FOOD-{did:03d}").json()
    assert d["status"] == "approved" and d["asset"] is None
    v = client.get(f"/api/verify/FOOD-{did:03d}").json()
    assert v["published"] is False and v["asset"] is None and v["onchain"] is None  # tidak ada bukti blockchain palsu
    # reject final
    did2 = create_ready_dish(client, ctok, name="Karya Kedua")
    client.post(f"/api/dishes/{did2}/submit", headers=auth(ctok))
    assert client.post(f"/api/curation/dishes/{did2}/reject", headers=auth(ktok), json={"note": "Tidak berizin."}).json()["status"] == "rejected"
    assert client.put(f"/api/dishes/{did2}", headers=auth(ctok), json=dish_payload()).status_code == 409


# ---------------- AI (di-mock: hanya menguji logika backend) ----------------
def test_ai_unavailable_is_handled_and_prediction_correction_logged(client, monkeypatch):
    ctok = creator(client)
    did = create_ready_dish(client, ctok)
    # skenario 3: layanan/model AI gagal -> 503 terstruktur, pengajuan tetap bisa dilanjutkan manual
    r = client.post(f"/api/dishes/{did}/classify", headers=auth(ctok))
    assert r.status_code == 503 and r.json()["detail"]["code"] == "ai_unavailable"
    assert client.get(f"/api/me/dishes/{did}", headers=auth(ctok)).json()["predictions"] == []

    def fake(image_bytes, filename="x"):
        return {"mode": "mock", "preprocess_ms": 1.0,
                "cnn": {"label": "ayam-cincane", "confidence": 0.61, "probabilities": {"nasi-kuning-samarinda": 0.2, "ayam-cincane": 0.61, "amplang-samarinda": 0.19}, "inference_ms": 2.0, "model_version": "MOCK"},
                "svm": {"label": "nasi-kuning-samarinda", "confidence": 0.5, "probabilities": {}, "inference_ms": 1.0, "model_version": "MOCK"}}

    monkeypatch.setattr(ai_client, "classify", fake)
    preds = client.post(f"/api/dishes/{did}/classify", headers=auth(ctok)).json()["predictions"]
    assert {p["model_kind"] for p in preds} == {"cnn", "svm"} and all(p["service_mode"] == "mock" for p in preds)
    # skenario 4: prediksi dikoreksi manusia -> kategori berubah, koreksi tercatat
    assert client.post(f"/api/dishes/{did}/category", headers=auth(ctok), json={"category_slug": "amplang-samarinda"}).status_code == 200
    d = client.get(f"/api/me/dishes/{did}", headers=auth(ctok)).json()
    assert d["category"]["slug"] == "amplang-samarinda"
    assert all(p["corrected_category_id"] for p in d["predictions"])
    assert any(r["action"] == "correct_category" for r in d["reviews"])
    assert client.post(f"/api/dishes/{did}/category", headers=auth(ctok), json={"category_slug": "tidak-ada"}).status_code == 422


def test_ai_http_client_handles_down_service():
    # AI service tidak berjalan pada port ini
    s = get_settings()
    old = s.ai_service_url
    s.ai_service_url = "http://127.0.0.1:9"
    try:
        with pytest.raises(ai_client.AIUnavailable):
            ai_client.classify(b"x")
    finally:
        s.ai_service_url = old
