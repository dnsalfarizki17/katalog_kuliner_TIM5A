"""Uji adapter LLM (Anthropic, OpenAI-compatible) terhadap server TIRUAN lokal + struktur 10 skenario + mekanisme runner.
BUKAN uji ke LLM sungguhan: tidak ada kualitas jawaban yang dinilai di sini."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from app.config import get_settings
from app.services import llm

from .fakes import FakeServer, LLMHandler

ROOT = Path(__file__).resolve().parents[2]
KEY = "kunci-TIRUAN-bukan-kredensial"
MSGS = [{"role": "user", "content": "Tulis draf."}]


@pytest.fixture()
def srv():
    s = FakeServer(LLMHandler)
    yield s
    s.close()


def configure(monkeypatch, provider, url, **kw):
    s = get_settings()
    monkeypatch.setattr(s, "llm_provider", provider)
    monkeypatch.setattr(s, "llm_api_key", kw.get("key", KEY))
    monkeypatch.setattr(s, "llm_model", kw.get("model", "model-uji"))
    monkeypatch.setattr(s, "llm_base_url", url if provider == "openai_compatible" else None)
    monkeypatch.setattr(s, "llm_anthropic_url", url)
    monkeypatch.setattr(s, "llm_timeout", 0.4)


def test_anthropic_request_shape_key_only_in_header_and_response_parsing(srv, monkeypatch):
    configure(monkeypatch, "anthropic", srv.url)
    p = llm.get_provider()
    text, model = p.complete("SISTEM", MSGS, 321)
    assert text == "Draf tiruan." and model == "model-uji-TIRUAN"  # hanya blok type=text, di-strip
    r = srv.requests[0]
    body = json.loads(r["body"])
    assert r["path"] == "/v1/messages" and r["headers"]["x-api-key"] == KEY and "anthropic-version" in r["headers"]
    assert body["system"] == "SISTEM" and body["messages"] == MSGS and body["max_tokens"] == 321 and body["model"] == "model-uji"
    assert KEY not in r["body"].decode()  # kunci tidak ikut di isi permintaan


def test_openai_compatible_request_shape_and_trailing_slash(srv, monkeypatch):
    configure(monkeypatch, "openai_compatible", srv.url + "/v1/")
    text, model = llm.get_provider().complete("SISTEM", MSGS, 100)
    assert text == "Draf tiruan OA." and model == "model-uji-TIRUAN"
    r = srv.requests[0]
    body = json.loads(r["body"])
    assert r["path"] == "/v1/chat/completions" and r["headers"]["authorization"] == f"Bearer {KEY}"
    assert body["messages"][0] == {"role": "system", "content": "SISTEM"} and body["messages"][1:] == MSGS


@pytest.mark.parametrize("provider", ["anthropic", "openai_compatible"])
@pytest.mark.parametrize("mode", ["http500", "http401", "badjson", "slow"])
def test_service_failures_raise_llmerror_without_leaking_key(srv, monkeypatch, provider, mode):
    configure(monkeypatch, provider, srv.url)
    srv.state["mode"] = mode
    with pytest.raises(llm.LLMError) as e:
        llm.get_provider().complete("S", MSGS, 50)
    assert KEY not in str(e.value) and "gagal" in str(e.value)


def test_openai_empty_choices_is_llmerror(srv, monkeypatch):
    configure(monkeypatch, "openai_compatible", srv.url)
    srv.state["mode"] = "nochoices"
    with pytest.raises(llm.LLMError):
        llm.get_provider().complete("S", MSGS, 50)


@pytest.mark.parametrize("kw,fragment", [
    (dict(provider="none"), "belum dikonfigurasi"),
    (dict(provider="anthropic", key=""), "LLM_API_KEY"),
    (dict(provider="anthropic", model=""), "LLM_MODEL"),
    (dict(provider="openai_compatible", url=None), "LLM_BASE_URL"),
    (dict(provider="tidak-ada"), "tidak dikenal"),
])
def test_not_configured_variants_make_no_outbound_request(srv, monkeypatch, kw, fragment):
    kw = dict(kw)
    provider = kw.pop("provider")
    url = kw.pop("url", srv.url)
    configure(monkeypatch, provider, srv.url, **kw)
    if url is None:
        monkeypatch.setattr(get_settings(), "llm_base_url", None)
    with pytest.raises(llm.LLMNotConfigured, match=fragment):
        llm.get_provider()
    assert srv.requests == []


def test_ten_scenarios_cover_required_categories():
    data = json.loads((ROOT / "AI" / "evaluation" / "llm_scenarios.json").read_text(encoding="utf-8"))
    sc = data["scenarios"]
    assert len(sc) == 10 and len({s["id"] for s in sc}) == 10
    multi = [s for s in sc if len(s["turns"]) >= 2]
    out_of_ctx = [s for s in sc if s["type"] == "di-luar-konteks"]
    assert len(multi) >= 2 and len(out_of_ctx) >= 2
    types = {s["type"] for s in sc}
    assert {"pemeriksaan-fakta", "pemeriksaan-relevansi", "penolakan-tanpa-dukungan-katalog"} <= types  # fakta, relevansi, penolakan (proposal bagian 4)
    for s in sc:
        assert s["check"] and "human_review" in s and (s.get("expect") or s.get("expect_last")), s["id"]  # S09 deterministik: tanpa tinjauan manusia
    assert all((s.get("expect") or s.get("expect_last")) in ("draft", "refused") for s in sc)


def test_runner_refuses_without_provider_and_dry_run_is_labelled(monkeypatch):
    res_dir = ROOT / "AI" / "evaluation" / "results"
    before = set(res_dir.glob("llm-*"))
    env = {"PATH": "/usr/bin:/bin", "LLM_PROVIDER": "none", "HOME": "/tmp"}
    r = subprocess.run([sys.executable, str(ROOT / "AI" / "scripts" / "run_llm_scenarios.py")], capture_output=True, text=True, env=env, cwd=ROOT)
    assert r.returncode != 0 and "belum dikonfigurasi" in (r.stdout + r.stderr) and set(res_dir.glob("llm-*")) == before  # tidak ada hasil palsu
    r = subprocess.run([sys.executable, str(ROOT / "AI" / "scripts" / "run_llm_scenarios.py"), "--dry-run"], capture_output=True, text=True, env=env, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    new = set(res_dir.glob("llm-*")) - before
    try:
        assert len(new) == 1 and "DRYRUN" in next(iter(new)).name
        raw = json.loads((next(iter(new)) / "raw.json").read_text(encoding="utf-8"))
        assert raw["dry_run"] is True and len(raw["results"]) == 10
        assert "BUKAN evaluasi LLM" in (next(iter(new)) / "REVIEW.md").read_text(encoding="utf-8")
    finally:
        for d in new:
            shutil.rmtree(d, ignore_errors=True)
