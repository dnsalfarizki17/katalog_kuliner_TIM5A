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


def test_transfer_architectures_have_dropout_classification_heads():
    import torch.nn as nn
    import cnn as cnnlib

    for arch in ("resnet18", "mobilenet_v3_small", "mobilenet_v2", "efficientnet_b0"):
        model = cnnlib.replace_head(cnnlib.build_model(arch, 3), arch, 3)
        if arch == "resnet18":
            head = model.fc
        elif arch == "mobilenet_v3_small":
            head = model.classifier[-1]
        else:
            head = model.classifier[1]
        assert any(isinstance(layer, nn.Dropout) for layer in head.modules())
        assert list(head.modules())[-1].out_features == 3


def test_transfer_learning_rejects_incompatible_weights(tmp_path):
    import torch
    import cnn as cnnlib

    weight_file = tmp_path / "incompatible.pth"
    torch.save({"not_a_model_weight": torch.zeros(1)}, weight_file)
    with pytest.raises(ValueError, match="bobot tidak cocok"):
        cnnlib.load_pretrained_weights(cnnlib.build_model("resnet18", 3), str(weight_file))


def test_checkpoint_reload_and_evaluation_outputs(trained):
    ds = trained
    import cnn as cnnlib
    import numpy as np
    from common import normalize
    import torch

    model, meta = cnnlib.load_checkpoint(ds / "models" / "cnn.pt")
    assert meta["classes"] == ["nasi-kuning-samarinda", "ayam-cincane", "amplang-samarinda"] and meta["selection_criterion"].startswith("macro-F1 validasi")
    assert meta["contains_synthetic_data"] and meta["dataset_sources"] == ["SINTETIS-SMOKE"]
    assert meta["confidence_threshold"] == 0.65
    assert len(meta["val_metrics"]["confusion_matrix"]) == len(meta["classes"])
    assert "nasi-kuning-samarinda" in meta["val_metrics"]["classification_report"]
    out = model(torch.from_numpy(normalize(np.zeros((224, 224, 3), np.uint8), meta["mean"], meta["std"])).unsqueeze(0))
    assert out.shape == (1, 3)
    run("evaluate.py", ds, "--cnn", f"cnn={ds / 'models' / 'cnn.pt'}", "--svm", str(ds / "models" / "svm.joblib"), "--run-id", "smoke", "--label", "SMOKE TEST - data sintetis, BUKAN hasil evaluasi proyek")
    res = json.loads((ds / "eval" / "results" / "smoke" / "results.json").read_text())
    assert res["n_test"] >= 30 and set(res["models"]) == {"cnn:cnn", "svm"}
    for m in res["models"].values():
        assert np.array(m["confusion_matrix"]).sum() == res["n_test"]
        assert 0 <= m["macro_f1"] <= 1 and m["inference_ms_mean"] > 0
        assert 0 <= m["coverage"] <= 1 and 0 <= m["confidence_threshold"] <= 1
        assert m["abstained"] == round((1 - m["coverage"]) * res["n_test"])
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
def service_client(categories, monkeypatch):
    import importlib

    monkeypatch.setenv("AI_CATEGORIES", str(categories))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    import service.app as appmod

    importlib.reload(appmod)
    monkeypatch.setattr(appmod.common, "REPO_ROOT", Path(__file__).resolve().parent)
    from fastapi.testclient import TestClient

    return appmod, TestClient(appmod.app)


def test_service_reports_missing_key_and_ignores_legacy_checkpoints(tmp_path, monkeypatch):
    cats = AI.parent / "config" / "categories.json"
    legacy_models = tmp_path / "legacy-models"
    legacy_models.mkdir()
    (legacy_models / "cnn.pt").write_bytes(b"legacy checkpoint")
    (legacy_models / "svm.joblib").write_bytes(b"legacy checkpoint")
    monkeypatch.setenv("AI_MODELS_DIR", str(legacy_models))
    appmod, client = service_client(cats, monkeypatch)
    with client as c:
        h = c.get("/health").json()
        assert h["status"] == "not_configured"
        assert h["legacy_models_loaded"] is False
        assert h["model"] == "gemini-2.5-flash"
        assert h["engine"] == "gemini_vision" and h["gemini_vision"] is False
        assert h["structured_output_ready"] is True
        assert h["api_verified"] is False
        assert set(h["schema_fields"]) == {
            "is_food", "food_name", "confidence", "description", "estimated_calories"
        }
        assert c.get("/status").json() == h
        r = c.post("/classify", files={"file": ("x.jpg", b"x", "image/jpeg")})
        assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]
        assert appmod.STATE["client"] is None


def test_dotenv_reload_loads_a_new_key_when_process_environment_is_blank(tmp_path, monkeypatch):
    cats = AI.parent / "config" / "categories.json"
    appmod, _client = service_client(cats, monkeypatch)
    (tmp_path / ".env").write_text(
        "GEMINI_API_KEY=AQ.unit-test-key\nGEMINI_MODEL=gemini-2.5-flash\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(appmod.common, "REPO_ROOT", tmp_path)
    captured = {}

    def fake_client(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(appmod.gemini_vision.genai, "Client", fake_client)
    appmod._load_gemini_environment()
    appmod._configure_client()

    assert captured == {"vertexai": True, "api_key": "AQ.unit-test-key"}
    assert appmod.health()["status"] == "ok"


def test_service_classifies_gemini_output_and_rejects_bad_mime(monkeypatch):
    import io

    from PIL import Image
    from service.gemini_vision import FoodAnalysis

    cats = AI.parent / "config" / "categories.json"
    appmod, client = service_client(cats, monkeypatch)

    class LifecycleClient:
        class Aio:
            @staticmethod
            async def aclose():
                return None

        aio = Aio()

        @staticmethod
        def close():
            return None

    async def fake_analyze(_client, _data, mime_type):
        assert mime_type == "image/jpeg"
        return FoodAnalysis(
            is_food=True,
            food_name="Nasi Kuning",
            confidence=91,
            description="Nasi kuning terlihat bersama lauk berbumbu merah.",
            estimated_calories="450 - 550 kkal",
        )

    monkeypatch.setattr(appmod.gemini_vision, "analyze_image", fake_analyze)
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), color=(255, 220, 0)).save(buffer, format="JPEG")
    image = buffer.getvalue()
    with client as c:
        appmod.STATE.update(client=LifecycleClient(), provider="vertex_ai_express", error=None)
        health = c.get("/health").json()
        assert health["status"] == "ok" and health["mode"] == "real"
        assert health["model"] == "gemini-2.5-flash"
        assert health["engine"] == "gemini_vision" and health["gemini_vision"] is True
        assert health["structured_output_ready"] is True
        assert health["legacy_models_loaded"] is False
        result = c.post("/classify", files={"file": ("meal.jpg", image, "image/jpeg")})
        assert result.status_code == 200
        payload = result.json()
        assert payload["mode"] == "real" and payload["cnn"] is None and payload["svm"] is None
        assert payload["engine"] == "gemini_vision"
        assert payload["model"] == "gemini-2.5-flash"
        assert payload["structured_output_ready"] is True
        assert payload["api_verified"] is True
        assert payload["gemini"]["label"] == "nasi-kuning-samarinda"
        assert payload["gemini"]["analysis"]["food_name"] == "Nasi Kuning"
        assert payload["gemini"]["analysis"]["estimated_calories"] == "450 - 550 kkal"
        assert payload["gemini"]["confidence_threshold"] == 0.7
        low_confidence = FoodAnalysis(
            is_food=True,
            food_name="Nasi Kuning",
            confidence=60,
            description="Hidangan tampak kurang jelas.",
            estimated_calories="Tidak dapat diperkirakan dari foto",
        )

        async def fake_low_confidence(*_args):
            return low_confidence

        monkeypatch.setattr(appmod.gemini_vision, "analyze_image", fake_low_confidence)
        uncertain = c.post("/classify", files={"file": ("meal.jpg", image, "image/jpeg")}).json()["gemini"]
        assert uncertain["status"] == "uncertain"
        assert uncertain["label"] is None and uncertain["candidate_label"] == "nasi-kuning-samarinda"

        invalid_image = c.post("/classify", files={"file": ("meal.jpg", b"not an image", "image/jpeg")})
        assert invalid_image.status_code == 422
        invalid_mime = c.post("/classify", files={"file": ("meal.jpg", image, "image/gif")})
        assert invalid_mime.status_code == 415

        async def raise_rate_limit(*_args):
            raise appmod.gemini_vision.GeminiRateLimitError("Kuota Gemini habis.")

        monkeypatch.setattr(appmod.gemini_vision, "analyze_image", raise_rate_limit)
        limited = c.post("/classify", files={"file": ("meal.jpg", image, "image/jpeg")})
        assert limited.status_code == 429 and "Kuota Gemini" in limited.json()["detail"]

        async def raise_connection_error(*_args):
            raise appmod.gemini_vision.GeminiConnectionError("Koneksi ke Gemini terputus.")

        monkeypatch.setattr(appmod.gemini_vision, "analyze_image", raise_connection_error)
        unavailable = c.post("/classify", files={"file": ("meal.jpg", image, "image/jpeg")})
        assert unavailable.status_code == 502 and "Koneksi ke Gemini" in unavailable.json()["detail"]

        async def raise_api_error(*_args):
            raise appmod.gemini_vision.GeminiProviderError(
                "Gemini API menolak permintaan (HTTP 403): Vertex AI API belum aktif."
            )

        monkeypatch.setattr(appmod.gemini_vision, "analyze_image", raise_api_error)
        provider_error = c.post("/classify", files={"file": ("meal.jpg", image, "image/jpeg")})
        assert provider_error.status_code == 502
        assert "HTTP 403" in provider_error.json()["detail"]
        assert "Vertex AI API belum aktif" in provider_error.json()["detail"]
        degraded = c.get("/health").json()
        assert degraded["status"] == "degraded"
        assert degraded["api_verified"] is False
        assert "HTTP 403" in degraded["provider_error"]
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
    assert fro["state_dict"]["fc.1.weight"].shape[0] == 3 and fro["meta"]["normalization"].startswith("ImageNet")


def test_imagenet_norm_rejected_for_scratch(trained):
    r = run("train_cnn.py", trained, "--arch", "small_cnn", "--mode", "scratch", "--norm", "imagenet", "--epochs", "1", check=False)
    assert r.returncode != 0 and "imagenet" in (r.stdout + r.stderr)


def test_confidence_threshold_abstains_and_class_order_is_configured(tmp_path):
    import numpy as np
    from common import load_class_slugs, prediction_from_probabilities

    categories = tmp_path / "categories.json"
    categories.write_text(json.dumps({"categories": [{"slug": "kelas-b"}, {"slug": "kelas-a"}, {"slug": "kelas-c"}]}))
    slugs = load_class_slugs(categories)
    accepted = prediction_from_probabilities(np.array([0.7, 0.2, 0.1]), slugs, 0.65)
    uncertain = prediction_from_probabilities(np.array([0.64, 0.26, 0.1]), slugs, 0.65)
    assert accepted["label"] == "kelas-b" and accepted["status"] == "classified"
    assert uncertain["label"] is None and uncertain["candidate_label"] == "kelas-b"
    assert uncertain["status"] == "uncertain" and len(uncertain["probabilities"]) == 3


def test_path_and_upload_preprocessing_match(tmp_path):
    import io
    import numpy as np
    from PIL import Image
    from common import preprocess_bytes, preprocess_path

    source = io.BytesIO()
    Image.new("RGB", (320, 280), color=(210, 80, 35)).save(source, format="JPEG")
    image_path = tmp_path / "food.jpg"
    image_path.write_bytes(source.getvalue())
    from_path, _ = preprocess_path(image_path)
    from_upload, _ = preprocess_bytes(image_path.read_bytes())
    assert from_path.shape == (224, 224, 3)
    assert np.array_equal(from_path, from_upload)
