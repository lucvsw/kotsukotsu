"""Descarta análises (ia_resultados) cujas questões mudaram de conteúdo desde que foram analisadas.
Compara a entrada do lote (o que foi analisado) com o banco atual: enunciado, gabarito, alternativas e o
início do texto-base (ignorando parágrafos, marcadores [ℓN] e espaços). Uso: python3 -I scripts/invalidar_mudados.py [--aplicar]"""
import glob, json, re, sqlite3, sys
def norm(t):
    t = re.sub(r'\[ℓ\d+\]', ' ', t or '')
    t = re.sub(r'</?[ub]>', '', t)  # marcação de sublinhado/negrito não muda o conteúdo
    return re.sub(r'\W+', ' ', t).strip().lower()
con = sqlite3.connect('data/questoes.db')
atual = {r[0]: r[1:] for r in con.execute('select id, enunciado, gabarito, alternativas, contexto from questoes')}
feitos = {r[0] for r in con.execute('select id from ia_resultados')}
mudou = []
for f in sorted(glob.glob('data/lotes/*.json')):
    if f.endswith('.resultado.json'):
        continue
    d = json.load(open(f))
    for q in d['questoes']:
        if q['id'] not in feitos:
            continue
        a = atual.get(q['id'])
        motivo = None
        if a is None:
            motivo = 'questão não existe mais'
        else:
            ctx_lote = norm(d['textos'].get(q['texto'], '') if q['texto'] else '')
            if norm(a[0]) != norm(q['enunciado']):
                motivo = 'enunciado'
            elif (a[1] or None) != (q['gabarito'] or None):
                motivo = f"gabarito {q['gabarito']} -> {a[1]}"
            elif norm(json.dumps(json.loads(a[2]) if a[2] else None, ensure_ascii=False)) != norm(json.dumps(q['alternativas'], ensure_ascii=False)):
                motivo = 'alternativas'
            elif ctx_lote[:120] and ctx_lote[:120] not in norm(a[3]) and norm(a[3])[:120] not in ctx_lote:
                motivo = 'texto-base'  # nem o antigo contém o atual (ex.: só tirou instruções) nem o contrário
        if motivo:
            mudou.append((q['id'], motivo, f.split('/')[-1]))
for m in mudou:
    print(*m, sep=' | ')
print(len(mudou), 'análises afetadas')
if '--aplicar' in sys.argv:
    con.executemany('delete from ia_resultados where id=?', [(m[0],) for m in mudou])
    con.commit()
    print('removidas de ia_resultados; voltam para a fila na próxima exportação')
