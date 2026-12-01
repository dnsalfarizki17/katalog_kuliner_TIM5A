"""Fixture pengujian backend.

CATATAN: AI Service dan LLM di sini di-mock dan HANYA untuk menguji logika backend. Hasil mock
bertanda service_mode='mock' dan tidak pernah dipakai sebagai hasil evaluasi.
"""
import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="katalog-test-"))
os.environ.update(
    DATABASE_URL=f"sqlite:///{_TMP / 'test.db'}",
    STORAGE_DIR=str(_TMP / "storage"),
    JWT_SECRET="test-secret-not-for-production-0123456789",
    IPFS_PROVIDER="local",
    LLM_PROVIDER="none",
    APP_ENV="development",
    CHAIN_RPC_URL="http://127.0.0.1:8545",
    CHAIN_ID="31337",
    REQUIRED_CREATOR_WALLET="",
    REQUIRED_CURATOR_WALLET="",
)
os.environ.pop("CONTRACT_ADDRESS", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.bootstrap import sync_reference_data  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        sync_reference_data(db)
    get_settings().storage_dir.mkdir(parents=True, exist_ok=True)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
