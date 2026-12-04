"""Busca no banco as questões de Português ligadas a um tema, para escrever o material de estudo.

  python3 -I scripts/estudo_busca.py '<regex>' [--max 60] [--materia "Língua Portuguesa"] [--texto]

O regex (Python, sem diferença de maiúsculas) é testado na explicação (lotes *.resultado.json) e no enunciado,
como faz scripts/estudo.py ao ligar as questões ao material. Imprime a contagem por banca e, para cada questão,
id, banca, ano, formato, gabarito, enunciado e explicação. Com --texto, mostra também o trecho do texto-base.
"""
import argparse, glob, json, os, re, sqlite3

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('regex')
    ap.add_argument('--max', type=int, default=60)
    ap.add_argument('--materia', default='Língua Portuguesa')
    ap.add_argument('--texto', action='store_true')
    a = ap.parse_args()
    R = re.compile(a.regex, re.I)
    expl = {}
    for f in glob.glob(os.path.join(BASE, 'data', 'lotes', '*.resultado.json')):
        for x in json.load(open(f)):
            expl[x['id']] = x.get('explicacao') or ''
    con = sqlite3.connect(os.path.join(BASE, 'data', 'questoes.db'))
    rows = con.execute('select id, banca, ano, formato, gabarito, enunciado, alternativas, contexto from questoes '
                       'where materia=? and coalesce(anulada,0)=0 order by ano desc', (a.materia,)).fetchall()
    hits = [r for r in rows if R.search(expl.get(r[0], '')) or R.search(r[5] or '')]
    por = {}
    for r in hits:
        por[r[1]] = por.get(r[1], 0) + 1
    print(f'{len(hits)} questões:', ', '.join(f'{k} {v}' for k, v in sorted(por.items(), key=lambda x: -x[1])))
    for r in hits[:a.max]:
        i, banca, ano, fmt, gab, en, alts, ctx = r
        print(f'\n[{i}] {banca} {ano} {fmt} gabarito {gab}')
        print('  Enunciado:', (en or '').replace('\n', ' ')[:600])
        if alts:
            try:
                for k, v in json.loads(alts).items():
                    print(f'  ({k}) {str(v)[:200]}')
            except Exception:
                pass
        print('  Explicação:', expl.get(i, '').replace('\n', ' ')[:700])
        if a.texto and ctx:
            print('  Texto-base:', ctx.replace('\n', ' ')[:500])


if __name__ == '__main__':
    main()
