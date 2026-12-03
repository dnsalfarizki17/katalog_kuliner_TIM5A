import os, re, shutil, sys
import numpy as np, cv2

RAW = r"D:\katalog-kuliner\AI\dataset\raw"
MAN = r"D:\katalog-kuliner\AI\dataset\manifest_sumber_izin.txt"
Q = r"D:\katalog-kuliner\AI\dataset\_work\quarantine_tahap1"
os.makedirs(Q, exist_ok=True)

# ---- parse manifest -> {filename: url}
urls = {}
with open(MAN, encoding="utf-8") as f:
    for line in f:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3 and parts[0].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            urls[parts[0]] = parts[2]

BAD_WORDS = ["nasi-putih", "nasi putih", "nasi_putih", "nasi-goreng", "nasi goreng",
             "nasi-uduk", "nasi uduk", "beras"]
# obvious wrong dish / non-food sources that slipped in
EXTRA_BAD = ["nasi-lemak", "nasi lemak", "risotto", "agoda", "hotel", "resep sambal terung",
             "nasi box", "menu-nasi-box"]

def meta_bad(fn):
    u = urls.get(fn, "").lower()
    for w in BAD_WORDS + EXTRA_BAD:
        if w in u:
            return w
    return None

def yellow_ratio(path):
    img = cv2.imread(path)
    if img is None:
        return None
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    mask = (h >= 14) & (h <= 38) & (s >= 65) & (v >= 80)
    return float(mask.mean() * 100.0)

def process(cls):
    d = os.path.join(RAW, cls)
    rows = []
    for fn in sorted(os.listdir(d)):
        p = os.path.join(d, fn)
        if not os.path.isfile(p):
            continue
        bad = meta_bad(fn)
        if bad:
            rows.append((fn, urls.get(fn, "-")[:90], 0.0, f"META:{bad}"))
            shutil.move(p, os.path.join(Q, f"{cls}__{fn}"))
            continue
        r = yellow_ratio(p)
        if r is None:
            rows.append((fn, urls.get(fn, "-")[:90], -1, "UNREADABLE"))
            shutil.move(p, os.path.join(Q, f"{cls}__{fn}"))
            continue
        verdict = "KEEP" if r >= 4.0 else "HSV<4%"
        if r < 4.0:
            shutil.move(p, os.path.join(Q, f"{cls}__{fn}"))
        rows.append((fn, urls.get(fn, "-")[:90], r, verdict))
    return rows

for cls in sys.argv[1:]:
    rows = process(cls)
    print(f"\n=== {cls} ===")
    kept = [r for r in rows if r[3] == "KEEP"]
    print(f"kept {len(kept)} / {len(rows)}")
    print("--- removed ---")
    for r in rows:
        if r[3] != "KEEP":
            print(f"{r[0]:38s} {r[3]:12s} yellow={r[2]:5.1f}%  {r[1]}")
    print("--- kept (yellow%) ---")
    for r in sorted(kept, key=lambda x: x[2]):
        print(f"{r[0]:38s} {r[2]:5.1f}%  {r[1]}")
