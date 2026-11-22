"""Generator dataset SINTETIS untuk menguji pipeline AI (SMOKE TEST).

PERINGATAN: data ini buatan (bentuk/warna acak), BUKAN foto kuliner. Metrik apa pun dari data ini
hanya membuktikan kode berjalan dan TIDAK boleh dilaporkan sebagai hasil evaluasi proyek.
"""
import csv
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

CLASS_STYLE = {
    "nasi-kuning-samarinda": (210, 90, 60),
    "ayam-cincane": (70, 170, 90),
    "amplang-samarinda": (70, 100, 200),
}


def make_dataset(root: Path, groups_per_class=10, per_group=3, seed=0):
    raw = root / "raw"
    rows = []
    rng = random.Random(seed)
    for ci, (slug, base) in enumerate(CLASS_STYLE.items()):
        (raw / slug).mkdir(parents=True, exist_ok=True)
        for g in range(groups_per_class):
            gp = random.Random(f"{seed}-{slug}-{g}")
            color = tuple(min(255, max(0, c + gp.randint(-40, 40))) for c in base)
            shapes = [(gp.randint(10, 150), gp.randint(10, 150), gp.randint(30, 90), gp.choice(["ellipse", "rectangle"])) for _ in range(4)]
            bg = tuple(gp.randint(0, 255) for _ in range(3))
            for k in range(per_group):
                im = Image.new("RGB", (256, 256), bg)
                d = ImageDraw.Draw(im)
                for x, y, s, kind in shapes:
                    j = rng.randint(-6, 6)
                    box = [x + j, y + j, x + s + j, y + s + j]
                    (d.ellipse if kind == "ellipse" else d.rectangle)(box, fill=color)
                arr = np.asarray(im).astype(np.int16) + np.random.RandomState(rng.randint(0, 10**6)).randint(-8, 8, (256, 256, 3))
                im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
                rel = f"{slug}/{slug}_g{g:02d}_{k}.jpg"
                im.save(raw / rel, quality=90)
                rows.append({"filepath": rel, "label": slug, "group_id": f"{slug}-g{g:02d}", "source": "SINTETIS-SMOKE", "license": "CC0-1.0", "contributor": "generator", "notes": "bukan foto kuliner"})
    with open(root / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows
