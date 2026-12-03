import requests, re
u = 'https://www.google.com/search'
q = 'site:cookpad.com/id/resep "ayam cincane"'
uas = {
 'lynx': 'Lynx/2.8.9rel.1 libwww-FM/2.14 SSL-MM/1.4.1',
 'w3m': 'w3m/0.5.3',
 'old': 'Mozilla/4.0 (compatible; MSIE 6.0; Windows NT 5.1)',
 'android': 'Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/41.0.2272.96 Mobile Safari/537.36',
}
for k, ua in uas.items():
    try:
        r = requests.get(u, params={'q': q, 'num': 20, 'gbv': 1, 'hl': 'id'}, headers={'User-Agent': ua}, timeout=20)
        n = len(re.findall(r'/url\?q=', r.text))
        print(k, r.status_code, len(r.text), 'urllinks', n)
    except Exception as e:
        print(k, 'ERR', e)
