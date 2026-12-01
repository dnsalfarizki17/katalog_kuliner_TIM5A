from __future__ import annotations

from datetime import datetime
from typing import Optional

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .config import get_settings

ETH_ADDR_LEN = 42


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth ----------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=120)
    role: str = Field(default="creator", pattern="^(creator|visitor)$")  # kurator TIDAK dapat mendaftar sendiri


class LoginIn(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        domain = value.rsplit("@", 1)[-1].lower()
        allow_test_domain = domain.endswith(".test") and not get_settings().is_production
        try:
            return validate_email(
                value,
                check_deliverability=False,
                test_environment=allow_test_domain,
            ).normalized
        except EmailNotValidError as exc:
            raise ValueError(str(exc)) from exc


class UserOut(ORM):
    id: int
    email: str
    display_name: str
    role: str
    wallet_address: Optional[str] = None
    wallet_verified: bool = False


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class WalletVerifyIn(BaseModel):
    address: str
    signature: str


# ---------- dish ----------
class SourceIn(BaseModel):
    citation: str = Field(min_length=3, max_length=2000)
    url: Optional[str] = Field(default=None, max_length=500)
    source_type: Optional[str] = Field(default=None, max_length=40)

    @field_validator("url")
    @classmethod
    def _url(cls, v):
        if v and not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("URL sumber harus diawali http:// atau https://")
        return v


class FactIn(BaseModel):
    kind: str = Field(pattern="^(bahan|ciri-khas|asal-usul|penyajian|lainnya)$")
    text: str = Field(min_length=3, max_length=1000)
    source_index: Optional[int] = Field(default=None, ge=0)  # indeks pada daftar sources


class DishIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    origin_region: Optional[str] = Field(default=None, max_length=200)
    category_slug: Optional[str] = None
    story: Optional[str] = Field(default=None, max_length=6000)
    license_code: Optional[str] = None
    permission_note: Optional[str] = Field(default=None, max_length=2000)
    contributor_name: Optional[str] = Field(default=None, max_length=160)
    contributor_role: Optional[str] = Field(default=None, max_length=160)
    public_consent: bool = False
    sources: list[SourceIn] = []
    facts: list[FactIn] = []


class CategoryOut(ORM):
    id: int
    slug: str
    name: str
    description: Optional[str] = None
    is_provisional: bool


class ReviewIn(BaseModel):
    note: Optional[str] = Field(default=None, max_length=2000)


class CorrectCategoryIn(BaseModel):
    category_slug: str
    prediction_id: Optional[int] = None


class StoryGenerateIn(BaseModel):
    instruction: Optional[str] = Field(default=None, max_length=500)


class StoryAcceptIn(BaseModel):
    story_id: Optional[int] = None
    text: Optional[str] = Field(default=None, max_length=6000)  # hasil edit manusia


class TxSubmitIn(BaseModel):
    tx_hash: str = Field(pattern="^0x[0-9a-fA-F]{64}$")


class TxAbortIn(BaseModel):
    reason: str = Field(default="user_rejected", max_length=40)
    detail: Optional[str] = Field(default=None, max_length=500)
