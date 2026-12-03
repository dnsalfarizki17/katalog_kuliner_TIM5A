import requests
u = 'https://www.google.com/search'
q = 'site:cookpad.com/id/resep "ayam cincane"'
s = requests.Session()
s.headers.update({'User-Agent': 'Lynx/2.8.9rel.1 libwww-FM/2.14 SSL-MM/1.4.1', 'Accept': 'text/html'})
s.cookies.set('CONSENT', 'YES+cb', domain='.google.com')
r = s.get(u, params={'q': q, 'num': 20, 'gbv': 1, 'hl': 'en'}, timeout=20)
print(r.status_code, len(r.text))
print(r.text[:2400])
