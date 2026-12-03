import re, json, sys, time
import requests
from concurrent.futures import ThreadPoolExecutor

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
H = {'User-Agent': UA, 'Accept-Language': 'id,en'}
S = requests.Session()
S.headers.update(H)


def listing(term, pages=4):
    out = {}
    for p in range(1, pages + 1):
        u = 'https://cookpad.com/id/cari/' + requests.utils.quote(term) + '?page=%d' % p
        try:
            r = S.get(u, timeout=30)
        except Exception as e:
            print('listing err', term, p, e)
            continue
        ids = re.findall(r'/id/resep/(\d+)', r.text)
        for i in ids:
            out.setdefault(i, term)
        time.sleep(0.4)
    return out


def detail(rid):
    u = 'https://cookpad.com/id/resep/' + rid
    for attempt in range(3):
        try:
            r = S.get(u, timeout=30)
            if r.status_code != 200:
                return {'id': rid, 'url': u, 'err': 'http%d' % r.status_code}
            t = r.text
            title = re.search(r'<title>(.*?)</title>', t, re.S)
            title = (title.group(1) if title else '').strip()
            og = re.search(r'property="og:image" content="([^"]+)"', t)
            # main photo variant 600x852 jpg (portrait, uncropped)
            main = re.findall(r'https://img-global\.cpcdn\.com/recipes/[0-9a-f]+/600x852cq80/[^"\\ ]+\.jpg', t)
            return {
                'id': rid, 'url': u, 'title': re.sub(r'\s+', ' ', title),
                'og': og.group(1) if og else None,
                'main': main[0] if main else None,
            }
        except Exception as e:
            time.sleep(1 + attempt)
    return {'id': rid, 'url': u, 'err': 'fetch'}


if __name__ == '__main__':
    cfg = json.loads(open(sys.argv[1], encoding='utf-8').read())
    terms = cfg['terms']
    pages = cfg.get('pages', 4)
    must = [w.lower() for w in cfg.get('must', [])]
    mustnot = [w.lower() for w in cfg.get('mustnot', [])]

    found = {}
    for t in terms:
        for i, src in listing(t, pages).items():
            found.setdefault(i, src)
    print('unique ids', len(found))

    with ThreadPoolExecutor(max_workers=8) as ex:
        rows = list(ex.map(detail, found.keys()))

    keep = []
    for r in rows:
        if 'err' in r:
            continue
        tl = r['title'].lower()
        if must and not any(m in tl for m in must):
            continue
        if any(m in tl for m in mustnot):
            continue
        keep.append(r)
    print('after title filter', len(keep), '/', len(rows))
    with open(cfg['out'], 'w', encoding='utf-8') as f:
        json.dump(keep, f, ensure_ascii=False, indent=1)
    for r in keep[:5]:
        print(' ', r['id'], r['title'][:80])
    print(' '.join(r['url'] for r in keep[:8]))
