import requests, re
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
for u in ['https://cookpad.com/id/resep/15969319',
          'https://www.yummy.co.id/resep/ayam-cincane',
          'https://kaltimfaktual.co/resep-ayam-cincane-menu-khas-samarinda-yang-hampir-punah/']:
    try:
        r = requests.get(u, headers={'User-Agent': UA, 'Accept-Language': 'id,en'}, timeout=25)
        print(u, r.status_code, len(r.text))
        for p in ['og:image', 'twitter:image']:
            m = re.findall(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']+)' % p, r.text)
            print('  ', p, m[:2])
    except Exception as e:
        print(u, 'ERR', type(e).__name__, str(e)[:120])
