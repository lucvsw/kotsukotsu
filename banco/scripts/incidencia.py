"""Mapa de incidência de uma matéria a partir das análises (ia_resultados).

Uso: python3 -I scripts/incidencia.py "Língua Portuguesa" [saida.md]

Conta, por tópico fino: questões, peso relativo, recorte por banca e por período (antes/depois de 2020),
os moldes (como o tema é cobrado) mais frequentes e o tipo de cobrança. Também lista as questões com
gabarito contestado ("nao") ou duvidoso ("incerto"), para o app sinalizar.
"""
import json
import sqlite3
import sys
from collections import Counter, defaultdict

materia = sys.argv[1] if len(sys.argv) > 1 else 'Língua Portuguesa'
import re, unicodedata  # noqa: E401
_slug = re.sub(r'[^a-z0-9]+', '_', unicodedata.normalize('NFKD', materia).encode('ascii', 'ignore').decode().lower()).strip('_')
saida = sys.argv[2] if len(sys.argv) > 2 else f"data/incidencia_{_slug}.md"

con = sqlite3.connect('data/questoes.db')
linhas = []
for qid, res, banca, ano, formato, anulada, concurso in con.execute(
        'select r.id, r.resultado, q.banca, q.ano, q.formato, q.anulada, q.concurso '
        'from ia_resultados r join questoes q on q.id = r.id'):
    try:
        r = json.loads(res)
    except Exception:
        continue
    mt = r.get('materia_topico') or ''
    if not mt.startswith(materia + ' >'):
        continue
    linhas.append({'id': qid, 'topico': mt.split(' > ', 1)[1], 'molde': r.get('molde') or '',
                   'tipo': r.get('tipo_cobranca') or '', 'gab': r.get('gabarito_confere') or '',
                   'obs': r.get('observacao') or '', 'banca': banca or '?', 'ano': ano or 0,
                   'formato': formato, 'anulada': anulada, 'concurso': concurso})

n = len(linhas)
por_topico = defaultdict(list)
for l in linhas:
    por_topico[l['topico']].append(l)
bancas = sorted({l['banca'] for l in linhas})
tot_banca = Counter(l['banca'] for l in linhas)
recente = lambda l: l['ano'] >= 2020
tot_rec = sum(recente(l) for l in linhas)
concursos = len({l['concurso'] for l in linhas})


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else '–'


out = [f'# Mapa de incidência: {materia}', '',
       f'Base: {n} questões analisadas, de {concursos} concursos '
       f"({', '.join(f'{b}: {tot_banca[b]}' for b in bancas)}; {tot_rec} de 2020 em diante).",
       'O peso de cada tópico é a fração das questões da matéria. Nas colunas por banca, a porcentagem é '
       'sobre o total daquela banca, para comparar o perfil de cada uma.', '',
       '## Peso dos tópicos', '',
       '| Tópico | Questões | Peso | ' + ' | '.join(bancas) + ' | 2020+ |',
       '|---|---:|---:|' + '---:|' * len(bancas) + '---:|']
for top, ls in sorted(por_topico.items(), key=lambda kv: -len(kv[1])):
    cb = Counter(l['banca'] for l in ls)
    rec = sum(recente(l) for l in ls)
    out.append(f'| {top} | {len(ls)} | {pct(len(ls), n)} | '
               + ' | '.join(pct(cb[b], tot_banca[b]) for b in bancas) + f' | {pct(rec, tot_rec)} |')

out += ['', '## Como cada tópico é cobrado', '',
        'Os moldes mais frequentes de cada tópico (quantas questões seguem aquele padrão) e o tipo de cobrança '
        'predominante.', '']
for top, ls in sorted(por_topico.items(), key=lambda kv: -len(kv[1])):
    out.append(f'### {top} ({len(ls)} questões, {pct(len(ls), n)})')
    out.append('')
    tipos = Counter(l['tipo'] for l in ls if l['tipo'])
    if tipos:
        out.append('Tipo de cobrança: ' + '; '.join(f'{t} ({c})' for t, c in tipos.most_common(3)) + '.')
        out.append('')
    for molde, c in Counter(l['molde'] for l in ls if l['molde']).most_common(6):
        cb = Counter(l['banca'] for l in ls if l['molde'] == molde)
        out.append(f"- {molde}: {c} ({', '.join(f'{b} {cb[b]}' for b in bancas if cb[b])})")
    out.append('')

prob = [l for l in linhas if l['gab'] in ('nao', 'incerto') and not l['anulada']]
out += ['## Gabaritos contestados ou duvidosos', '',
        f"{sum(l['gab'] == 'nao' for l in prob)} com gabarito que não se sustenta e "
        f"{sum(l['gab'] == 'incerto' for l in prob)} duvidosos (fora as anuladas). O app deve avisar ao mostrar essas questões.", '']
for l in sorted(prob, key=lambda l: (l['gab'] != 'nao', l['id'])):
    out.append(f"- **{l['gab']}** `{l['id']}` ({l['topico']}): {l['obs'][:220]}")
open(saida, 'w').write('\n'.join(out) + '\n')
print(f'{n} questões, {len(por_topico)} tópicos -> {saida}')
