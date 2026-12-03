import requests, re
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
H = {'User-Agent': UA, 'Accept-Language': 'id,en'}

def probe(name, url, pat):
    try:
        r = requests.get(url, headers=H, timeout=30)
        hits = re.findall(pat, r.text)
        hits = list(dict.fromkeys(hits))
        print(f"{name:14s} {r.status_code} len={len(r.text):7d} hits={len(hits)} {hits[:5]}")
    except Exception as e:
        print(f"{name:14s} ERR {type(e).__name__} {str(e)[:80]}")

probe('cookpad-p2', 'https://cookpad.com/id/cari/ayam%20cincane?page=2', r'/id/resep/(\d+)')
probe('yummy-search', 'https://www.yummy.co.id/search?q=amplang', r'href="(https://www\.yummy\.co\.id/[^"]*resep[^"]*)"')
probe('yummy-cari', 'https://www.yummy.co.id/resep?q=amplang', r'href="(https://www\.yummy\.co\.id/[^"]*resep[^"]*)"')
probe('brilio-search', 'https://www.briliofood.net/search?q=amplang', r'href="(https://www\.briliofood\.net/[^"]+)"')
probe('kompas-tag', 'https://www.kompas.com/tag/amplang', r'href="(https://www\.kompas\.com/[^"]+/read/[^"]+)"')
probe('detik-search', 'https://www.detik.com/search/searchall?query=amplang', r'href="(https://[^"]*detik\.com/[^"]+)"')
probe('tribun-search', 'https://www.tribunnews.com/search?q=amplang', r'href="(https://[^"]*tribunnews\.com/[^"]+)"')
