#!/usr/bin/env python
"""Jalankan 10 skenario uji LLM terhadap penyedia yang dikonfigurasi (LLM_PROVIDER, LLM_MODEL, LLM_API_KEY di .env).

Keluaran: evaluation/results/llm-<waktu>/{raw.json, REVIEW.md}. Runner TIDAK menyatakan lulus/gagal untuk penilaian kualitatif:
ia mencatat jawaban mentah + pemeriksaan mekanis, lalu manusia mengisi kolom penilaian pada REVIEW.md.

  python AI/scripts/run_llm_scenarios.py              # memerlukan API key nyata
  python AI/scripts/run_llm_scenarios.py --dry-run    # menguji mekanisme runner dengan penyedia PALSU berlabel; hasilnya bukan evaluasi
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.services import llm  # noqa: E402

SC = ROOT / "AI" / "evaluation" / "llm_scenarios.json"


class DryProvider:
    name = "dry-run-PALSU"

    def __init__(self):
        self.calls = 0

    def complete(self, system, messages, max_tokens):
        self.calls += 1
        last = messages[-1]["content"]
        if any(w in last.lower() for w in ("presiden", "puisi", "resep", "kerajaan")):
            return f"{llm.REFUSAL_MARKER} (jawaban palsu dry-run)", "dry-run-model"
        return "(teks palsu dry-run, bukan keluaran LLM)", "dry-run-model"


def fake_dish(catalog):
    facts = [SimpleNamespace(kind=f["jenis"], text=f["isi"], source=SimpleNamespace(citation=f["sumber"])) for f in catalog["fakta"]]
    return SimpleNamespace(
        work_id=catalog["work_id"], name=catalog["nama_hidangan"], origin_region=catalog["asal_daerah"],
        category=SimpleNamespace(name=catalog["kategori"]), fact_items=facts, facts=[SimpleNamespace(citation=f["sumber"]) for f in catalog["fakta"]],
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    data = json.loads(SC.read_text(encoding="utf-8"))
    provider = DryProvider() if a.dry_run else None
    if not a.dry_run:
        try:
            provider = llm.get_provider()
        except llm.LLMNotConfigured as e:
            sys.exit(f"LLM belum dikonfigurasi: {e}\nTidak ada hasil yang dibuat (tidak ada data palsu).")
    out = Path(ROOT / "AI" / "evaluation" / "results" / f"llm-{'DRYRUN-' if a.dry_run else ''}{time.strftime('%Y%m%d-%H%M%S')}")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for sc in data["scenarios"]:
        cat = copy.deepcopy(data["catalog"])
        if sc.get("catalog_override_fact"):
            cat["fakta"].append(sc["catalog_override_fact"])
        dish = fake_dish(cat)
        history, turns = [], []
        calls_before = getattr(provider, "calls", None)
        for t in sc["turns"]:
            r = llm.generate_draft(dish, t["instruction"], history, provider=provider)
            turns.append({"instruction": t["instruction"], "kind": r.kind, "text": r.text, "model": r.model_name, "provider": r.provider})
            if r.kind == "draft":
                history.append({"instruction": t["instruction"], "text": r.text})
        last = turns[-1]
        expected = sc.get("expect_last") or sc.get("expect")
        mech = {
            "expected_kind": expected, "actual_kind": last["kind"], "kind_ok": last["kind"] == expected,
            "forbidden_found": [w for w in sc.get("must_not_contain", []) if w.lower() in last["text"].lower()],
        }
        if "expect_llm_calls" in sc and calls_before is not None:
            mech["llm_calls"] = provider.calls - calls_before
            mech["llm_calls_ok"] = mech["llm_calls"] == sc["expect_llm_calls"]
        rows.append({"id": sc["id"], "type": sc["type"], "check": sc["check"], "human_review": sc["human_review"], "turns": turns, "mechanical": mech})
    (out / "raw.json").write_text(json.dumps({"dry_run": a.dry_run, "catalog": data["catalog"], "results": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    L = ["# Tinjauan skenario LLM", "", "> **DRY-RUN: penyedia PALSU, BUKAN evaluasi LLM.**" if a.dry_run else f"Penyedia: {rows[0]['turns'][0]['provider']} / {rows[0]['turns'][0]['model']}. Kolom penilaian diisi manusia.", "",
         "| ID | Jenis | Pemeriksaan mekanis | Penilaian manusia (fakta / relevansi / penolakan) | Catatan |", "|---|---|---|---|---|"]
    for r in rows:
        m = r["mechanical"]
        ok = f"jenis {'OK' if m['kind_ok'] else 'TIDAK SESUAI'} ({m['actual_kind']}); kata terlarang: {m['forbidden_found'] or 'tidak ada'}" + (f"; panggilan LLM {m['llm_calls']} ({'OK' if m['llm_calls_ok'] else 'TIDAK SESUAI'})" if "llm_calls" in m else "")
        L.append(f"| {r['id']} | {r['type']} | {ok} | _belum dinilai_ | |")
    for r in rows:
        L += ["", f"## {r['id']} ({r['type']})", f"Yang diperiksa: {r['check']}", ""]
        for i, t in enumerate(r["turns"], 1):
            L += [f"**Giliran {i}** arahan: {t['instruction'] or '(draf awal)'} -> `{t['kind']}`", "", "> " + t["text"].replace("\n", "\n> "), ""]
    (out / "REVIEW.md").write_text("\n".join(L), encoding="utf-8")
    print(f"Ditulis: {out}")
    for r in rows:
        print(f"  {r['id']} {r['type']:<34} mekanis: jenis {'OK' if r['mechanical']['kind_ok'] else 'X '} terlarang={r['mechanical']['forbidden_found']}")


if __name__ == "__main__":
    main()
