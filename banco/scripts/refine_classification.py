"""Suaviza a classificação usando a ordem da prova: questões vizinhas costumam ser da mesma matéria.
Questões sem matéria ou com confiança baixa herdam a matéria quando as vizinhas confiáveis concordam."""
import sqlite3, sys
sys.path.insert(0, 'scripts')
from classify import TOPICOS, _score, norm

con = sqlite3.connect('data/questoes.db')
rows = con.execute("select id, fonte_pdf, numero, materia, conf_classificacao, enunciado, contexto, alternativas from questoes order by fonte_pdf, numero").fetchall()
por_prova = {}
for r in rows:
    por_prova.setdefault(r[1], []).append(r)
mud = 0
for pdf, qs in por_prova.items():
    conf = [(i, q[3]) for i, q in enumerate(qs) if q[4] in ('alta', 'media') and q[3] != 'Não classificada']
    for i, q in enumerate(qs):
        if q[4] in ('alta', 'media') and q[3] != 'Não classificada':
            continue
        prev = next(((j, m) for j, m in reversed(conf) if j < i), None)
        nxt = next(((j, m) for j, m in conf if j > i), None)
        nova, c = None, None
        if prev and nxt and prev[1] == nxt[1] and nxt[0] - prev[0] <= 12:
            nova, c = prev[1], 'media'
        elif prev and nxt and q[3] in (prev[1], nxt[1]):
            nova, c = q[3], 'media'
        elif prev and not nxt and i - prev[0] <= 3:
            nova, c = prev[1], 'baixa'
        elif nxt and not prev and nxt[0] - i <= 3:
            nova, c = nxt[1], 'baixa'
        if nova and (nova != q[3] or c != q[4]):
            topico = None
            if nova in TOPICOS:
                t = ' ' + norm(' '.join(x or '' for x in q[5:8])) + ' '
                ts = {k: _score(t, v) for k, v in TOPICOS[nova].items()}
                b = max(ts.items(), key=lambda x: x[1])
                topico = b[0] if b[1] > 0 else None
            con.execute("update questoes set materia=?, conf_classificacao=?, topico=? where id=?", (nova, c, topico, q[0]))
            mud += 1
con.commit()
print('reclassificadas:', mud)
