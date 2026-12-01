"""Uji perangkat dataset (manifest, audit, split lintas-kelas, laporan). Data = SINTETIS (SMOKE), bukan foto kuliner."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

AI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI))
sys.path.insert(0, str(AI / "scripts"))
from tests.synthetic import make_dataset  # noqa: E402
from tests.test_pipeline import run  # noqa: E402


def audit_errors(root):
    r = run("audit_dataset.py", root, check=False)
    rep = json.loads((root / "audit_report.json").read_text())
    return r.returncode, rep, " | ".join(rep["errors"])


def small(tmp_path):
    make_dataset(tmp_path, groups_per_class=4, per_group=2)
    return pd.read_csv(tmp_path / "manifest.csv")


def test_unknown_license_unsafe_path_and_folder_mismatch(tmp_path):
    m = small(tmp_path)
    m.loc[0, "license"] = "LISENSI-KARANGAN"
    m.loc[1, "filepath"] = "../luar/x.jpg"
    m.loc[2, "label"] = "ayam-cincane" if m.loc[2, "label"] != "ayam-cincane" else "amplang-samarinda"  # folder != label
    m.to_csv(tmp_path / "manifest.csv", index=False)
    code, rep, text = audit_errors(tmp_path)
    assert code == 1
    for expect in ("kode lisensi tidak dikenal", "filepath tidak aman", "tidak sama dengan folder"):
        assert expect in text, text


def test_near_duplicate_with_different_label_is_error(tmp_path):
    m = small(tmp_path)
    a, b = m.loc[0, "filepath"], m.loc[m.index[m.label != m.loc[0, "label"]][0], "filepath"]
    with Image.open(tmp_path / "raw" / a) as im:
        im.save(tmp_path / "raw" / b, quality=90)  # byte berbeda, isi hampir identik, label berbeda
    code, rep, text = audit_errors(tmp_path)
    assert code == 1 and "label BERBEDA" in text, text


def test_manifest_only_mode_needs_no_photos(tmp_path):
    m = small(tmp_path)
    for p in (tmp_path / "raw").rglob("*.jpg"):
        p.unlink()
    r = run("audit_dataset.py", tmp_path, "--manifest-only", check=False)
    rep = json.loads((tmp_path / "audit_report.json").read_text())
    assert rep["manifest_only"] is True and "berkas tidak ada" not in " ".join(rep["errors"])
    assert any("manifest-only" in w for w in rep["warnings"])
    full = run("audit_dataset.py", tmp_path, check=False)  # mode penuh tetap menemukan berkas hilang
    assert full.returncode == 1


def test_header_only_manifest_is_rejected_and_init_creates_structure(tmp_path):
    r = run("init_dataset.py", tmp_path)
    assert (tmp_path / "raw" / "nasi-kuning-samarinda").is_dir() and (tmp_path / "manifest.csv").read_text().startswith("filepath,label,group_id")
    code, rep, text = audit_errors(tmp_path)
    assert code == 1 and "manifest kosong" in text
    (tmp_path / "manifest.csv").write_text("filepath,label,group_id,source,license\nx,y,z,s,CC0-1.0\n")
    run("init_dataset.py", tmp_path)  # tidak menimpa manifest yang sudah berisi
    assert "x,y,z" in (tmp_path / "manifest.csv").read_text()


def test_vectorised_near_duplicate_matches_bruteforce():
    import random

    from audit_dataset import hamming, near_duplicate_pairs
    rng = random.Random(1)
    files = [f"f{i}" for i in range(60)]
    base = rng.getrandbits(64)
    hashes = {f: (base ^ (1 << rng.randrange(64)) if i % 3 == 0 else rng.getrandbits(64)) for i, f in enumerate(files)}
    sha = {f: f for f in files}
    got = {tuple(p) for p in near_duplicate_pairs(files, hashes, sha)}
    want = {(files[i], files[j]) for i in range(60) for j in range(i + 1, 60) if hamming(hashes[files[i]], hashes[files[j]]) <= 5}
    assert got == want and len(want) > 0


@pytest.fixture(scope="module")
def crossclass(tmp_path_factory):
    root = tmp_path_factory.mktemp("cross")
    make_dataset(root, groups_per_class=10, per_group=3)
    m = pd.read_csv(root / "manifest.csv")
    m.loc[m.group_id.str.endswith(("g00", "g01")), "group_id"] = "sesi-lintas-kelas"  # satu sesi memotret 3 hidangan
    m["background"] = "latar-" + m.group_id.str[-3:]
    m.to_csv(root / "manifest.csv", index=False)
    return root


def test_session_spanning_classes_stays_in_one_split_without_leak(crossclass):
    run("make_splits.py", crossclass)
    sp = pd.read_csv(crossclass / "splits.csv")
    assert sp[sp.group_id == "sesi-lintas-kelas"]["split"].nunique() == 1
    assert (sp.groupby("eff_group")["split"].nunique() == 1).all()
    test = sp[sp.split == "test"]
    assert len(test) >= 30 and test.label.value_counts().min() >= 10
    run("make_splits.py", crossclass)  # deterministik
    assert pd.read_csv(crossclass / "splits.csv").equals(sp)


def test_dataset_report_filled_from_real_files_and_marks_unknowns(crossclass):
    run("audit_dataset.py", crossclass, check=False)
    run("make_splits.py", crossclass)
    import subprocess
    r = subprocess.run([sys.executable, str(AI / "scripts" / "dataset_report.py"), "--data-root", str(crossclass), "--models-dir", str(crossclass / "models")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    txt = (crossclass / "DATASET_REPORT.md").read_text()
    assert "TERPENUHI" in txt and "[DIISI KELOMPOK]" in txt and "SINTETIS-SMOKE" in txt
    rep = json.loads((crossclass / "dataset_report.json").read_text())
    assert rep["status"] == "synthetic_smoke" and rep["contains_synthetic_data"] is True
    assert "bukan foto kuliner nyata" in txt
    assert "yang tersebar di >1 split: **0**" in txt
    # manifest diubah setelah split -> laporan memperingatkan
    m = pd.read_csv(crossclass / "manifest.csv")
    m.loc[0, "notes"] = "diubah"
    m.to_csv(crossclass / "manifest.csv", index=False)
    subprocess.run([sys.executable, str(AI / "scripts" / "dataset_report.py"), "--data-root", str(crossclass), "--models-dir", str(crossclass / "models")], check=True)
    assert "tidak konsisten" in (crossclass / "DATASET_REPORT.md").read_text()
