"""Baixa os detalhes (cargos + arquivos) de todos os concursos do Cebraspe via API pública."""
import json, sys, time, urllib.request, os
flat, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
evs = json.load(open(flat))
for i, e in enumerate(evs):
    fn = os.path.join(outdir, e['url'] + '.json')
    if os.path.exists(fn):
        continue
    req = urllib.request.Request('https://apis.cebraspe.org.br/cebraspe/eventos/' + e['url'], headers={'User-Agent': 'Mozilla/5.0'})
    try:
        data = urllib.request.urlopen(req, timeout=30).read()
        open(fn, 'wb').write(data)
    except Exception as ex:
        print('ERR', e['url'], ex, flush=True)
    time.sleep(0.4)
    if i % 50 == 0:
        print(i, flush=True)
print('done')
