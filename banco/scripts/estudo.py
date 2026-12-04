"""Gera o material de estudo do app (ambiente Estudar) a partir de banco/data/estudo/.

  python3 -I scripts/estudo.py     (de dentro de banco/)

Entrada: banco/data/estudo/<materia>.verbetes.json (catálogo: slug, tópico, título, expressões que viram link)
         banco/data/estudo/<materia>/<slug>.md (material pronto, com cabeçalho entre linhas ---)
Saída:   app/data/estudo/index.json (só os verbetes com material) e app/data/estudo/<slug>.json
As questões ligadas a um verbete são as da matéria cuja explicação ou enunciado casa com `questoes_regex`
(cabeçalho do .md) ou, sem ele, com as expressões do catálogo; com `questoes_topico`, entram também todas as do tópico.
"""
import glob, json, os, re, sqlite3

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, 'data', 'estudo')
OUT = os.path.join(os.path.dirname(BASE), 'app', 'data', 'estudo')


def cabecalho(t):
    m = re.match(r'---\n(.*?)\n---\n', t, re.S)
    if not m:
        raise SystemExit('material sem cabeçalho ---')
    meta = dict(l.split(': ', 1) for l in m.group(1).splitlines() if ': ' in l)
    return meta, t[m.end():].strip()


def main():
    con = sqlite3.connect(os.path.join(BASE, 'data', 'questoes.db'))
    expl = {}
    for f in glob.glob(os.path.join(BASE, 'data', 'lotes', '*.resultado.json')):
        for x in json.load(open(f)):
            expl[x['id']] = x.get('explicacao') or ''
    os.makedirs(OUT, exist_ok=True)
    indice = []
    for cat in sorted(glob.glob(os.path.join(SRC, '*.verbetes.json'))):
        c = json.load(open(cat))
        mat = c['materia']
        qs = con.execute('select id, enunciado, topico from questoes where materia=? and coalesce(anulada,0)=0', (mat,)).fetchall()
        pasta = os.path.join(SRC, os.path.basename(cat).split('.')[0])
        for v in c['verbetes']:
            p = os.path.join(pasta, v['slug'] + '.md')
            if not os.path.exists(p):
                continue
            meta, md = cabecalho(open(p, encoding='utf-8').read())
            rx = meta.get('questoes_regex') or '|'.join(re.escape(e) for e in v['expressoes'])
            R = re.compile(rx, re.I)
            top = meta.get('questoes_topico')  # opcional: liga também todas as questões deste tópico
            ids = [i for i, en, tp in qs if (top and tp == top) or R.search(expl.get(i, '')) or R.search(en or '')]
            item = {'slug': v['slug'], 'materia': mat, 'topico': v['topico'], 'titulo': meta.get('titulo', v['titulo']),
                    'resumo': meta.get('resumo', ''), 'tempo': meta.get('tempo', ''), 'expressoes': v['expressoes'], 'n': len(ids)}
            indice.append(item)
            json.dump(dict(item, md=md, questoes=ids), open(os.path.join(OUT, v['slug'] + '.json'), 'w'), ensure_ascii=False)
            print(v['slug'], len(md), 'caracteres,', len(ids), 'questões')
    json.dump(indice, open(os.path.join(OUT, 'index.json'), 'w'), ensure_ascii=False)
    print(len(indice), 'materiais em', OUT)


if __name__ == '__main__':
    main()
