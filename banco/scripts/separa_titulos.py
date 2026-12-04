"""Separa do corpo o rótulo e o título do texto-base ("Texto 1 – Facebook", "Texto CB1A1-I"), que o extrator
juntava ao primeiro parágrafo ("Texto 1 – Facebook Vimos que o Vale do Silício...").

  python3 -I scripts/separa_titulos.py            # mostra o que mudaria
  python3 -I scripts/separa_titulos.py --aplicar  # grava em questoes.contexto e formatacao.contexto

Para cada texto-base, procura no PDF da prova as linhas com que ele começa: uma linha curta, sem pontuação no fim,
que forma sozinha o começo do texto (rótulo ou título), ganha uma quebra de parágrafo depois dela (no máximo duas
linhas: rótulo e título). Os parsers (cebraspe_parse, fgv_parse) já fazem isso nas extrações novas; este script
corrige o banco atual sem reconstruí-lo.
"""
import os, re, sqlite3, sys
import fitz

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(__file__))
from cebraspe_parse import e_cabecalho  # noqa: E402

TAG = re.compile(r'</?[ubi]>|\[ℓ\d+\]\s*')


def norm(s):
    return re.sub(r'\s+', ' ', TAG.sub('', s)).strip()


def linhas_pdf(doc, paginas):
    out = []
    for p in paginas:
        if 0 <= p < len(doc):
            for b in doc[p].get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    t = norm(''.join(s['text'] for s in l['spans']))
                    if t:
                        out.append(t)
    return out


def separa(ctx, linhas):
    """Devolve ctx com '\n\n' depois do rótulo/título, se o PDF mostrar que eles ocupam linhas próprias."""
    pos = 0
    for _ in range(2):
        par_fim = ctx.find('\n\n', pos)
        par = ctx[pos:par_fim if par_fim >= 0 else len(ctx)]
        np = norm(par)
        cand = [l for j, l in enumerate(linhas[:-1]) if np.startswith(l + ' ' + linhas[j + 1][:15]) and e_cabecalho(l, linhas[j + 1])]
        if not cand:
            break
        cab = max(cand, key=len)
        # posição, em ctx, do fim do cabeçalho (contando só os caracteres visíveis)
        k, vis = pos, 0
        alvo = len(cab)
        while k < len(ctx) and vis < alvo:
            m = TAG.match(ctx, k)
            if m:
                k = m.end(); continue
            if not (ctx[k].isspace() and (vis == 0 or ctx[k - 1].isspace())):
                vis += 1
            k += 1
        while k < len(ctx) and TAG.match(ctx, k) and TAG.match(ctx, k).group(0).startswith('</'):
            k = TAG.match(ctx, k).end()
        resto = ctx[k:].lstrip(' ')
        if not resto or resto.startswith('\n'):
            break
        ctx = ctx[:k].rstrip() + '\n\n' + resto
        pos = len(ctx[:k].rstrip()) + 2
    return ctx


def main():
    aplicar = '--aplicar' in sys.argv
    con = sqlite3.connect(os.path.join(BASE, 'data', 'questoes.db'))
    rows = con.execute("select id, contexto, fonte_pdf, pagina from questoes where coalesce(contexto,'') != ''").fetchall()
    fmt = dict(con.execute("select id, contexto from formatacao where coalesce(contexto,'') != ''"))
    docs, mud = {}, {}
    for i, ctx, pdf, pg in rows:
        p = pdf if os.path.isabs(pdf or '') else os.path.join(BASE, pdf or '')
        if not pdf or not os.path.exists(p):
            continue
        if p not in docs:
            docs[p] = fitz.open(p)
        pg = (pg or 1) - 1
        linhas = linhas_pdf(docs[p], range(pg - 2, pg + 1))
        for tab, c in (('questoes', ctx), ('formatacao', fmt.get(i))):
            if not c:
                continue
            novo = separa(c, linhas)
            if novo != c:
                mud[(tab, i)] = (c, novo)
    textos = {}
    for (tab, i), (a, b) in mud.items():
        textos.setdefault(b.split('\n\n')[0][:60] + ' | ' + b.split('\n\n')[1][:40], []).append(f'{tab}:{i}')
    for k, v in sorted(textos.items()):
        print(f'{len(v):3d}  {k}')
    print(f'\n{len(mud)} campos em {len(textos)} textos')
    if aplicar:
        for (tab, i), (a, b) in mud.items():
            con.execute(f'update {tab} set contexto=? where id=?', (b, i))
        con.commit()
        print('gravado')


if __name__ == '__main__':
    main()
