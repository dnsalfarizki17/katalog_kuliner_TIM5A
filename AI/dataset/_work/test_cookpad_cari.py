import requests, re, json
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
for term in ['ayam cincane', 'amplang', 'kuku macan', 'nasi kuning']:
    u = 'https://cookpad.com/id/cari/' + requests.utils.quote(term)
    r = requests.get(u, headers={'User-Agent': UA, 'Accept-Language': 'id'}, timeout=30)
    ids = re.findall(r'/id/resep/(\d+)', r.text)
    uniq = list(dict.fromkeys(ids))
    print(term, r.status_code, len(r.text), 'recipes', len(uniq), uniq[:10])
