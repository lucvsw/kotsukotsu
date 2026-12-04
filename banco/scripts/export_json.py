"""Exporta data/questoes.db para data/questoes.json (formato para o app)."""
import json, sqlite3
con = sqlite3.connect('data/questoes.db'); con.row_factory = sqlite3.Row
out = []
for r in con.execute('select * from questoes order by banca, concurso, fonte_pdf, numero'):
    d = dict(r)
    d['alternativas'] = json.loads(d['alternativas']) if d['alternativas'] else None
    d['flags'] = json.loads(d['flags']) if d['flags'] else []
    out.append(d)
json.dump(out, open('data/questoes.json', 'w'), ensure_ascii=False)
print(len(out), 'questões exportadas')
