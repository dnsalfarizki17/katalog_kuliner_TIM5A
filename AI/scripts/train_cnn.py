#!/usr/bin/env python
"""Latih CNN. Hanya membaca split train & val (TIDAK pernah menyentuh test). Checkpoint terbaik dipilih dari macro-F1 VALIDASI.

Contoh:
  python scripts/train_cnn.py --arch small_cnn --mode scratch --epochs 30 --out models/cnn.pt
  python scripts/train_cnn.py --arch resnet18 --mode finetune --weights-path /jalur/resnet18_imagenet.pth \
         --weights-source "torchvision ResNet18 ImageNet1K_V1, lisensi BSD-3 (diunduh 2026-..)" --out models/cnn.pt
Mode 'frozen'/'finetune' WAJIB bobot pralatih lokal (unduhan otomatis tidak dilakukan; bobot acak yang dibekukan tidak bermakna).
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, f1_score
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cnn as cnnlib  # noqa: E402
from common import (IMG_SIZE, RESIZE_SHORT, add_path_args, class_counts, dump_json, load_class_slugs, load_image_rgb, normalize, now_iso,  # noqa: E402
                    paths_from, read_splits, resize_center, sha256_file)
import json  # noqa: E402


class DS(Dataset):
    def __init__(self, paths, df, slugs, mean, std, train: bool):
        self.items = [(load_image_rgb(paths.raw / fp), slugs.index(lb)) for fp, lb in zip(df["filepath"], df["label"])]
        # cache: sisi pendek = RESIZE_SHORT
        self.items = [(self._short(im), y) for im, y in self.items]
        self.mean, self.std, self.train = mean, std, train
        self.aug = T.Compose([T.RandomResizedCrop(IMG_SIZE, scale=(0.55, 1.0), ratio=(0.8, 1.25)), T.RandomHorizontalFlip(), T.ColorJitter(0.25, 0.25, 0.2, 0.02)])  # augmentasi KHUSUS train

    @staticmethod
    def _short(im: Image.Image) -> Image.Image:
        w, h = im.size
        s = RESIZE_SHORT / min(w, h)
        return im.resize((max(IMG_SIZE, round(w * s)), max(IMG_SIZE, round(h * s))), Image.BILINEAR)

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        im, y = self.items[i]
        arr = np.asarray(self.aug(im), dtype=np.uint8) if self.train else resize_center(im)
        return torch.from_numpy(normalize(arr, self.mean, self.std)), y


@torch.no_grad()
def evaluate(model, loader, device, crit):
    model.eval()
    ys, ps, loss, n = [], [], 0.0, 0
    for x, y in loader:
        out = model(x.to(device))
        loss += crit(out, y.to(device)).item() * len(y)
        n += len(y)
        ys += y.tolist()
        ps += out.argmax(1).cpu().tolist()
    return {"loss": loss / n, "accuracy": accuracy_score(ys, ps), "macro_f1": f1_score(ys, ps, average="macro", zero_division=0)}


def main():
    ap = argparse.ArgumentParser()
    add_path_args(ap)
    ap.add_argument("--arch", choices=cnnlib.ARCHS, default="small_cnn")
    ap.add_argument("--mode", choices=cnnlib.MODES, default="scratch")
    ap.add_argument("--weights-path", type=Path)
    ap.add_argument("--weights-source", help="asal/versi/lisensi bobot pralatih (wajib bila --weights-path)")
    ap.add_argument("--norm", choices=["train", "imagenet"], default="train",
                    help="normalisasi input: 'train' = mean/std dari split train (default, sesuai proposal); 'imagenet' = statistik ImageNet, "
                         "hanya untuk frozen/finetune karena bobot ImageNet dikalibrasi dengannya. Pilihan dicatat di checkpoint dan dipakai saat inferensi.")
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=None)
    ap.add_argument("--weight-decay", type=float, default=1e-4)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, default=None, help="default: <models-dir>/cnn.pt")
    a = ap.parse_args()
    paths = paths_from(a)
    out = a.out or paths.models_dir / "cnn.pt"

    if a.arch == "small_cnn" and a.mode != "scratch":
        raise SystemExit("small_cnn hanya mendukung --mode scratch.")
    if a.mode in ("frozen", "finetune") and not a.weights_path:
        raise SystemExit("Mode frozen/finetune memerlukan --weights-path (bobot pralatih lokal). Unduhan otomatis tidak dilakukan.")
    if a.weights_path and not a.weights_source:
        raise SystemExit("Catat asal/versi/lisensi bobot dengan --weights-source.")

    if a.norm == "imagenet" and a.mode == "scratch":
        raise SystemExit("--norm imagenet hanya bermakna untuk bobot pralatih (frozen/finetune).")

    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)
    torch.set_num_threads(max(1, torch.get_num_threads()))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    slugs = load_class_slugs(paths.categories)
    pp = json.loads(paths.preprocess_json.read_text())
    if a.norm == "imagenet":
        pp = {**pp, "mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]}
    df = read_splits(paths, ("train", "val"))  # test sengaja tidak dibaca
    tr, va = df[df["split"] == "train"], df[df["split"] == "val"]
    print("train:", class_counts(tr, slugs), "| val:", class_counts(va, slugs), "| device:", device)

    model = cnnlib.build_model(a.arch, len(slugs))
    winfo = None
    if a.weights_path:
        winfo = cnnlib.load_pretrained_weights(model, str(a.weights_path))
        print("bobot pralatih dimuat:", winfo)
    cnnlib.replace_head(model, a.arch, len(slugs))
    cnnlib.apply_mode(model, a.arch, a.mode)
    model.to(device)

    dtr = DS(paths, tr, slugs, pp["mean"], pp["std"], True)
    dva = DS(paths, va, slugs, pp["mean"], pp["std"], False)
    ltr = DataLoader(dtr, batch_size=a.batch_size, shuffle=True, num_workers=0, drop_last=len(dtr) > a.batch_size)
    lva = DataLoader(dva, batch_size=32, shuffle=False, num_workers=0)

    counts = np.array([class_counts(tr, slugs)[s] for s in slugs], dtype=np.float32)
    w = torch.tensor(counts.sum() / (len(slugs) * counts), dtype=torch.float32, device=device)
    crit = nn.CrossEntropyLoss(weight=w, label_smoothing=0.05)
    lr = a.lr or {"scratch": 1e-3, "frozen": 1e-3, "finetune": 1e-4}[a.mode]
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=a.weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=a.epochs)

    best, best_ep, hist, bad = None, -1, [], 0
    t0 = time.time()
    for ep in range(1, a.epochs + 1):
        model.train()
        if a.mode == "frozen":
            for m in model.modules():  # BN backbone tetap mode eval saat dibekukan
                if isinstance(m, nn.BatchNorm2d):
                    m.eval()
        tl, n = 0.0, 0
        for x, y in ltr:
            x, y = x.to(device), y.to(device)
            opt.zero_grad()
            loss = crit(model(x), y)
            loss.backward()
            opt.step()
            tl += loss.item() * len(y); n += len(y)
        sched.step()
        v = evaluate(model, lva, device, crit)
        hist.append({"epoch": ep, "train_loss": tl / n, **{f"val_{k}": val for k, val in v.items()}})
        print(f"ep {ep:3d} train_loss {tl / n:.4f} | val loss {v['loss']:.4f} acc {v['accuracy']:.3f} macroF1 {v['macro_f1']:.3f}")
        if best is None or (v["macro_f1"], -v["loss"]) > (best["macro_f1"], -best["loss"]):
            best, best_ep, bad = v, ep, 0
            state = {k: t.detach().cpu().clone() for k, t in model.state_dict().items()}
        else:
            bad += 1
            if bad >= a.patience:
                print("early stopping")
                break

    splits_sha = sha256_file(paths.splits)
    meta = {
        "kind": "cnn", "arch": a.arch, "mode": a.mode, "classes": slugs, "img_size": IMG_SIZE, "mean": pp["mean"], "std": pp["std"],
        "best_epoch": best_ep, "epochs_run": len(hist), "val_metrics": best, "seed": a.seed, "lr": lr, "batch_size": a.batch_size,
        "weights_source": a.weights_source if a.weights_path else "tanpa bobot pralatih (dilatih dari nol)",
        "weights_file_sha256": sha256_file(a.weights_path) if a.weights_path else None, "weights_load": winfo,
        "splits_sha256": splits_sha, "torch_version": str(torch.__version__), "created_at": now_iso(), "train_seconds": round(time.time() - t0, 1),
        "normalization": "statistik split train" if a.norm == "train" else "ImageNet (0.485,0.456,0.406 / 0.229,0.224,0.225)",
        "selection_criterion": "macro-F1 validasi (test tidak dipakai)",
        "model_version": f"cnn-{a.arch}-{a.mode}-{splits_sha[:8]}-e{best_ep}",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": state, "meta": meta}, out)
    dump_json(out.with_suffix(".history.json"), {"meta": meta, "history": hist})
    print(f"Checkpoint tersimpan: {out}  (epoch terbaik {best_ep}, val macro-F1 {best['macro_f1']:.3f})")


if __name__ == "__main__":
    main()
