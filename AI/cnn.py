"""Model CNN (PyTorch); bobot pralatih untuk transfer learning harus disediakan dari berkas LOKAL."""
from __future__ import annotations

import torch
import torch.nn as nn

ARCHS = ("small_cnn", "resnet18", "mobilenet_v3_small", "mobilenet_v2", "efficientnet_b0")
MODES = ("scratch", "frozen", "finetune")
MIN_PRETRAINED_COVERAGE = 0.8


class SmallCNN(nn.Module):
    def __init__(self, n_classes: int):
        super().__init__()

        def block(i, o):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True), nn.MaxPool2d(2))

        self.features = nn.Sequential(block(3, 32), block(32, 64), block(64, 128), block(128, 192))
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(192, n_classes))

    def forward(self, x):
        return self.classifier(self.pool(self.features(x)).flatten(1))


def build_model(arch: str, n_classes: int) -> nn.Module:
    """Selalu tanpa bobot pralatih otomatis (unduhan tidak dilakukan diam-diam). Bobot dimuat terpisah dari berkas lokal."""
    import torchvision.models as tvm

    if arch == "small_cnn":
        return SmallCNN(n_classes)
    if arch == "resnet18":
        m = tvm.resnet18(weights=None)
        m._head_name = "fc"
        return m
    if arch == "mobilenet_v3_small":
        m = tvm.mobilenet_v3_small(weights=None)
        m._head_name = "classifier"
        return m
    if arch == "mobilenet_v2":
        m = tvm.mobilenet_v2(weights=None)
        m._head_name = "classifier"
        return m
    if arch == "efficientnet_b0":
        m = tvm.efficientnet_b0(weights=None)
        m._head_name = "classifier"
        return m
    raise ValueError(f"arch tidak dikenal: {arch}")


def load_pretrained_weights(model: nn.Module, path: str) -> dict:
    """Muat state_dict dari berkas lokal (mis. bobot ImageNet yang Anda unduh sendiri, lisensi dicatat). Head diabaikan."""
    sd = torch.load(path, map_location="cpu", weights_only=True)
    if "state_dict" in sd and isinstance(sd["state_dict"], dict):
        sd = sd["state_dict"]
    own = model.state_dict()
    keep = {k: v for k, v in sd.items() if k in own and own[k].shape == v.shape}
    missing = [k for k in own if k not in keep]
    coverage = len(keep) / max(len(own), 1)
    if coverage < MIN_PRETRAINED_COVERAGE:
        raise ValueError(
            f"bobot tidak cocok dengan arsitektur ({coverage:.0%} parameter cocok; "
            f"minimal {MIN_PRETRAINED_COVERAGE:.0%})"
        )
    model.load_state_dict(keep, strict=False)
    return {"loaded": len(keep), "skipped_or_missing": len(missing), "total": len(own), "coverage": coverage}


def replace_head(model: nn.Module, arch: str, n_classes: int) -> nn.Module:
    if arch == "resnet18":
        model.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.fc.in_features, n_classes))
    elif arch == "mobilenet_v3_small":
        model.classifier[-1] = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.classifier[-1].in_features, n_classes))
    elif arch in ("mobilenet_v2", "efficientnet_b0"):
        model.classifier[1] = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.classifier[1].in_features, n_classes))
    return model


def head_params(model: nn.Module, arch: str):
    if arch == "resnet18":
        return list(model.fc.parameters())
    if arch == "mobilenet_v3_small":
        return list(model.classifier[-1].parameters())
    if arch in ("mobilenet_v2", "efficientnet_b0"):
        return list(model.classifier[1].parameters())
    return list(model.parameters())


def apply_mode(model: nn.Module, arch: str, mode: str):
    if mode == "frozen":
        for p in model.parameters():
            p.requires_grad = False
        for p in head_params(model, arch):
            p.requires_grad = True
    else:
        for p in model.parameters():
            p.requires_grad = True


def load_checkpoint(path, device="cpu"):
    ck = torch.load(path, map_location=device, weights_only=True)
    meta = ck["meta"]
    model = build_model(meta["arch"], len(meta["classes"]))
    replace_head(model, meta["arch"], len(meta["classes"]))
    model.load_state_dict(ck["state_dict"])
    model.to(device).eval()
    return model, meta
