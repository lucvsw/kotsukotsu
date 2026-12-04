"""Confere a forma de um material de estudo antes de publicar.

  python3 -I scripts/estudo_checar.py data/estudo/lingua-portuguesa/<slug>.md [...]

Verifica: cabeçalho completo; regex que compila e liga questões; títulos ## com o kanji permitido;
ordem das etapas; toda pergunta ?? com resposta =>; nenhum caractere japonês fora dos títulos;
item que aponte para um lugar do texto original ("linha 3", "segundo parágrafo"); nada de "$" (o app lê como moeda), de listas numeradas "1." nem de travessão como pausa (—).
"""
import os, re, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KANJI = {'問い', '練り上げ', '一歩', '変式', '手本', '誤解', '守破離', 'まとめ'}
ORDEM = ['問い', '練り上げ', '一歩', '手本', '誤解', '守破離', 'まとめ']
LOCAL = re.compile(r'\blinhas? \d|\(R\. ?\d|\b(primeiro|segundo|terceiro|quarto|quinto|último|penúltimo) (período|parágrafo)\b'
                   r'|\b(início|final|fim) do texto\b|\btexto \d|\btexto [A-Z]{1,3}\d|\b(do|no) texto (I|II|III)\b', re.I)
JP = re.compile(r'[぀-ヿ㐀-鿿]')


def checar(p):
    erros, avisos = [], []
    t = open(p, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', t, re.S)
    if not m:
        return [f'{p}: sem cabeçalho ---'], []
    meta = dict(l.split(': ', 1) for l in m.group(1).splitlines() if ': ' in l)
    for k in ('slug', 'materia', 'topico', 'titulo', 'resumo', 'tempo', 'questoes_regex'):
        if not meta.get(k):
            erros.append(f'cabeçalho sem "{k}"')
    if meta.get('slug') and meta['slug'] != os.path.basename(p)[:-3]:
        erros.append('slug diferente do nome do arquivo')
    try:
        re.compile(meta.get('questoes_regex', ''), re.I)
    except re.error as e:
        erros.append(f'questoes_regex inválido: {e}')
    corpo = t[m.end():]
    etapas = []
    for linha in corpo.splitlines():
        h = re.match(r'^(#{2,3})\s+(.+)$', linha)
        if h:
            j = re.match(r'^([^\x00-\x7FÀ-ÿ]+?)(?:\s\d+)?\s·\s(.+)$', h.group(2))
            if j:
                if j.group(1) not in KANJI:
                    erros.append(f'kanji não previsto no título: {linha}')
                elif h.group(1) == '##':
                    etapas.append(j.group(1))
            elif JP.search(linha):
                erros.append(f'título com japonês fora do formato "kanji · Título": {linha}')
            elif h.group(1) == '##' and h.group(2) != 'Fontes':
                avisos.append(f'título ## sem kanji: {linha}')
            continue
        if JP.search(linha):
            erros.append(f'japonês fora dos títulos: {linha[:80]}')
        if re.match(r'^\s*\d+[.)]\s', linha):
            erros.append(f'lista numerada (use "**Passo 1.**" ou "- "): {linha[:60]}')
        if '***' in linha or any('*' in b for b in re.findall(r'\*\*(.+?)\*\*', linha)):
            erros.append(f'itálico dentro de negrito (o app não lê): {linha[:60]}')
        if '$' in linha:
            erros.append(f'"$" no texto: {linha[:60]}')
        if LOCAL.search(linha):
            avisos.append(f'item que remete a lugar de um texto que o leitor não vê (traga o trecho): {linha[:80]}')
        if '—' in linha and not linha.lstrip().startswith('|'):
            avisos.append(f'travessão (—), prefira vírgula, dois-pontos ou parênteses: {linha[:70]}')
    seq = [e for e in etapas if e in ORDEM]
    unicos = list(dict.fromkeys(seq))
    if unicos != [e for e in ORDEM if e in unicos]:
        erros.append(f'etapas fora de ordem: {unicos}')
    for e in ORDEM:
        if e not in unicos:
            erros.append(f'falta a etapa {e}')
    blocos = re.split(r'\n\s*\n', corpo)
    for b in blocos:
        b = b.strip()
        if b.startswith('??') and not re.search(r'\n=>\s?\S', b):
            erros.append(f'pergunta sem resposta "=>" na linha seguinte: {b[:70]}')
        if b.startswith('=>'):
            erros.append(f'resposta "=>" separada da pergunta por linha em branco: {b[:60]}')
    n = len(corpo)
    if n < 12000:
        avisos.append(f'material curto ({n} caracteres); o de advérbio tem ~22 mil')
    return [f'{p}: {e}' for e in erros], [f'{p}: {a}' for a in avisos]


if __name__ == '__main__':
    tot = 0
    for p in sys.argv[1:]:
        e, a = checar(p)
        for x in e:
            print('ERRO', x)
        for x in a:
            print('aviso', x)
        tot += len(e)
        if not e:
            print('ok', p)
    sys.exit(1 if tot else 0)
