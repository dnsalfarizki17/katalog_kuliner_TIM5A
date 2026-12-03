import requests, re, html
q = 'site:cookpad.com/id/resep "ayam cincane"'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'

def test(name, url, params, pat):
    try:
        r = requests.get(url, params=params, headers={'User-Agent': UA, 'Accept-Language': 'id,en'}, timeout=25)
        found = re.findall(pat, r.text)
        print(name, r.status_code, len(r.text), 'hits', len(found), found[:4])
    except Exception as e:
        print(name, 'ERR', type(e).__name__, e)

test('ddg-html', 'https://html.duckduckgo.com/html/', {'q': q}, r'uddg=([^&"]+)')
test('mojeek', 'https://www.mojeek.com/search', {'q': q}, r'<a class="ob" href="([^"]+)"')
test('brave', 'https://search.brave.com/search', {'q': q}, r'href="(https?://[^"]+)"')
test('startpage', 'https://www.startpage.com/sp/search', {'query': q}, r'<a[^>]+href="(https?://[^"]+)"')
test('search.marcia', 'https://search.marcia.dev/', {'q': q}, r'(https?://[^"]+)')
