import os, hashlib, json
import numpy as np, cv2
from PIL import Image

RAW = r"D:\katalog-kuliner\AI\dataset\raw"
MAN = r"D:\katalog-kuliner\AI\dataset\manifest_sumber_izin.txt"
CLASSES = ["nasi-kuning-samarinda", "ayam-cincane", "amplang-samarinda"]
BAD = ["nasi-putih", "nasi putih", "nasi_putih", "nasi-goreng", "nasi goreng", "nasi-uduk", "nasi uduk", "beras"]

def hsv_yellow(p):
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.uint8)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV); h, s, v = cv2.split(hsv)
    return float(((h >= 14) & (h <= 38) & (s >= 65) & (v >= 80)).mean() * 100.0)

allmd5 = {}
problems = []
prov = {}
for cls in CLASSES:
    d = os.path.join(RAW, cls)
    files = sorted(os.listdir(d))
    yellows = []
    for f in files:
        p = os.path.join(d, f)
        im = Image.open(p); im.load()
        if im.format != "JPEG" or im.mode != "RGB": problems.append((cls, f, "format", im.format, im.mode))
        if min(im.size) < 256: problems.append((cls, f, "small", im.size))
        if os.path.getsize(p) <= 15 * 1024: problems.append((cls, f, "kb", os.path.getsize(p)))
        m = hashlib.md5(im.tobytes()).hexdigest()
        if m in allmd5: problems.append((cls, f, "md5dup", allmd5[m]))
        allmd5[m] = cls + "/" + f
        y = hsv_yellow(p); yellows.append(y)
        if cls == "nasi-kuning-samarinda" and y < 4.0: problems.append((cls, f, "yellow", round(y, 2)))
    expect = ["%03d.jpg" % i for i in range(1, len(files) + 1)]
    if files != expect: problems.append((cls, "numbering", files[:5], files[-3:]))
    prov[cls] = files
    print("%-24s %3d files  yellow min=%5.1f avg=%5.1f" % (cls, len(files), min(yellows), sum(yellows)/len(yellows)))

# manifest check
lines = open(MAN, encoding="utf-8").read().splitlines()
entries = [l for l in lines if [x.strip() for x in l.split("|")][0].lower().endswith(".jpg")]
have = {(c + "/" + f) for c in CLASSES for f in prov[c]}
listed = set(); urls = {}
for l in entries:
    p = [x.strip() for x in l.split("|")]
    assert len(p) == 4, l
    f, cls, url, status = p
    key = cls + "/" + f
    assert key in have, ("manifest lists missing", key)
    assert key not in listed; listed.add(key)
    assert status == "Riset Akademik Non-Komersial"
    assert not any(b in url.lower() for b in BAD), (key, url)
    assert cls in CLASSES
    urls.setdefault(cls, []).append(url)
missing = have - listed
if missing: problems.append(("manifest missing", sorted(missing)[:5]))
print("manifest entries:", len(entries), "on disk:", len(have), "header lines:", len(lines) - len(entries))

print("PROBLEMS:", problems if problems else "none")
for c in CLASSES:
    print("\nfirst 5 URLs", c)
    for u in urls.get(c, [])[:5]:
        print("  ", u)
