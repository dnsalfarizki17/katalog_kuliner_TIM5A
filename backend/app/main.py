from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .bootstrap import sync_reference_data
from .config import get_settings
from .db import SessionLocal
from .routers import auth, curation, dishes, public, publish


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    (s.storage_dir / "images").mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        sync_reference_data(db)
    yield


app = FastAPI(title="Katalog Pengetahuan Kuliner Lokal Terpadu", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
for r in (auth.router, public.router, dishes.router, curation.router, publish.router):
    app.include_router(r)
