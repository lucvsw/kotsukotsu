"""Indexa os PDFs publicados em conhecimento.fgv.br/concursos (todas as páginas e subpáginas)."""
import re, sys, time, json, urllib.request, os
out = sys.argv[1]
BASE = 'https://conhecimento.fgv.br'
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')
    except Exception as ex:
        print('ERR', url, ex, flush=True); return ''
slugs = set()
for p in range(0, 15):
    h = get(f'{BASE}/concursos?page={p}')
    new = set(re.findall(r'href="/concursos/([a-z0-9_-]+)"', h))
    if not new - slugs and p > 0:
        break
    slugs |= new
    time.sleep(0.4)
print(len(slugs), 'concursos', flush=True)
idx = {}
for s in sorted(slugs):
    h = get(f'{BASE}/concursos/{s}')
    subs = sorted(set(re.findall(rf'href="(/concursos/{s}/\d+)"', h)))
    pdfs = set(re.findall(r'href="([^"]+\.pdf)"', h))
    title = re.search(r'<title>(.*?)</title>', h, re.S)
    for sub in subs:
        time.sleep(0.3)
        pdfs |= set(re.findall(r'href="([^"]+\.pdf)"', get(BASE + sub)))
    pdfs = [x if x.startswith('http') else BASE + x for x in pdfs if 'aviso-de' not in x and 'termos-de-uso' not in x]
    idx[s] = {'title': title.group(1).strip() if title else '', 'pdfs': sorted(pdfs)}
    time.sleep(0.3)
json.dump(idx, open(out, 'w'), ensure_ascii=False, indent=1)
print('done', sum(len(v['pdfs']) for v in idx.values()), 'pdfs')
