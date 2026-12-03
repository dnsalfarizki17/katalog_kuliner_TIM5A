import os
RAW = r"D:\katalog-kuliner\AI\dataset\raw\nasi-kuning-samarinda"
MAN = r"D:\katalog-kuliner\AI\dataset\manifest_sumber_izin.txt"
urls = {}
for line in open(MAN, encoding="utf-8"):
    p = [x.strip() for x in line.split("|")]
    if len(p) >= 3 and p[0].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        urls[p[0]] = p[2]
BAD = ["nasi-putih", "nasi putih", "nasi_putih", "nasi-goreng", "nasi goreng", "nasi-uduk", "nasi uduk", "beras"]
files = sorted(f for f in os.listdir(RAW) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
print("total", len(files))
noman, bad = [], []
for f in files:
    u = urls.get(f, "")
    if not u:
        noman.append(f); continue
    lu = u.lower()
    hit = [w for w in BAD if w in lu]
    if hit:
        bad.append((f, hit[0], u))
print("no manifest entry:", len(noman))
for f in noman:
    print("  ", f)
print("bad url keyword:", len(bad))
for b in bad:
    print("  ", b)
