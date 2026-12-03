import os, sys, shutil, json, hashlib
import numpy as np, cv2
from PIL import Image

WORK = r"D:\katalog-kuliner\AI\dataset\_work"
RAW = r"D:\katalog-kuliner\AI\dataset\raw"
FINAL = os.path.join(WORK, "final")
MAN = r"D:\katalog-kuliner\AI\dataset\manifest_sumber_izin.txt"
CLASSES = ["nasi-kuning-samarinda", "ayam-cincane", "amplang-samarinda"]
STATUS = "Riset Akademik Non-Komersial"
BAD = ["nasi-putih", "nasi putih", "nasi_putih", "nasi-goreng", "nasi goreng", "nasi-uduk", "nasi uduk", "beras"]

def hsv_yellow(p):
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.uint8)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    h, s, v = cv2.split(hsv)
    return float(((h >= 14) & (h <= 38) & (s >= 65) & (v >= 80)).mean() * 100.0)

# ---------- Tahap 3 re-verification ----------
report = {}
for cls in CLASSES:
    d = os.path.join(FINAL, cls)
    files = sorted(os.listdir(d))
    md5s = set(); ok = []
    for f in files:
        p = os.path.join(d, f)
        im = Image.open(p); im.load()
        assert im.format == "JPEG" and im.mode == "RGB", (f, im.format, im.mode)
        assert min(im.size) >= 256, (f, im.size)
        assert os.path.getsize(p) > 15 * 1024, (f, os.path.getsize(p))
        m = hashlib.md5(im.tobytes()).hexdigest(); assert m not in md5s; md5s.add(m)
        ok.append(f)
    assert ok == ["%03d.jpg" % i for i in range(1, len(ok) + 1)], ok
    report[cls] = len(ok)

# ---------- metadata filter ----------
prov = json.load(open(os.path.join(WORK, "provenance.json"), encoding="utf-8"))
for cls in CLASSES:
    for name, url in prov.get(cls, {}).items():
        lu = (url or "").lower()
        assert not any(b in lu for b in BAD), (cls, name, url)

# ---------- nasi kuning HSV re-check ----------
ymin = 100.0
d = os.path.join(FINAL, "nasi-kuning-samarinda")
for f in sorted(os.listdir(d)):
    y = hsv_yellow(os.path.join(d, f)); ymin = min(ymin, y)
    assert y >= 4.0, (f, y)
print("nasi kuning min yellow%", round(ymin, 2))

# ---------- install ----------
for cls in CLASSES:
    dst = os.path.join(RAW, cls)
    tmp = dst + ".new"
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp, exist_ok=True)
    for f in sorted(os.listdir(os.path.join(FINAL, cls))):
        shutil.copy2(os.path.join(FINAL, cls, f), os.path.join(tmp, f))
    old = dst + ".old"
    shutil.rmtree(old, ignore_errors=True)
    if os.path.isdir(dst):
        os.rename(dst, old)
    os.rename(tmp, dst)
    shutil.rmtree(old, ignore_errors=True)

# ---------- manifest ----------
src = open(MAN, encoding="utf-8").read().splitlines()
header = []
for line in src:
    p = [x.strip() for x in line.split("|")]
    if len(p) >= 4 and p[0].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        break
    header.append(line)
entries = []
for cls in CLASSES:
    d = os.path.join(RAW, cls)
    for f in sorted(os.listdir(d)):
        url = (prov.get(cls, {}).get(f) or "").strip()
        entries.append("%s | %s | %s | %s" % (f, cls, url, STATUS))
open(MAN, "w", encoding="utf-8").write("\n".join(header + entries) + "\n")

print("installed", report, "manifest entries", len(entries))
