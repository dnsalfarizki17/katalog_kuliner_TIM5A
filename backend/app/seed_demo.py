"""Seed data DEMO. SEMUA entri berlabel [DEMO]; gambar adalah placeholder generatif, BUKAN foto kuliner.

Tidak ada klaim kuliner nyata. Entri berstatus 'approved' (terkurasi), BUKAN 'published':
tidak ada token/CID/transaksi palsu. Akun demo hanya untuk pengembangan lokal.
"""
from __future__ import annotations

import hashlib
import io
import uuid

from PIL import Image, ImageDraw
from sqlalchemy import select

from .bootstrap import sync_reference_data
from .config import get_settings
from .db import SessionLocal
from .models import Category, Contributor, Dish, DishFact, DishImage, DishStatus, License, Role, Source, User
from .security import hash_password

DEMO_PASSWORD = "demo-password-123"  # hanya akun DEMO lokal
PALETTES = [((233, 196, 106), (231, 111, 81)), ((42, 157, 143), (38, 70, 83)), ((244, 162, 97), (155, 34, 38)),
            ((168, 218, 220), (69, 123, 157)), ((224, 187, 228), (149, 125, 173)), ((199, 220, 160), (96, 108, 56))]


def _placeholder(i: int, size=(960, 720)) -> bytes:
    a, b = PALETTES[i % len(PALETTES)]
    im = Image.new("RGB", size)
    px = im.load()
    for y in range(size[1]):
        t = y / size[1]
        for x in range(size[0]):
            s = x / size[0]
            m = (t + s) / 2
            px[x, y] = tuple(int(a[k] * (1 - m) + b[k] * m) for k in range(3))
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, size[0] - 40, size[1] - 40], outline=(255, 255, 255), width=4)
    d.text((70, 70), f"DEMO - gambar contoh #{i + 1}", fill=(255, 255, 255))
    d.text((70, 100), "Bukan foto kuliner sungguhan", fill=(255, 255, 255))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return buf.getvalue()


def run():
    s = get_settings()
    (s.storage_dir / "images").mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        sync_reference_data(db)
        if db.scalar(select(Dish).where(Dish.is_demo.is_(True))):
            print("Data DEMO sudah ada; tidak ditambahkan lagi.")
            return
        creator = db.scalar(select(User).where(User.email == "kreator.demo@example.test"))
        if not creator:
            creator = User(email="kreator.demo@example.test", password_hash=hash_password(DEMO_PASSWORD), display_name="Kreator DEMO", role=Role.creator)
            db.add(creator)
        if not db.scalar(select(User).where(User.email == "kurator.demo@example.test")):
            db.add(User(email="kurator.demo@example.test", password_hash=hash_password(DEMO_PASSWORD), display_name="Kurator DEMO", role=Role.curator))
        db.flush()
        cats = db.scalars(select(Category).order_by(Category.sort_order)).all()
        lic = db.scalar(select(License).where(License.code == "CC-BY-4.0"))
        for i in range(6):
            cat = cats[i % len(cats)]
            contrib = Contributor(user_id=creator.id, name="Kontributor DEMO", role_description="data contoh", public_consent=True)
            d = Dish(work_id=f"TMP-{uuid.uuid4().hex[:10]}", name=f"[DEMO] Hidangan Contoh {i + 1}", category_id=cat.id, origin_region="Daerah contoh (DEMO)",
                     story="[DEMO] Teks contoh untuk menguji tampilan galeri. Isi ini bukan informasi kuliner nyata.", status=DishStatus.approved,
                     creator_id=creator.id, license_id=lic.id, permission_note="Data contoh DEMO.", is_demo=True, contributor=contrib)
            db.add(d)
            db.flush()
            d.work_id = f"DEMO-{d.id:03d}"
            src = Source(citation="[DEMO] Sumber contoh (tidak nyata)", source_type="demo")
            d.facts.append(src)
            db.flush()
            d.fact_items.append(DishFact(kind="ciri-khas", text="[DEMO] Ciri khas contoh.", source_id=src.id))
            d.fact_items.append(DishFact(kind="bahan", text="[DEMO] Bahan contoh.", source_id=src.id))
            data = _placeholder(i)
            fname = f"demo-{i + 1}-{uuid.uuid4().hex[:6]}.jpg"
            (s.storage_dir / "images" / fname).write_bytes(data)
            d.images.append(DishImage(filename=fname, original_name=fname, mime="image/jpeg", width=960, height=720, size_bytes=len(data),
                                      sha256=hashlib.sha256(data).hexdigest(), is_primary=True, is_demo=True))
        db.commit()
        print("Data DEMO ditambahkan: 6 entri 'approved' berlabel DEMO.")
        print(f"Akun demo: kreator.demo@example.test / kurator.demo@example.test, kata sandi: {DEMO_PASSWORD}")
