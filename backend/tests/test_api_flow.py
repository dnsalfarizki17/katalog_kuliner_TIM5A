import io
import os
from types import SimpleNamespace

import pytest
from PIL import Image
from pydantic import ValidationError

from app import schemas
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
def test_demo_login_domain_is_development_only(monkeypatch):
    monkeypatch.setattr(schemas, "get_settings", lambda: SimpleNamespace(is_production=False))
    assert schemas.LoginIn(email="kurator.demo@example.test", password="demo-password-123").email == "kurator.demo@example.test"

    monkeypatch.setattr(schemas, "get_settings", lambda: SimpleNamespace(is_production=True))
    with pytest.raises(ValidationError):
        schemas.LoginIn(email="kurator.demo@example.test", password="demo-password-123")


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


def test_verify_reads_contract_address_and_chain_from_asset_record(client, monkeypatch):
    from app.db import SessionLocal
    from app.models import BlockchainAsset, Dish, DishStatus
    from app.services import chain

    ctok = creator(client)
    did = create_ready_dish(client, ctok)
    work_id = f"FOOD-{did:03d}"
    recorded_address = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
    with SessionLocal() as db:
        dish = db.get(Dish, did)
        dish.status = DishStatus.published
        db.add(BlockchainAsset(
            dish_id=did,
            chain_id=31337,
            contract_address=recorded_address,
            token_id=42,
            token_uri="ipfs://metadata",
            creator_address=hardhat_account(1).address,
            curator_address=hardhat_account(0).address,
            mint_tx_hash="0x" + "ab" * 32,
            block_number=3,
            gas_used=21000,
        ))
        db.commit()

    calls = {}

    def read_token(token_id, contract_address=None, expected_chain_id=None):
        calls.update(token_id=token_id, contract_address=contract_address, expected_chain_id=expected_chain_id)
        return {
            "work_id": work_id,
            "creator": hardhat_account(1).address,
            "owner": hardhat_account(1).address,
            "token_uri": "ipfs://metadata",
        }

    monkeypatch.setattr(chain, "read_token", read_token)
    response = client.get(f"/api/verify/{work_id}")

    assert response.status_code == 200 and response.json()["onchain"]["ok"] is True
    assert calls == {"token_id": 42, "contract_address": recorded_address, "expected_chain_id": 31337}


# ---------------- AI (di-mock: hanya menguji logika backend) ----------------
def test_ai_unavailable_is_handled_and_prediction_correction_logged(client, monkeypatch):
    ctok = creator(client)
    did = create_ready_dish(client, ctok)
    # skenario 3: layanan/model AI gagal -> 503 terstruktur, pengajuan tetap bisa dilanjutkan manual
    r = client.post(f"/api/dishes/{did}/classify", headers=auth(ctok))
    assert r.status_code == 503 and r.json()["detail"]["code"] == "ai_unavailable"
    assert client.get(f"/api/me/dishes/{did}", headers=auth(ctok)).json()["predictions"] == []

    def fake(image_bytes, filename="x", mime_type="image/jpeg"):
        return {"mode": "mock", "preprocess_ms": 1.0,
                "cnn": {"label": None, "confidence": 0.61, "probabilities": {"nasi-kuning-samarinda": 0.2, "ayam-cincane": 0.61, "amplang-samarinda": 0.19}, "inference_ms": 2.0, "model_version": "MOCK"},
                "svm": {"label": "nasi-kuning-samarinda", "confidence": 0.5, "probabilities": {}, "inference_ms": 1.0, "model_version": "MOCK"}}

    monkeypatch.setattr(ai_client, "classify", fake)
    preds = client.post(f"/api/dishes/{did}/classify", headers=auth(ctok)).json()["predictions"]
    assert {p["model_kind"] for p in preds} == {"cnn", "svm"} and all(p["service_mode"] == "mock" for p in preds)
    cnn_prediction = next(p for p in preds if p["model_kind"] == "cnn")
    assert cnn_prediction["predicted_slug"] is None
    assert cnn_prediction["candidate_slug"] == "ayam-cincane" and cnn_prediction["status"] == "uncertain"
    # skenario 4: prediksi dikoreksi manusia -> kategori berubah, koreksi tercatat
    assert client.post(f"/api/dishes/{did}/category", headers=auth(ctok), json={"category_slug": "amplang-samarinda"}).status_code == 200
    d = client.get(f"/api/me/dishes/{did}", headers=auth(ctok)).json()
    assert d["category"]["slug"] == "amplang-samarinda"
    assert all(p["corrected_category_id"] for p in d["predictions"])
    assert any(r["action"] == "correct_category" for r in d["reviews"])
    assert client.post(f"/api/dishes/{did}/category", headers=auth(ctok), json={"category_slug": "tidak-ada"}).status_code == 422


def test_gemini_prediction_analysis_is_persisted_without_changing_classify_contract(client, monkeypatch):
    ctok = creator(client)
    did = create_ready_dish(client, ctok)
    captured = {}

    def fake(image_bytes, filename="x", mime_type="image/jpeg"):
        captured["mime_type"] = mime_type
        return {
            "mode": "real",
            "preprocess_ms": 0.2,
            "gemini": {
                "label": "nasi-kuning-samarinda",
                "candidate_label": "nasi-kuning-samarinda",
                "status": "classified",
                "confidence": 0.92,
                "confidence_threshold": 0.7,
                "probabilities": {},
                "analysis": {
                    "is_food": True,
                    "food_name": "Nasi Kuning",
                    "confidence": 92,
                    "description": "Nasi berwarna kuning dengan lauk merah terlihat.",
                    "estimated_calories": "450 - 550 kkal",
                    "category_candidate": "nasi-kuning-samarinda",
                    "status": "classified",
                },
                "inference_ms": 25.0,
                "model_version": "gemini-2.5-flash",
            },
        }

    monkeypatch.setattr(ai_client, "classify", fake)
    result = client.post(f"/api/dishes/{did}/classify", headers=auth(ctok))
    assert result.status_code == 200 and set(result.json()) == {"predictions", "note"}
    prediction = result.json()["predictions"][0]
    assert captured["mime_type"] == "image/jpeg"
    assert prediction["model_kind"] == "gemini"
    assert prediction["predicted_slug"] == "nasi-kuning-samarinda"
    assert prediction["analysis"]["food_name"] == "Nasi Kuning"
    assert prediction["analysis"]["confidence"] == 92
    assert prediction["analysis"]["estimated_calories"] == "450 - 550 kkal"


def test_ai_rate_limit_is_returned_as_http_429(client, monkeypatch):
    ctok = creator(client)
    did = create_ready_dish(client, ctok)

    def rate_limited(*_args, **_kwargs):
        raise ai_client.AIRateLimited("Kuota Gemini habis.")

    monkeypatch.setattr(ai_client, "classify", rate_limited)
    result = client.post(f"/api/dishes/{did}/classify", headers=auth(ctok))

    assert result.status_code == 429
    assert result.json()["detail"]["code"] == "ai_rate_limited"
    assert "Kuota Gemini" in result.json()["detail"]["message"]


def test_ai_client_rejects_legacy_service_and_explains_restart(monkeypatch):
    monkeypatch.setattr(ai_client, "health", lambda: {"status": "ok", "cnn": "old-checkpoint"})
    with pytest.raises(ai_client.AIUnavailable, match="Klasifikasi Gemini belum tersedia"):
        ai_client.classify(b"image-bytes")


def test_ai_client_allows_retry_when_gemini_contract_is_configured(monkeypatch):
    monkeypatch.setattr(ai_client, "health", lambda: {
        "status": "degraded",
        "mode": "real",
        "engine": "gemini_vision",
        "gemini_vision": True,
        "provider": "vertex_ai_express",
        "model": "gemini-2.5-flash",
        "structured_output_ready": True,
        "schema_fields": list(ai_client.GEMINI_SCHEMA_FIELDS),
        "legacy_models_loaded": False,
        "provider_error": "HTTP 403 from prior provider request",
    })
    captured = {}

    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"mode": "real", "gemini": {"label": "nasi-kuning-samarinda"}}

    def fake_post(url, *, files, timeout):
        captured.update(url=url, files=files, timeout=timeout)
        return Response()

    monkeypatch.setattr(ai_client.httpx, "post", fake_post)
    result = ai_client.classify(b"image-bytes", "meal.webp", "image/webp")

    assert result["gemini"]["label"] == "nasi-kuning-samarinda"
    assert captured["files"]["file"] == ("meal.webp", b"image-bytes", "image/webp")


def test_ai_health_marks_old_cnn_service_as_legacy(monkeypatch):
    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"status": "ok", "cnn": "old-checkpoint", "svm": "old-checkpoint"}

    monkeypatch.setattr(ai_client.httpx, "get", lambda *args, **kwargs: Response())
    health = ai_client.health()
    assert health["status"] == "legacy_service"
    assert "Restart service AI" in health["error"]


def test_synthetic_prediction_is_serialized_as_unverified():
    from datetime import datetime, timezone

    from app.models import AIPrediction
    from app.serializers import prediction_out

    prediction = AIPrediction(
        id=1, dish_id=1, image_id=1, model_kind="cnn", model_version="cnn-smoke",
        predicted_slug="ayam-cincane", confidence=0.66,
        probabilities={"nasi-kuning-samarinda": 0.1, "ayam-cincane": 0.66, "amplang-samarinda": 0.24},
        service_mode="synthetic_test", created_at=datetime.now(timezone.utc),
    )
    serialized = prediction_out(prediction)
    assert serialized["status"] == "unverified"
    assert serialized["candidate_slug"] == "ayam-cincane"


def test_pending_publish_status_is_visible_without_repeating_audit(client, monkeypatch):
    from app.services import chain
    from app.services.chain import MintVerification

    ctok, ktok = creator(client), curator(client)
    link_wallet(client, ktok, hardhat_account(0))
    did = create_ready_dish(client, ctok)
    assert client.post(f"/api/dishes/{did}/submit", headers=auth(ctok)).json()["status"] == "submitted"
    client.post(f"/api/curation/dishes/{did}/start-review", headers=auth(ktok))
    assert client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ktok), json={}).json()["status"] == "approved"

    monkeypatch.setattr(chain, "public_config", lambda: {
        "chain_id": 31337,
        "chain_name": "Hardhat Lokal",
        "contract_address": "0x0000000000000000000000000000000000000001",
    })
    monkeypatch.setattr(chain, "verify_mint", lambda *args: MintVerification("not_found", "Transaksi belum ditemukan."))
    assert client.post(f"/api/curation/dishes/{did}/publish/prepare", headers=auth(ktok)).status_code == 200
    result = client.post(
        f"/api/curation/dishes/{did}/publish/submit-tx",
        headers=auth(ktok),
        json={"tx_hash": "0x" + "ab" * 32},
    )
    assert result.status_code == 200
    assert result.json()["state"] == "not_found" and result.json()["dish_status"] == "publishing"
    tx = result.json()["dish"]["transactions"][-1]
    assert tx["status"] == "pending" and tx["chain_id"] == 31337

    reviews_before = result.json()["dish"]["reviews"]
    for _ in range(2):
        status = client.get(f"/api/curation/dishes/{did}/publish/status", headers=auth(ktok))
        assert status.status_code == 200
        assert status.json()["state"] == "not_found" and status.json()["tx_status"] == "pending"
        assert status.json()["tx_chain_id"] == 31337
    reviews_after = client.get(f"/api/curation/dishes/{did}", headers=auth(ktok)).json()["reviews"]
    assert len(reviews_after) == len(reviews_before)

    recovery_url = f"/api/curation/dishes/{did}/publish/recover-not-found"
    settings = get_settings()
    old_chain_id = settings.chain_id
    settings.chain_id = 11155111
    try:
        assert client.post(recovery_url, headers=auth(ktok)).status_code == 409
    finally:
        settings.chain_id = old_chain_id

    monkeypatch.setattr(chain, "is_work_issued", lambda _: True)
    assert client.post(recovery_url, headers=auth(ktok)).status_code == 409
    monkeypatch.setattr(chain, "is_work_issued", lambda _: False)
    recovered = client.post(recovery_url, headers=auth(ktok))
    assert recovered.status_code == 200
    assert recovered.json()["status"] == "failed" and recovered.json()["asset"] is None
    assert recovered.json()["transactions"][-1]["status"] == "failed"
    assert client.post(f"/api/curation/dishes/{did}/publish/retry", headers=auth(ktok)).json()["status"] == "approved"


def test_confirmed_local_mint_reconciles_stale_deployment_asset(client, monkeypatch):
    from app.db import SessionLocal
    from app.models import BlockchainAsset, Dish, DishStatus, Transaction
    from app.services import chain
    from app.services.chain import MintVerification

    ctok, ktok = creator(client), curator(client)
    creator_wallet, curator_wallet = hardhat_account(1), hardhat_account(0)
    link_wallet(client, ktok, curator_wallet)
    did = create_ready_dish(client, ctok)
    client.post(f"/api/dishes/{did}/submit", headers=auth(ctok))
    client.post(f"/api/curation/dishes/{did}/start-review", headers=auth(ktok))
    client.post(f"/api/curation/dishes/{did}/approve", headers=auth(ktok), json={})

    contract_address = "0x0000000000000000000000000000000000000001"
    monkeypatch.setattr(chain, "public_config", lambda: {
        "chain_id": 31337,
        "chain_name": "Hardhat Lokal",
        "contract_address": contract_address,
    })
    prepared = client.post(f"/api/curation/dishes/{did}/publish/prepare", headers=auth(ktok)).json()
    tx_hash = "0x" + "ab" * 32
    monkeypatch.setattr(chain, "verify_mint", lambda *args: MintVerification("not_found", "Transaksi belum ditemukan."))
    assert client.post(
        f"/api/curation/dishes/{did}/publish/submit-tx",
        headers=auth(ktok),
        json={"tx_hash": tx_hash},
    ).json()["dish_status"] == "publishing"

    stale_id = create_ready_dish(client, ctok, name="Karya deployment lama")
    stale_hash = "0x" + "cd" * 32
    with SessionLocal() as db:
        stale = db.get(Dish, stale_id)
        stale.status = DishStatus.published
        stale_tx = Transaction(
            dish_id=stale_id,
            kind="mint",
            status="confirmed",
            tx_hash=stale_hash,
            chain_id=31337,
            to_address=contract_address,
            from_address=curator_wallet.address,
        )
        db.add(stale_tx)
        db.flush()
        db.add(BlockchainAsset(
            dish_id=stale_id,
            chain_id=31337,
            contract_address=contract_address,
            token_id=1,
            token_uri="ipfs://old-local-metadata",
            creator_address=creator_wallet.address,
            curator_address=curator_wallet.address,
            mint_tx_hash=stale_hash,
            block_number=1,
            gas_used=1,
        ))
        db.commit()

    confirmed = MintVerification(
        "confirmed",
        "Terkonfirmasi.",
        block_number=2,
        gas_used=21000,
        from_address=curator_wallet.address,
        token_id=1,
        creator=creator_wallet.address,
        curator=curator_wallet.address,
        token_uri=prepared["mint"]["token_uri"],
        receipt={"status": 1, "blockNumber": 2, "gasUsed": 21000},
    )
    monkeypatch.setattr(chain, "verify_mint", lambda *args: confirmed)
    status = client.get(f"/api/curation/dishes/{did}/publish/status", headers=auth(ktok))
    assert status.status_code == 200 and status.json()["dish_status"] == "published"

    current = client.get(f"/api/curation/dishes/{did}", headers=auth(ktok)).json()
    stale = client.get(f"/api/curation/dishes/{stale_id}", headers=auth(ktok)).json()
    assert current["asset"]["token_id"] == 1 and current["transactions"][-1]["status"] == "confirmed"
    assert stale["status"] == "failed" and stale["asset"] is None
    assert stale["transactions"][-1]["status"] == "failed"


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
