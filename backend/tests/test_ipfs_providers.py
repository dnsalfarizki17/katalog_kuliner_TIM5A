"""Uji adapter IPFS terhadap server TIRUAN lokal (lihat tests/fakes.py): upload foto, upload metadata, pemeriksaan CID,
retrieval, pinning, dan kegagalan layanan. BUKAN uji ke Kubo/Pinata sungguhan."""
import hashlib

import pytest

from app.config import get_settings
from app.services import ipfs

from .fakes import FakeServer, KuboHandler, PinataHandler

PHOTO = b"\xff\xd8\xff\xe0" + b"foto-uji-bukan-foto-kuliner" * 50
META = b'{"schema":"katalog-kuliner/metadata/v1","name":"Hidangan Uji"}'
EMPTY_RAW_CID = "bafkreihdwdcefgh4dqkjv67uzcmw7ojee6xedzdetojuzjevtenxquvyku"  # CIDv1 raw sha2-256 dari berkas kosong (vektor publik)


@pytest.fixture()
def kubo(monkeypatch):
    srv = FakeServer(KuboHandler)
    s = get_settings()
    monkeypatch.setattr(s, "ipfs_provider", "kubo")
    monkeypatch.setattr(s, "ipfs_kubo_api_url", srv.url)
    monkeypatch.setattr(s, "ipfs_gateway_url", srv.url + "/ipfs/")
    monkeypatch.setattr(s, "ipfs_timeout", 0.4)
    yield srv
    srv.close()


@pytest.fixture()
def pinata(monkeypatch):
    srv = FakeServer(PinataHandler)
    s = get_settings()
    monkeypatch.setattr(s, "ipfs_provider", "pinata")
    monkeypatch.setattr(s, "ipfs_pinata_api_url", srv.url)
    monkeypatch.setattr(s, "ipfs_pinata_jwt", PinataHandler.JWT)
    monkeypatch.setattr(s, "ipfs_gateway_url", srv.url + "/ipfs/")
    monkeypatch.setattr(s, "ipfs_timeout", 0.4)
    yield srv
    srv.close()


def test_cid_computation_matches_public_vector_and_content_changes_cid():
    assert ipfs.cid_v1_raw(b"") == EMPTY_RAW_CID
    assert ipfs.cid_v1_raw(PHOTO) != ipfs.cid_v1_raw(PHOTO + b"x")
    assert ipfs.is_valid_cid(EMPTY_RAW_CID) and ipfs.is_valid_cid("Qm" + "a" * 44)
    for bad in ("", None, "../etc/passwd", "http://evil/x", "bafy/../x", "not-a-cid", "b" + "A" * 52, EMPTY_RAW_CID + "/x"):
        assert not ipfs.is_valid_cid(bad), bad


def test_local_provider_pin_and_retrieve_and_no_network():
    r = ipfs.pin_bytes(PHOTO, "a.jpg")
    assert r.provider == "local" and r.publicly_pinned is False and r.cid == ipfs.cid_v1_raw(PHOTO)
    assert ipfs.fetch_bytes(r.cid) == PHOTO and ipfs.check_pinned(r.cid) is False
    with pytest.raises(ipfs.IPFSUnavailable):
        ipfs.fetch_bytes("bafkreiaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")  # bentuk valid tapi tidak ada
    with pytest.raises(ipfs.IPFSUnavailable):
        ipfs.fetch_bytes("../../etc/passwd")


def test_kubo_upload_photo_and_metadata_retrieve_and_pin_status(kubo):
    img = ipfs.pin_bytes(PHOTO, "foto.jpg")
    meta = ipfs.pin_bytes(META, "FOOD-001.json")
    assert img.cid == ipfs.cid_v1_raw(PHOTO) and meta.cid == ipfs.cid_v1_raw(META) and img.cid != meta.cid
    assert img.provider == "kubo" and img.publicly_pinned is True and img.sha256 == hashlib.sha256(PHOTO).hexdigest()
    add = [r for r in kubo.requests if r["path"] == "/api/v0/add"]
    assert len(add) == 2 and add[0]["query"]["pin"] == ["true"] and add[0]["query"]["cid-version"] == ["1"]
    assert PHOTO in add[0]["body"] and b"authorization" not in add[0]["headers"]  # Kubo lokal: tanpa kredensial
    assert ipfs.fetch_bytes(img.cid) == PHOTO and hashlib.sha256(ipfs.fetch_bytes(meta.cid)).hexdigest() == meta.sha256
    assert ipfs.check_pinned(img.cid) is True
    assert ipfs.check_pinned(ipfs.cid_v1_raw(b"tidak pernah di-upload")) is False  # 500 "not pinned" => False, bukan error layanan
    kubo.state["pinned"].discard(img.cid)
    assert ipfs.check_pinned(img.cid) is False


@pytest.mark.parametrize("mode,fragment", [("http500", "HTTPStatusError"), ("badjson", "JSONDecodeError"), ("nohash", "KeyError"), ("slow", "Timeout")])
def test_kubo_failures_become_ipfs_unavailable(kubo, mode, fragment):
    kubo.state["mode"] = mode
    with pytest.raises(ipfs.IPFSUnavailable) as e:
        ipfs.pin_bytes(PHOTO, "x.jpg")
    assert fragment in str(e.value)


def test_kubo_invalid_cid_in_response_rejected(kubo):
    kubo.state["mode"] = "badcid"
    with pytest.raises(ipfs.IPFSUnavailable, match="tidak valid"):
        ipfs.pin_bytes(PHOTO, "x.jpg")


def test_kubo_service_down_and_gateway_missing(kubo, monkeypatch):
    cid = ipfs.cid_v1_raw(b"belum ada")
    with pytest.raises(ipfs.IPFSUnavailable, match="tidak dapat diakses"):
        ipfs.fetch_bytes(cid)  # gateway 404 => CID tidak terjangkau
    kubo.close()
    with pytest.raises(ipfs.IPFSUnavailable):
        ipfs.pin_bytes(PHOTO, "x.jpg")  # layanan mati
    with pytest.raises(ipfs.IPFSUnavailable):
        ipfs.check_pinned(cid)  # status pin tidak diketahui != "tidak dipin"


def test_pinata_credentials_only_in_authorization_header_to_configured_url(pinata):
    r = ipfs.pin_bytes(PHOTO, "foto.jpg")
    assert r.provider == "pinata" and r.cid == ipfs.cid_v1_raw(PHOTO) and r.publicly_pinned is True
    req = pinata.requests[0]
    assert req["path"] == "/pinning/pinFileToIPFS" and req["headers"]["authorization"] == f"Bearer {PinataHandler.JWT}"
    assert PinataHandler.JWT.encode() not in req["body"]  # JWT tidak ikut terkirim sebagai isi berkas/form
    assert ipfs.check_pinned(r.cid) is True and ipfs.check_pinned(ipfs.cid_v1_raw(b"lain")) is False
    assert ipfs.fetch_bytes(r.cid) == PHOTO


def test_pinata_without_jwt_makes_no_request_and_bad_jwt_fails(pinata, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "ipfs_pinata_jwt", None)
    with pytest.raises(ipfs.IPFSUnavailable, match="IPFS_PINATA_JWT"):
        ipfs.pin_bytes(PHOTO, "x.jpg")
    assert pinata.requests == []  # tidak ada permintaan keluar tanpa konfigurasi
    monkeypatch.setattr(s, "ipfs_pinata_jwt", "jwt-salah")
    with pytest.raises(ipfs.IPFSUnavailable, match="HTTPStatusError") as e:
        ipfs.pin_bytes(PHOTO, "x.jpg")
    assert "jwt-salah" not in str(e.value)  # kredensial tidak muncul pada pesan galat


def test_pinata_server_error_is_unavailable(pinata):
    pinata.state["mode"] = "http500"
    with pytest.raises(ipfs.IPFSUnavailable):
        ipfs.pin_bytes(PHOTO, "x.jpg")


def test_unknown_provider_rejected(monkeypatch):
    monkeypatch.setattr(get_settings(), "ipfs_provider", "tidak-ada")
    with pytest.raises(ipfs.IPFSUnavailable, match="tidak dikenal"):
        ipfs.pin_bytes(PHOTO, "x")
