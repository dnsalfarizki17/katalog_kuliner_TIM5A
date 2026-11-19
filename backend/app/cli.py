"""Perintah administrasi.

  python -m app.cli create-curator --email k@contoh.id --name "Nama" --password '...'
  python -m app.cli seed-demo          # data CONTOH berlabel DEMO (bukan data nyata)
"""
from __future__ import annotations

import argparse
import getpass
import sys

from sqlalchemy import select

from .bootstrap import sync_reference_data
from .config import get_settings
from .db import SessionLocal
from .models import Role, User
from .security import hash_password


def create_curator(email: str, name: str, password: str | None):
    password = password or getpass.getpass("Kata sandi kurator: ")
    if len(password) < 8:
        sys.exit("Kata sandi minimal 8 karakter.")
    with SessionLocal() as db:
        sync_reference_data(db)
        u = db.scalar(select(User).where(User.email == email.lower()))
        if u:
            u.role = Role.curator
            print(f"Peran {email} diubah menjadi curator.")
        else:
            db.add(User(email=email.lower(), password_hash=hash_password(password), display_name=name, role=Role.curator))
            print(f"Kurator {email} dibuat.")
        db.commit()


def main():
    p = argparse.ArgumentParser(prog="app.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create-curator")
    c.add_argument("--email", required=True)
    c.add_argument("--name", required=True)
    c.add_argument("--password")
    sub.add_parser("seed-demo")
    a = p.parse_args()
    if a.cmd == "create-curator":
        create_curator(a.email, a.name, a.password)
    elif a.cmd == "seed-demo":
        if get_settings().is_production:
            sys.exit("seed-demo ditolak pada APP_ENV=production.")
        from .seed_demo import run

        run()


if __name__ == "__main__":
    main()
