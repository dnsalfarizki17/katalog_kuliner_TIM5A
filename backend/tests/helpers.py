import io

from eth_account import Account
from eth_account.messages import encode_defunct
from PIL import Image

Account.enable_unaudited_hdwallet_features()
# Mnemonic Hardhat bawaan (publik, hanya untuk jaringan lokal). BUKAN rahasia dan bukan kunci nyata.
HARDHAT_MNEMONIC = "test test test test test test test test test test test junk"


def hardhat_account(index: int):
    return Account.from_mnemonic(HARDHAT_MNEMONIC, account_path=f"m/44'/60'/0'/0/{index}")


def jpeg_bytes(color=(200, 120, 60), size=(320, 240), exif=False) -> bytes:
    im = Image.new("RGB", size, color)
    buf = io.BytesIO()
    if exif:
        ex = Image.Exif()
        ex[271] = "KameraUji"  # Make
        ex[306] = "2026:01:01 10:00:00"
        im.save(buf, "JPEG", exif=ex)
    else:
        im.save(buf, "JPEG")
    return buf.getvalue()


def register(client, email, role="creator", name="Pengguna Uji", password="password-uji-1"):
    r = client.post("/api/auth/register", json={"email": email, "password": password, "display_name": name, "role": role})
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


def make_curator(email="kurator@uji.id", password="password-uji-1"):
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import Role, User
    from app.security import hash_password

    with SessionLocal() as db:
        db.add(User(email=email.lower(), password_hash=hash_password(password), display_name="Kurator Uji", role=Role.curator))
        db.commit()


def login(client, email, password="password-uji-1"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def link_wallet(client, token, account):
    ch = client.post("/api/auth/wallet/challenge", headers=auth(token))
    assert ch.status_code == 200, ch.text
    sig = account.sign_message(encode_defunct(text=ch.json()["message"])).signature.hex()
    r = client.post("/api/auth/wallet/verify", headers=auth(token), json={"address": account.address, "signature": sig})
    assert r.status_code == 200, r.text
    return r.json()


def dish_payload(**over):
    p = {
        "name": "Hidangan Uji",
        "origin_region": "Daerah Uji",
        "category_slug": "nasi-kuning-samarinda",
        "story": "Cerita uji yang ditulis manusia.",
        "license_code": "CC-BY-4.0",
        "contributor_name": "Kontributor Uji",
        "contributor_role": "fotografer",
        "public_consent": True,
        "sources": [{"citation": "Wawancara uji dengan narasumber A", "source_type": "wawancara"}],
        "facts": [
            {"kind": "bahan", "text": "Fakta uji pertama.", "source_index": 0},
            {"kind": "ciri-khas", "text": "Fakta uji kedua.", "source_index": 0},
        ],
    }
    p.update(over)
    return p


def create_ready_dish(client, ctok, with_image=True, **over):
    r = client.post("/api/dishes", headers=auth(ctok), json=dish_payload(**over))
    assert r.status_code == 201, r.text
    did = r.json()["id"]
    if with_image:
        u = client.post(f"/api/dishes/{did}/images", headers=auth(ctok), files={"file": ("a.jpg", jpeg_bytes(), "image/jpeg")})
        assert u.status_code == 201, u.text
    return did
