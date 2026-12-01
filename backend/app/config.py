"""Konfigurasi backend. Semua rahasia dibaca dari environment variable (lihat .env.example)."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(REPO_ROOT / ".env"), extra="ignore")

    app_env: str = "development"  # development | production
    database_url: str = f"sqlite:///{BACKEND_ROOT / 'katalog.db'}"
    storage_dir: Path = BACKEND_ROOT / "storage"

    @field_validator("storage_dir", mode="after")
    @classmethod
    def _resolve_storage_dir(cls, v: Path) -> Path:
        if not v.is_absolute():
            v_str = str(v).replace("\\", "/")
            if v_str.startswith("./backend") or v_str.startswith("backend"):
                return (REPO_ROOT / v).resolve()
            return (BACKEND_ROOT / v).resolve()
        return v
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Autentikasi
    jwt_secret: str = "dev-only-insecure-secret-change-me"
    jwt_expire_minutes: int = 480

    # Upload
    max_upload_bytes: int = 8 * 1024 * 1024
    max_image_pixels: int = 40_000_000
    allowed_image_formats: str = "JPEG,PNG,WEBP"

    # AI service
    ai_service_url: str = "http://127.0.0.1:8100"
    ai_service_timeout: float = 30.0

    # LLM (provider dapat dikonfigurasi; tanpa API key fitur menampilkan pesan konfigurasi)
    llm_provider: str = "none"  # none | anthropic | openai_compatible
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    llm_base_url: Optional[str] = None  # untuk openai_compatible
    llm_anthropic_url: str = "https://api.anthropic.com"
    llm_timeout: float = 60.0
    llm_max_tokens: int = 700

    # IPFS
    ipfs_provider: str = "local"  # local | kubo | pinata
    ipfs_kubo_api_url: str = "http://127.0.0.1:5001"
    ipfs_pinata_jwt: Optional[str] = None
    ipfs_pinata_api_url: str = "https://api.pinata.cloud"
    ipfs_gateway_url: str = "https://ipfs.io/ipfs/"
    ipfs_timeout: float = 60.0
    public_base_url: str = "http://127.0.0.1:8000"

    # Blockchain (hanya BACA; backend tidak pernah memegang private key)
    chain_rpc_url: str = "http://127.0.0.1:8545"
    chain_id: int = 31337
    chain_name: str = "Hardhat Lokal"
    contract_address: Optional[str] = None
    explorer_tx_url: Optional[str] = None  # mis. https://sepolia.etherscan.io/tx/
    explorer_address_url: Optional[str] = None
    chain_tx_wait_blocks: int = 1
    required_creator_wallet: Optional[str] = None
    required_curator_wallet: Optional[str] = None

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_production and s.jwt_secret.startswith("dev-only"):
        raise RuntimeError("JWT_SECRET harus diatur pada produksi.")
    return s


def load_categories() -> list[dict]:
    data = json.loads((REPO_ROOT / "config" / "categories.json").read_text(encoding="utf-8"))
    return data["categories"]


def categories_provisional() -> bool:
    data = json.loads((REPO_ROOT / "config" / "categories.json").read_text(encoding="utf-8"))
    return bool(data.get("provisional", True))


def load_licenses() -> list[dict]:
    data = json.loads((REPO_ROOT / "config" / "licenses.json").read_text(encoding="utf-8"))
    return data["licenses"]
