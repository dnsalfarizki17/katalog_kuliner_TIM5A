"""Skrip utilitas untuk mereset kata sandi akun di database."""
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(backend_dir))

from app.db import SessionLocal
from app.models import User
from app.security import hash_password

def set_password(email: str, new_pass: str):
    email = email.strip().lower()
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            print(f"Error: Akun dengan email '{email}' tidak ditemukan di database.")
            return False
        user.password_hash = hash_password(new_pass)
        db.commit()
        print(f"Sukses: Kata sandi untuk '{email}' berhasil diubah menjadi: '{new_pass}'")
        return True

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Penggunaan: python reset_password.py <email> <password_baru>")
        sys.exit(1)
    set_password(sys.argv[1], sys.argv[2])
