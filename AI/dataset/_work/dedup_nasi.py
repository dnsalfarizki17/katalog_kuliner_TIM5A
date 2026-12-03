import os, sys, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw

D = r"D:\katalog-kuliner\AI\dataset\raw\nasi-kuning-samarinda"
files = sorted(f for f in os.listdir(D) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))

def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()

def dhash(p, size=9):
    im = Image.open(p).convert("L").resize((size, size), Image.LANCZOS)
    a = np.asarray(im, dtype=np.int16)
    d = (a[:, 1:] > a[:, :-1]).flatten()
    return "".join("1" if b else "0" for b in d)

seen, keep, dup = {}, [], []
for f in files:
    p = os.path.join(D, f)
    m, h = md5(p), dhash(p)
    if m in seen:
        dup.append((f, "MD5:" + seen[m]["f"])); continue
    near = None
    for h2, f2 in [(v["h"], v["f"]) for v in seen.values()]:
        if sum(a != b for a, b in zip(h, h2)) <= 5:
            near = f2; break
    if near:
        dup.append((f, "dHash~" + near)); continue
    seen[m] = {"f": f, "h": h}
    keep.append(f)

print("total", len(files), "unique", len(keep), "dup", len(dup))
for d in dup:
    print("DUP", d)

os.makedirs(r"D:\katalog-kuliner\AI\dataset\_work\dup_nasi", exist_ok=True)
for f, why in dup:
    os.replace(os.path.join(D, f), os.path.join(r"D:\katalog-kuliner\AI\dataset\_work\dup_nasi", f))

# contact sheet
cols, cell = 5, 260
rows = (len(keep) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell, rows * (cell + 18)), "white")
dr = ImageDraw.Draw(sheet)
for i, f in enumerate(keep):
    im = Image.open(os.path.join(D, f)).convert("RGB")
    im.thumbnail((cell - 6, cell - 6))
    x, y = (i % cols) * cell, (i // cols) * (cell + 18)
    sheet.paste(im, (x + 3, y + 3))
    dr.text((x + 4, y + cell - 2), f.replace("nasi-kuning-samarinda_", "n"), fill="black")
sheet.save(r"D:\katalog-kuliner\AI\dataset\_work\sheet_nasi.jpg", quality=88)
print("sheet saved", len(keep))
