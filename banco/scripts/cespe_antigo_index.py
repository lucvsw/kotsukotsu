"""Indexa o arquivo antigo do Cespe (cespe.unb.br/concursos/_antigos): para cada concurso, lista (link, descrição)."""
import re, json, time, html, urllib.request, urllib.parse, os
BASE = 'http://www.cespe.unb.br/concursos/'
OUT = 'raw/cespe_antigo_index.json'
def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40).read().decode('latin-1')
    except Exception as e:
        print('ERR', u, e, flush=True); return ''
idx = json.load(open(OUT)) if os.path.exists(OUT) else {}
lst = get(BASE + '_antigos/default.asp') + get(BASE)
slugs = set()
for h in re.findall(r'href="([^"]+)"', lst):
    h = h.replace('../', '').replace('./', '').strip('/')
    if re.fullmatch(r'(_antigos/)?(\d{4}/)?[A-Za-z0-9_]+', h) and not re.search(r'default|interacao|faq|avaliacao|vestibular|pas$|cespe$|colaboradores|^concursos$|provas|cursos|profissio|eventos|cebraspe', h, re.I):
        slugs.add(h)
print(len(slugs), 'concursos', flush=True)
for i, s in enumerate(sorted(slugs)):
    if s in idx:
        continue
    url = BASE + s + '/'
    t = get(url)
    links = []
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S | re.I):
        href, txt = m.group(1).strip(), html.unescape(re.sub(r'<[^>]+>', ' ', m.group(2)))
        txt = re.sub(r'\s+', ' ', txt).strip()
        if re.search(r'\.pdf$', href, re.I):
            links.append([urllib.parse.urljoin(url, href), txt])
    title = re.search(r'<title>(.*?)</title>', t, re.S | re.I)
    idx[s] = {'title': html.unescape(title.group(1)).strip() if title else '', 'links': links}
    if i % 25 == 0:
        json.dump(idx, open(OUT, 'w'), ensure_ascii=False); print(i, flush=True)
    time.sleep(0.4)
json.dump(idx, open(OUT, 'w'), ensure_ascii=False)
print('done', sum(len(v['links']) for v in idx.values()), 'pdfs')
