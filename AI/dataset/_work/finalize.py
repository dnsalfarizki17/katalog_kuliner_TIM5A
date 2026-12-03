import os, sys, shutil, hashlib, json
import numpy as np, cv2
from PIL import Image

WORK = r"D:\katalog-kuliner\AI\dataset\_work"
RAW = r"D:\katalog-kuliner\AI\dataset\raw"
FINAL = os.path.join(WORK, "final")

def dhash(im):
    a = np.asarray(im.convert("L").resize((9, 9), Image.LANCZOS), dtype=np.int16)
    return "".join("1" if b else "0" for b in (a[:, 1:] > a[:, :-1]).flatten())

def hsv_yellow(im):
    a = np.asarray(im.convert("RGB"), dtype=np.uint8)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    h, s, v = cv2.split(hsv)
    return float(((h >= 14) & (h <= 38) & (s >= 65) & (v >= 80)).mean() * 100.0)

def hdist(a, b):
    return sum(x != y for x, y in zip(a, b))

def load(path):
    im = Image.open(path); im.load(); return im.convert("RGB")

# ---------------- sources ----------------
def src_nasi():
    rows = json.load(open(os.path.join(WORK, "existing_nasi.json"), encoding="utf-8"))
    out = [(os.path.join(WORK, "build", "nasi-kuning-samarinda", r["file"]), r["url"]) for r in rows]
    dl = os.path.join(WORK, "dl", "nasi-kuning-samarinda")
    meta = json.load(open(os.path.join(WORK, "dl_meta.json"), encoding="utf-8"))
    mp = {m["id"]: m for m in meta if m.get("cls") == "nasi-kuning-samarinda" and "path" in m}
    for rid, m in mp.items():
        out.append((m["path"], m["url"]))
    return out

def src_cookpad(cls):
    dl = os.path.join(WORK, "dl", cls)
    meta = json.load(open(os.path.join(WORK, "dl_meta.json"), encoding="utf-8"))
    mp = {m["id"]: m for m in meta if m.get("cls") == cls and "path" in m}
    out = []
    for rid, m in mp.items():
        out.append((os.path.join(dl, rid + ".jpg"), m["url"]))
    return out

def src_cincane_extra():
    # keep the 4 original Cookpad fotos required by the assignment; fetch fresh
    import requests
    ids = ['176969', '16137851', '24669977', '15842617']
    outdir = os.path.join(WORK, "dl", "cincane-extra"); os.makedirs(outdir, exist_ok=True)
    res = []
    for rid in ids:
        page = 'https://cookpad.com/id/resep/' + rid
        try:
            r = requests.get(page, headers={'User-Agent': 'Mozilla/5.0'}, timeout=30)
            import re
            m = re.search(r'property="og:image" content="([^"]+)"', r.text)
            if not m:
                continue
            img = requests.get(m.group(1), headers={'User-Agent': 'Mozilla/5.0'}, timeout=30).content
            path = os.path.join(outdir, rid + '.jpg')
            Image.open(__import__('io').BytesIO(img)).convert('RGB').save(path, 'JPEG', quality=92)
            res.append((path, page))
        except Exception as e:
            print('extra err', rid, e)
    return res

CLASSES = {
    "nasi-kuning-samarinda": (src_nasi, True, 68),
    "ayam-cincane": (None, False, 68),
    "amplang-samarinda": (None, False, 68),
}

def main():
    global_seen_md5, global_seen_dhash = set(), []
    global_seen_url = set()
    provenance = {}
    order = ["nasi-kuning-samarinda", "ayam-cincane", "amplang-samarinda"]
    srcs = {
        "nasi-kuning-samarinda": src_nasi(),
        "ayam-cincane": src_cincane_extra() + src_cookpad("ayam-cincane"),
        "amplang-samarinda": src_cookpad("amplang-samarinda"),
    }
    # order: put cookpad-verified first for non-nasi classes
    srcs["ayam-cincane"] = srcs["ayam-cincane"]
    for cls in order:
        seen, seen_dh, seen_url, kept = set(), [], set(), []
        limit = CLASSES[cls][2]
        # for nasi kuning, rank existing first then cookpad, but dedupe across everything
        items = srcs[cls]
        items.sort(key=lambda x: (0 if x[1].find('cookpad') < 0 else 1))
        for path, url in items:
            try:
                im = load(path)
            except Exception:
                continue
            if min(im.size) < 256:
                continue
            if cls == "nasi-kuning-samarinda" and hsv_yellow(im) < 4.0:
                continue
            md5 = hashlib.md5(im.tobytes()).hexdigest()
            if md5 in global_seen_md5 or md5 in seen:
                continue
            ukey = url.strip().rstrip('/').split('#')[0].lower()
            if ukey and (ukey in global_seen_url or ukey in seen_url):
                continue
            h = dhash(im)
            if any(hdist(h, x) <= 5 for x in seen_dh) or any(hdist(h, x) <= 5 for x in global_seen_dhash):
                continue
            seen.add(md5); seen_dh.append(h); seen_url.add(ukey)
            global_seen_md5.add(md5); global_seen_dhash.append(h); global_seen_url.add(ukey)
            kept.append((im, url))
            if len(kept) >= limit:
                break
        outdir = os.path.join(FINAL, cls); os.makedirs(outdir, exist_ok=True)
        urls = {}
        for i, (im, url) in enumerate(kept, 1):
            name = "%03d.jpg" % i
            im.save(os.path.join(outdir, name), "JPEG", quality=92)
            urls[name] = url
        provenance[cls] = urls
        print(cls, len(kept))
    json.dump(provenance, open(os.path.join(WORK, "provenance.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
