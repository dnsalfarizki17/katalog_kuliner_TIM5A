import os, json, hashlib, io, sys
import requests
from PIL import Image
from concurrent.futures import ThreadPoolExecutor

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://cookpad.com/', 'Accept': 'image/avif,image/webp,image/jpeg,*/*'}

def fetch_one(job):
    cls, rid, url, title, page = job
    for cand in [url]:
        if not cand:
            continue
        try:
            r = requests.get(cand, headers=H, timeout=30)
            if r.status_code != 200:
                continue
            im = Image.open(io.BytesIO(r.content))
            im.load()
        except Exception as e:
            continue
        w, h = im.size
        if min(w, h) < 256:
            return {'cls': cls, 'id': rid, 'skip': 'small %dx%d' % (w, h)}
        im = im.convert('RGB')
        # pad to square? no: keep aspect, resize short side to at least 320
        if min(w, h) < 320:
            s = 320.0 / min(w, h)
            im = im.resize((int(w * s), int(h * s)), Image.LANCZOS)
        outdir = r"D:\katalog-kuliner\AI\dataset\_work\dl" + "\\" + cls
        os.makedirs(outdir, exist_ok=True)
        path = os.path.join(outdir, rid + ".jpg")
        im.save(path, 'JPEG', quality=92)
        return {'cls': cls, 'id': rid, 'path': path, 'url': page, 'title': title,
                'img': cand, 'w': im.width, 'h': im.height,
                'kb': round(os.path.getsize(path) / 1024.0, 1),
                'md5': hashlib.md5(im.tobytes()).hexdigest()}
    return {'cls': cls, 'id': rid, 'skip': 'download failed'}

if __name__ == '__main__':
    jobs, meta = [], []
    mapping = [
        ('ayam-cincane', 'cand_cincane.json'),
        ('amplang-samarinda', 'cand_amplang.json'),
        ('nasi-kuning-samarinda', 'cand_nasi.json'),
    ]
    base = r"D:\katalog-kuliner\AI\dataset\_work"
    for cls, fn in mapping:
        for it in json.load(open(os.path.join(base, fn), encoding='utf-8')):
            jobs.append((cls, it['id'], it.get('main') or it.get('og'), it['title'], it['url']))
    with ThreadPoolExecutor(max_workers=10) as ex:
        for res in ex.map(fetch_one, jobs):
            meta.append(res)
    ok = [m for m in meta if 'path' in m]
    print('ok', len(ok), 'skip', len(meta) - len(ok))
    from collections import Counter
    print(Counter(m['cls'] for m in ok))
    for m in meta:
        if 'skip' in m:
            print('SKIP', m['cls'], m['id'], m['skip'])
    json.dump(meta, open(os.path.join(base, 'dl_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
