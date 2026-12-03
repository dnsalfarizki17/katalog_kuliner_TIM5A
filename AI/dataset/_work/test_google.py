import requests, re, sys
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
     'Accept-Language': 'id-ID,id;q=0.9,en;q=0.8'}
q = 'site:cookpad.com/id/resep "ayam cincane"'
r = requests.get('https://www.google.com/search', params={'q': q, 'num': 20, 'hl': 'id'}, headers=h, timeout=25)
print(r.status_code, len(r.text))
print('url=q links:', len(re.findall(r'/url\?q=https?://', r.text)))
print('http links:', len(re.findall(r'href="/url\?q=', r.text)))
print(r.text[:400].replace('\n', ' '))
