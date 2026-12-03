import requests, re, base64
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
q = 'site:cookpad.com/id/resep "ayam cincane"'
r = requests.get('https://www.bing.com/search', params={'q': q, 'count': 30}, headers={'User-Agent': UA, 'Accept-Language': 'id,en'}, timeout=25)
print(r.status_code, len(r.text))
us = re.findall(r'&u=a1([A-Za-z0-9_\-=]+)', r.text)
print('u params', len(us))
for u in us[:6]:
    s = u
    s += '=' * (-len(s) % 4)
    try:
        print(base64.urlsafe_b64decode(s)[:120])
    except Exception as e:
        print('err', e)
print(re.findall(r'<title>(.*?)</title>', r.text)[:1])
