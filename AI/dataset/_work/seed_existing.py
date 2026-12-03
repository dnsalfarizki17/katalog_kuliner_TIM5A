import os, json, hashlib
import numpy as np
from PIL import Image

RAW = r"D:\katalog-kuliner\AI\dataset\raw\nasi-kuning-samarinda"
BUILD = r"D:\katalog-kuliner\AI\dataset\_work\build\nasi-kuning-samarinda"
OLD_MAN = r"D:\katalog-kuliner\AI\dataset\manifest_sumber_izin.txt"
os.makedirs(BUILD, exist_ok=True)

def hsv_yellow(im):
    a = np.asarray(im.convert("RGB").resize((min(im.width, 400), min(im.height, 400)), Image.BILINEAR), dtype=np.uint8)
    import cv2
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    h, s, v = cv2.split(hsv)
    mask = (h >= 14) & (h <= 38) & (s >= 65) & (v >= 80)
    return float(mask.mean() * 100.0)

urls = {}
for line in open(OLD_MAN, encoding="utf-8"):
    p = [x.strip() for x in line.split("|")]
    if len(p) >= 3 and p[0].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        urls[p[0]] = p[2]

rows, seen = [], {}
for fn in sorted(os.listdir(RAW)):
    if not fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        continue
    src = os.path.join(RAW, fn)
    im = Image.open(src).convert("RGB")
    if min(im.size) < 256:
        print("small", fn, im.size); continue
    if os.path.getsize(src) <= 15 * 1024:
        print("tiny", fn, os.path.getsize(src)); continue
    m = hashlib.md5(im.tobytes()).hexdigest()
    if m in seen:
        print("dup", fn, seen[m]); continue
    seen[m] = fn
    y = hsv_yellow(im)
    if y < 4.0:
        print("HSV<4%% %5.1f %s" % (y, fn)); continue
    rows.append({"src": "existing", "file": fn, "url": urls.get(fn, ""),
                 "w": im.width, "h": im.height, "kb": round(os.path.getsize(src) / 1024.0, 1), "yellow": round(y, 1)})
    im.save(os.path.join(BUILD, fn), "JPEG", quality=92)

json.dump(rows, open(r"D:\katalog-kuliner\AI\dataset\_work\existing_nasi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("existing kept", len(rows), "raw total", len([f for f in os.listdir(RAW) if f.lower().endswith(('.jpg','.jpeg','.png','.webp'))]))
