"""Model database. Lihat DATABASE_SCHEMA.md untuk ERD dan aturan validasi."""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, enum.Enum):
    creator = "creator"
    curator = "curator"
    visitor = "visitor"


class DishStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"
    reviewing = "reviewing"
    revision = "revision"
    rejected = "rejected"
    approved = "approved"
    publishing = "publishing"
    published = "published"
    failed = "failed"


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[Role] = mapped_column(Enum(Role, native_enum=False, length=20), default=Role.visitor)
    wallet_address: Mapped[str | None] = mapped_column(String(42), nullable=True, index=True)
    wallet_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    wallet_nonce: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_provisional: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class License(Base):
    __tablename__ = "licenses"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    url: Mapped[str | None] = mapped_column(String(300), nullable=True)


class Contributor(Base):
    """Identitas atribusi publik untuk sebuah karya (nama yang tampil pada galeri & metadata)."""

    __tablename__ = "contributors"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(160))
    role_description: Mapped[str | None] = mapped_column(String(160), nullable=True)  # mis. "fotografer"
    public_consent: Mapped[bool] = mapped_column(Boolean, default=False)  # setuju nama dipublikasikan


class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[int] = mapped_column(primary_key=True)
    work_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # FOOD-001
    name: Mapped[str] = mapped_column(String(200))
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    origin_region: Mapped[str | None] = mapped_column(String(200), nullable=True)
    story: Mapped[str | None] = mapped_column(Text, nullable=True)  # narasi yang disetujui/ditinjau
    story_ai_assisted: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[DishStatus] = mapped_column(Enum(DishStatus, native_enum=False, length=20), default=DishStatus.draft, index=True)
    creator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    contributor_id: Mapped[int | None] = mapped_column(ForeignKey("contributors.id"), nullable=True)
    license_id: Mapped[int | None] = mapped_column(ForeignKey("licenses.id"), nullable=True)
    permission_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    curator_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)  # data contoh, wajib berlabel DEMO
    metadata_cid: Mapped[str | None] = mapped_column(String(120), nullable=True)
    metadata_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    token_uri: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    category = relationship("Category")
    creator = relationship("User", foreign_keys=[creator_id])
    contributor = relationship("Contributor")
    license = relationship("License")
    images = relationship("DishImage", back_populates="dish", cascade="all, delete-orphan", order_by="DishImage.id")
    facts = relationship("Source", back_populates="dish", cascade="all, delete-orphan", order_by="Source.id")
    fact_items = relationship("DishFact", back_populates="dish", cascade="all, delete-orphan", order_by="DishFact.id")
    predictions = relationship("AIPrediction", back_populates="dish", cascade="all, delete-orphan", order_by="AIPrediction.id")
    stories = relationship("AIGeneratedStory", back_populates="dish", cascade="all, delete-orphan", order_by="AIGeneratedStory.id")
    reviews = relationship("Review", back_populates="dish", cascade="all, delete-orphan", order_by="Review.id")
    asset = relationship("BlockchainAsset", back_populates="dish", uselist=False, cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="dish", cascade="all, delete-orphan", order_by="Transaction.id")


class Source(Base):
    """Sumber informasi (rujukan) sebuah karya."""

    __tablename__ = "sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), index=True)
    citation: Mapped[str] = mapped_column(Text)  # judul/narasumber/wawancara/buku
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_type: Mapped[str | None] = mapped_column(String(40), nullable=True)  # buku|web|wawancara|pengalaman-langsung
    dish = relationship("Dish", back_populates="facts")


class DishFact(Base):
    """Fakta katalog (bahan/ciri khas/dll) yang harus merujuk pada sumber. Dipakai sebagai konteks LLM."""

    __tablename__ = "dish_facts"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(30))  # bahan | ciri-khas | asal-usul | penyajian | lainnya
    text: Mapped[str] = mapped_column(Text)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    dish = relationship("Dish", back_populates="fact_items")
    source = relationship("Source")


class DishImage(Base):
    __tablename__ = "dish_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(200))  # nama tersimpan (di storage/images)
    original_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mime: Mapped[str] = mapped_column(String(40))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    cid: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    dish = relationship("Dish", back_populates="images")


class AIPrediction(Base):
    __tablename__ = "ai_predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), index=True)
    image_id: Mapped[int | None] = mapped_column(ForeignKey("dish_images.id", ondelete="SET NULL"), nullable=True)
    model_kind: Mapped[str] = mapped_column(String(20))  # gemini | legacy cnn | legacy svm
    model_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    predicted_slug: Mapped[str | None] = mapped_column(String(60), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    probabilities: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    preprocess_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    inference_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    service_mode: Mapped[str] = mapped_column(String(20), default="real")  # real | mock
    corrected_category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    corrected_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    dish = relationship("Dish", back_populates="predictions")


class AIGeneratedStory(Base):
    """Riwayat versi narasi hasil LLM, lengkap dengan prompt, konteks, dan versi model."""

    __tablename__ = "ai_generated_stories"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    instruction: Mapped[str | None] = mapped_column(Text, nullable=True)  # arahan pengguna (multi-turn)
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | accepted | discarded
    provider: Mapped[str] = mapped_column(String(40))
    model_name: Mapped[str] = mapped_column(String(120))
    system_prompt: Mapped[str] = mapped_column(Text)
    user_prompt: Mapped[str] = mapped_column(Text)
    context_json: Mapped[dict] = mapped_column(JSON)
    params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    dish = relationship("Dish", back_populates="stories")
    __table_args__ = (UniqueConstraint("dish_id", "version", name="uq_story_dish_version"),)


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(30))  # start_review|approve|reject|request_revision|correct_category|comment
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    dish = relationship("Dish", back_populates="reviews")
    reviewer = relationship("User")


class BlockchainAsset(Base):
    """Bukti penerbitan ERC-721. Hanya dibuat setelah transaksi mint terkonfirmasi on-chain."""

    __tablename__ = "blockchain_assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), unique=True)
    chain_id: Mapped[int] = mapped_column(Integer)
    contract_address: Mapped[str] = mapped_column(String(42))
    token_id: Mapped[int] = mapped_column(Integer)
    token_uri: Mapped[str] = mapped_column(String(512))
    creator_address: Mapped[str] = mapped_column(String(42))
    curator_address: Mapped[str] = mapped_column(String(42))
    mint_tx_hash: Mapped[str] = mapped_column(String(66), unique=True)
    block_number: Mapped[int] = mapped_column(Integer)
    gas_used: Mapped[int] = mapped_column(Integer)
    image_cid: Mapped[str | None] = mapped_column(String(120), nullable=True)
    metadata_cid: Mapped[str | None] = mapped_column(String(120), nullable=True)
    minted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    dish = relationship("Dish", back_populates="asset")
    __table_args__ = (UniqueConstraint("chain_id", "contract_address", "token_id", name="uq_asset_token"),)


class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20), default="mint")
    # prepared -> pending -> confirmed | reverted | wrong_network | rejected | failed
    status: Mapped[str] = mapped_column(String(20), default="prepared")
    tx_hash: Mapped[str | None] = mapped_column(String(66), nullable=True, index=True)
    chain_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    from_address: Mapped[str | None] = mapped_column(String(42), nullable=True)
    to_address: Mapped[str | None] = mapped_column(String(42), nullable=True)
    block_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gas_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    receipt_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    dish = relationship("Dish", back_populates="transactions")
