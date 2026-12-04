"""Baixa uma lista de PDFs [(destino, url)] com pausa entre downloads; pula os já baixados; valida cabeçalho %PDF."""
import json, os, sys, time, urllib.request, urllib.parse
lst = json.load(open(sys.argv[1]))
ok = bad = 0
for dest, url in lst:
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        ok += 1; continue
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    u = urllib.parse.quote(url, safe=':/?=&%')
    try:
        data = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
        if data[:4] != b'%PDF':
            print('NAO-PDF', url, flush=True); bad += 1; continue
        open(dest, 'wb').write(data); ok += 1
    except Exception as e:
        print('ERR', url, e, flush=True); bad += 1
    time.sleep(0.5)
print('ok', ok, 'falhas', bad)
