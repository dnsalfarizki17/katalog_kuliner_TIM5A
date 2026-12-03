import requests, re, json
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
r = requests.get('https://cookpad.com/id/resep/15969319', headers={'User-Agent': UA}, timeout=30)
t = r.text
print('og', re.findall(r'property="og:image" content="([^"]+)"', t))
print('all cpcdn', len(re.findall(r'https://img-global\.cpcdn\.com/recipes/[^"\\ ]+', t)))
for u in list(dict.fromkeys(re.findall(r'https://img-global\.cpcdn\.com/recipes/[^"\\ ]+', t)))[:8]:
    print(' ', u)
m = re.search(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
if m:
    d = json.loads(m.group(1))
    print('ld keys', list(d.keys()))
    print('ld image', d.get('image'))
