"""Sinkronisasi data referensi (kategori & lisensi) dari config/*.json ke database."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import categories_provisional, load_categories, load_licenses
from .models import Category, License


def sync_reference_data(db: Session) -> None:
    prov = categories_provisional()
    for i, c in enumerate(load_categories()):
        row = db.scalar(select(Category).where(Category.slug == c["slug"]))
        if not row:
            row = Category(slug=c["slug"])
            db.add(row)
        row.name, row.description, row.is_provisional, row.sort_order = c["name"], c.get("description"), prov, i
    for l in load_licenses():
        row = db.scalar(select(License).where(License.code == l["code"]))
        if not row:
            row = License(code=l["code"])
            db.add(row)
        row.name, row.url = l["name"], l.get("url")
    db.commit()
