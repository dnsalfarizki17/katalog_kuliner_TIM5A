"""Uji pipeline AI memakai data SINTETIS (SMOKE). Angka metrik di sini BUKAN hasil evaluasi proyek."""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

AI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI))
from tests.synthetic import make_dataset  # noqa: E402


def run(script, root, *extra, check=True):
    cmd = [sys.executable, str(AI / "scripts" / script), "--data-root", str(root), "--models-dir", str(root / "models"), "--eval-dir", str(root / "eval"), *extra]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check:
        assert r.returncode == 0, r.stdout + r.stderr
    return r


@pytest.fixture(scope="module")
def ds(tmp_path_factory):
    root = tmp_path_factory.mktemp("smoke")
    make_dataset(root, groups_per_class=10, per_group=3)
    return root


@pytest.fixture(scope="module")
def trained(ds):
    """Latih model kecil pada data sintetis bila belum ada, agar tes yang membutuhkannya dapat dijalankan sendiri."""
    if not ((ds / "models" / "cnn.pt").exists() and (ds / "models" / "svm.joblib").exists()):
        run("make_splits.py", ds)
        run("train_svm.py", ds)
        run("train_cnn.py", ds, "--arch", "small_cnn", "--mode", "scratch", "--epochs", "2", "--patience", "2")
    return ds


def test_audit_catches_problems(tmp_path):
    make_dataset(tmp_path, groups_per_class=4, per_group=2)
    m = pd.read_csv(tmp_path / "manifest.csv")
    (tmp_path / "raw" / m.loc[0, "filepath"]).unlink()  # berkas hilang
    m.loc[1, "label"] = "kategori-99"  # label tidak dikenal
    m.loc[2, "group_id"] = ""  # grup kosong
    (tmp_path / "raw" / m.loc[3, "filepath"]).write_bytes(b"bukan gambar")  # rusak
    m.to_csv(tmp_path / "manifest.csv", index=False)
    r = run("audit_dataset.py", tmp_path, check=False)
    rep = json.loads((tmp_path / "audit_report.json").read_text())
    assert r.returncode == 1 and not rep["ok"]
    text = " | ".join(rep["errors"])
    for expect in ("berkas tidak ada", "label di luar kategori", "group_id' kosong", "berkas rusak"):
        assert expect in text, text


def test_audit_flags_exact_duplicate_with_conflicting_labels(tmp_path):
    make_dataset(tmp_path, groups_per_class=4, per_group=2)
    m = pd.read_csv(tmp_path / "manifest.csv")
    a, b = m.loc[0, "filepath"], m.loc[10, "filepath"]  # kelas berbeda
    (tmp_path / "raw" / b).write_bytes((tmp_path / "raw" / a).read_bytes())
    run("audit_dataset.py", tmp_path, check=False)
    rep = json.loads((tmp_path / "audit_report.json").read_text())
    assert any("duplikat persis dengan label berbeda" in e for e in rep["errors"])


def test_split_group_leakage_free_min_test_and_deterministic(ds):
    run("audit_dataset.py", ds)
    run("make_splits.py", ds, "--seed", "7")
    df = pd.read_csv(ds / "splits.csv")
    assert (df.groupby("eff_group")["split"].nunique() == 1).all()  # tidak ada grup lintas split
    assert (df.groupby("group_id")["split"].nunique() == 1).all()
    test = df[df.split == "test"]
    assert len(test) >= 30 and test.groupby("label").size().min() >= 10
    assert set(df.split) == {"train", "val", "test"} and df[df.split == "train"].groupby("label").size().min() > 0
    first = (ds / "splits.csv").read_bytes()
    run("make_splits.py", ds, "--seed", "7")
    assert (ds / "splits.csv").read_bytes() == first  # reproduksibel
    pp = json.loads((ds / "models" / "preprocess.json").read_text())
    assert pp["computed_from"] == "train split only" and pp["n_train_images"] == int((df.split == "train").sum())
    run("make_splits.py", ds, "--seed", "42")  # kembalikan split default untuk tes berikutnya


def test_split_fails_loudly_when_test_requirement_impossible(tmp_path):
    make_dataset(tmp_path, groups_per_class=2, per_group=3)  # hanya 2 grup per kelas
    r = run("make_splits.py", tmp_path, check=False)
    assert r.returncode != 0 and ("grup efektif" in r.stdout + r.stderr or "Test set" in r.stdout + r.stderr)
    assert not (tmp_path / "splits.csv").exists()


def test_train_scripts_never_read_test_images(ds):
    run("make_splits.py", ds)
    df = pd.read_csv(ds / "splits.csv")
    backup = {}
    for fp in df[df.split == "test"].filepath:  # hapus berkas test: training HARUS tetap berhasil
        p = ds / "raw" / fp
        backup[p] = p.read_bytes()
        p.unlink()
    try:
        run("train_svm.py", ds)
        run("train_cnn.py", ds, "--arch", "small_cnn", "--mode", "scratch", "--epochs", "3", "--patience", "3", "--batch-size", "16")
    finally:
        for p, b in backup.items():
            p.write_bytes(b)
    assert (ds / "models" / "cnn.pt").exists() and (ds / "models" / "svm.joblib").exists()


def test_frozen_requires_local_pretrained_weights(ds):
    r = run("train_cnn.py", ds, "--arch", "resnet18", "--mode", "frozen", check=False)
    assert r.returncode != 0 and "weights-path" in r.stdout + r.stderr
    r = run("train_cnn.py", ds, "--arch", "small_cnn", "--mode", "frozen", "--weights-path", str(ds / "x.pth"), "--weights-source", "x", check=False)
    assert r.returncode != 0


def test_checkpoint_reload_and_evaluation_outputs(trained):
    ds = trained
    import cnn as cnnlib
    import numpy as np
    from common import normalize
    import torch

    model, meta = cnnlib.load_checkpoint(ds / "models" / "cnn.pt")
    assert meta["classes"] == ["nasi-kuning-samarinda", "ayam-cincane", "amplang-samarinda"] and meta["selection_criterion"].startswith("macro-F1 validasi")
    out = model(torch.from_numpy(normalize(np.zeros((224, 224, 3), np.uint8), meta["mean"], meta["std"])).unsqueeze(0))
    assert out.shape == (1, 3)
    run("evaluate.py", ds, "--cnn", f"cnn={ds / 'models' / 'cnn.pt'}", "--svm", str(ds / "models" / "svm.joblib"), "--run-id", "smoke", "--label", "SMOKE TEST - data sintetis, BUKAN hasil evaluasi proyek")
    res = json.loads((ds / "eval" / "results" / "smoke" / "results.json").read_text())
    assert res["n_test"] >= 30 and set(res["models"]) == {"cnn:cnn", "svm"}
    for m in res["models"].values():
        assert np.array(m["confusion_matrix"]).sum() == res["n_test"]
        assert 0 <= m["macro_f1"] <= 1 and m["inference_ms_mean"] > 0
        assert sum(v["support"] for v in m["per_class"].values()) == res["n_test"]
        assert m["n_misclassified"] == len(m["misclassified"])
    assert "SMOKE TEST" in (ds / "eval" / "results" / "smoke" / "REPORT.md").read_text()
    assert (ds / "eval" / "results" / "smoke" / "confusion_svm.png").exists()


def test_evaluate_refuses_stale_checkpoint_after_resplit(trained):
    ds = trained
    run("make_splits.py", ds, "--seed", "99")  # split berubah -> checkpoint lama tidak valid untuk test baru
    r = run("evaluate.py", ds, "--cnn", f"cnn={ds / 'models' / 'cnn.pt'}", check=False)
    assert r.returncode != 0 and "split berbeda" in r.stdout + r.stderr
    run("make_splits.py", ds, "--seed", "42")


def test_evaluate_refuses_small_test_set(tmp_path):
    make_dataset(tmp_path, groups_per_class=10, per_group=3)
    run("make_splits.py", tmp_path, "--min-test-per-class", "10")
    df = pd.read_csv(tmp_path / "splits.csv")
    drop = df[(df.split == "test") & (df.label == "nasi-kuning-samarinda")].index[:5]
    df.drop(drop).to_csv(tmp_path / "splits.csv", index=False)  # test kelas-1 < 10
    r = run("evaluate.py", tmp_path, "--svm", str(tmp_path / "none.joblib"), check=False)
    assert r.returncode != 0 and "Test set tidak memenuhi syarat" in r.stdout + r.stderr


# ------------------ AI service ------------------
def service_client(models_dir, categories):
    import importlib
    import os

    os.environ["AI_MODELS_DIR"] = str(models_dir)
    os.environ["AI_CATEGORIES"] = str(categories)
    import service.app as appmod

    importlib.reload(appmod)
    from fastapi.testclient import TestClient

    return TestClient(appmod.app)


def test_service_503_without_models_then_real_inference(trained, tmp_path):
    ds = trained
    cats = AI.parent / "config" / "categories.json"
    with service_client(tmp_path / "kosong", cats) as c:
        h = c.get("/health").json()
        assert h["status"] == "no_models" and h["errors"]["cnn"]
        r = c.post("/classify", files={"file": ("x.jpg", b"x", "image/jpeg")})
        assert r.status_code == 503 and "belum tersedia" in r.json()["detail"]
    with service_client(ds / "models", cats) as c:
        assert c.get("/health").json()["status"] == "ok"
        img = next((ds / "raw" / "nasi-kuning-samarinda").iterdir()).read_bytes()
        r = c.post("/classify", files={"file": ("a.jpg", img, "image/jpeg")}).json()
        assert r["mode"] == "real"
        for k in ("cnn", "svm"):
            assert r[k]["label"] in r["classes"] and abs(sum(r[k]["probabilities"].values()) - 1) < 1e-4 and r[k]["model_version"]
        assert c.post("/classify", files={"file": ("a.jpg", b"bukan gambar", "image/jpeg")}).status_code == 422
        assert c.post("/classify", files={"file": ("a.jpg", b"", "image/jpeg")}).status_code == 422


def test_service_rejects_checkpoint_with_mismatched_classes(trained, tmp_path):
    ds = trained
    cats = tmp_path / "cats.json"
    cats.write_text(json.dumps({"categories": [{"slug": "a"}, {"slug": "b"}, {"slug": "c"}]}))
    with service_client(ds / "models", cats) as c:
        h = c.get("/health").json()
        assert h["status"] == "no_models" and "kelas" in h["errors"]["cnn"]


def test_frozen_vs_finetune_experiment_wiring_with_random_init_weights(trained, tmp_path):
    """KABEL, bukan hasil: memastikan jalur frozen/finetune/eksperimen/evaluasi berjalan end-to-end dan frozen benar-benar
    membekukan backbone. Berkas bobot di sini = inisialisasi ACAK (RANDOM-INIT-TEST-ONLY), BUKAN bobot pralatih;
    metrik yang keluar tidak bermakna dan tidak boleh dilaporkan."""
    import torch
    import torchvision.models as tvm

    wfile = tmp_path / "random_init_resnet18.pth"
    torch.manual_seed(0)
    torch.save(tvm.resnet18(weights=None).state_dict(), wfile)
    r = run("run_experiment.py", trained, "--arch", "resnet18", "--weights-path", str(wfile), "--weights-source", "RANDOM-INIT-TEST-ONLY (bukan bobot pralatih)",
            "--epochs", "1", "--norm", "imagenet")
    exp = trained / "models" / "experiments"
    summ = json.loads((exp / "experiment_summary.json").read_text())
    assert summ["controlled_variable"].startswith("mode") and summ["selected_by_validation"] in ("frozen", "finetune") and summ["normalization"] == "imagenet"
    res = json.loads((trained / "eval" / "results" / "experiment-resnet18" / "results.json").read_text())
    assert {"cnn:frozen", "cnn:finetune", "svm"} <= set(res["models"])
    assert res["models"]["cnn:frozen"]["weights_source"].startswith("RANDOM-INIT-TEST-ONLY")
    # frozen: backbone identik dengan berkas bobot (termasuk statistik BN); finetune: backbone berubah
    import torch as T
    base = T.load(wfile, weights_only=True)
    fro = T.load(exp / "cnn_resnet18_frozen.pt", weights_only=True)
    fin = T.load(exp / "cnn_resnet18_finetune.pt", weights_only=True)
    assert T.equal(fro["state_dict"]["conv1.weight"], base["conv1.weight"]) and T.equal(fro["state_dict"]["layer1.0.bn1.running_mean"], base["layer1.0.bn1.running_mean"])
    assert not T.equal(fin["state_dict"]["conv1.weight"], base["conv1.weight"])
    assert fro["state_dict"]["fc.weight"].shape[0] == 3 and fro["meta"]["normalization"].startswith("ImageNet")


def test_imagenet_norm_rejected_for_scratch(trained):
    r = run("train_cnn.py", trained, "--arch", "small_cnn", "--mode", "scratch", "--norm", "imagenet", "--epochs", "1", check=False)
    assert r.returncode != 0 and "imagenet" in (r.stdout + r.stderr)
