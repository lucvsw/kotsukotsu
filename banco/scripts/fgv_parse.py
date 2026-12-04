"""Extrai questões de múltipla escolha (A–E) de cadernos da FGV (duas colunas, número da questão sozinho na linha).

parse_prova(pdf) -> list[dict] com numero, enunciado, alternativas{A..E}, secao, pagina, flags
parse_gabarito(pdf) -> dict titulo_da_prova -> {numero: letra | 'X'}
"""
import re
import sys
import json
import fitz

sys.path.insert(0, __import__('os').path.dirname(__file__))
from cebraspe_parse import CTRL, regioes, juntar_regioes, limpa_paragrafos, titulo_aberto  # noqa: E402

FOOT = re.compile(r'Tipo\s+\w+\s*[–-]\s*Página|Página\s+\d+|^FGV$|^Realização$|EDITAL\s+\d+|^\d+$', re.I)
ALT = re.compile(r'^\(([A-E])\)\s*(.*)$')


def _texto_marcado(spans, finos):
    """Texto da linha com <u>...</u> nos trechos sublinhados (fio fino logo abaixo da linha de base)
    e <b>...</b> nos trechos em negrito quando a linha mistura negrito e texto normal."""
    chars = []
    for sp in spans:
        b = 'Bold' in sp['font'] or 'bold' in sp['font'] or bool(sp['flags'] & 16)
        for ch in sp.get('chars', []):
            x0, _, x1, y1 = ch['bbox']
            cx = (x0 + x1) / 2
            u = any(r.x0 - 1 <= cx <= r.x1 + 1 and y1 - 3 <= r.y0 <= y1 + 3 for r in finos)
            chars.append([ch['c'], u, b])
    if not chars:
        return ''
    misto = len({c[2] for c in chars if c[0].strip()}) > 1
    for c in chars:
        if not c[0].strip():
            c[1] = c[2] = None  # espaço herda o estado do vizinho
    for k in range(len(chars)):
        if chars[k][1] is None:
            chars[k][1] = chars[k - 1][1] if k and chars[k - 1][1] is not None else False
            chars[k][2] = chars[k - 1][2] if k and chars[k - 1][2] is not None else False
    runs = []
    for c, u, b in chars:
        b = b and misto
        if runs and runs[-1][1] == u and runs[-1][2] == b:
            runs[-1][0] += c
        else:
            runs.append([c, u, b])
    out = ''
    for t, u, b in runs:
        core = t.strip()
        if not core or re.fullmatch(r'\(?[A-E0-9]{1,3}\)?[.)]?', core):
            out += t; continue
        lead, trail = t[:len(t) - len(t.lstrip())], t[len(t.rstrip()):]
        if b:
            core = '<b>' + core + '</b>'
        if u:
            core = '<u>' + core + '</u>'
        out += lead + core + trail
    return out.replace('</u> <u>', ' ').replace('</b> <b>', ' ')


def _lines(page):
    W, H = page.rect.width, page.rect.height
    mid = W / 2
    finos = [d['rect'] for d in page.get_drawings() if d['rect'].height < 2 and 3 < d['rect'].width < 250]
    rows = []
    for b in page.get_text('rawdict')['blocks']:
        for l in b.get('lines', []):
            for sp in l['spans']:
                sp['text'] = ''.join(c['c'] for c in sp.get('chars', []))
            spans = [s for s in l['spans'] if s['text'].strip()]
            if not spans:
                continue
            x0 = spans[0]['bbox'][0]
            y0 = l['bbox'][1]
            text = re.sub(r'[ \xa0]{2,}', ' ', _texto_marcado(l['spans'], finos).replace('\xa0', ' ')).strip()
            size = max(s['size'] for s in spans)
            bold = any('Bold' in s['font'] or 'bold' in s['font'] for s in spans)
            if (y0 < 0.06 * H or y0 > 0.94 * H) and not re.fullmatch(r'\d{1,3}', text):
                continue
            col = 0 if x0 < mid - 5 else 1
            rows.append([col, round(y0, 1), x0, text, size, bold, l['bbox'][3]])
    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    merged = []
    for r in rows:
        if merged and merged[-1][0] == r[0] and abs(merged[-1][1] - r[1]) < 2.5:
            merged[-1][3] += ' ' + r[3]
            merged[-1][5] = merged[-1][5] or r[5]
            merged[-1][6] = max(merged[-1][6], r[6])
        else:
            merged.append(r)
    return merged


LINGUA = re.compile(r'portugu|l[íi]ngua|ingl[eê]s|espanhol|interpreta|reda[cç][aã]o|compreens', re.I)
CAPA = re.compile(r'folha de respostas|cart[aã]o[- ]resposta|caderno de (quest|prova)|fiscal de sala|sua prova|'
                  r'informa[cç][oõ]es gerais|n[aã]o ser[aá] permitido|tempo de dura', re.I)
NUMEROS = {'duas': 2, 'dois': 2, 'três': 3, 'tres': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7, 'oito': 8,
           'nove': 9, 'dez': 10, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8,
           'nine': 9, 'ten': 10}
_Q = '|'.join(NUMEROS)
QUANTAS = re.compile(r'(?<!\w)(?:[àa]s|os)\s+(\d{1,2}|' + _Q + r')\s+(?:próximas|seguintes)\s+quest|'
                     r'\bnext\s+(\d{1,2}|' + _Q + r')\s+questions', re.I)
FAIXA = re.compile(r'quest[õo]es\s+(\d{1,3})(?:\s*,\s*\d{1,3})*\s*(?:a|e|até)\s*(\d{1,3})', re.I)


def _e_secao(text, size, bold, grande):
    if not (bold and len(text) < 60 and not ALT.match(text) and not text.endswith(('.', ':', '?'))
            and not re.search(r'\d', text) and text[:1].isupper()):
        return False
    # cadernos com cabeçalhos de seção grandes: título de texto (negrito, corpo normal) não é seção
    return size >= 11.5 if grande else True


def _cita_trecho(q, ctx):
    """A questão transcreve um trecho ou termo do texto-base (citação entre aspas, 6+ caracteres)?"""
    limpa = lambda s: re.sub(r'\s+', ' ', re.sub(r'</?[ub]>|\.\.\.|…', ' ', s)).strip().lower()
    c = limpa(ctx)
    for m in re.finditer(r'[“"]([^”"]{6,})[”"]', q):
        trecho = limpa(m.group(1))
        if len(trecho) > 40:
            trecho = trecho[:40].rsplit(' ', 1)[0]  # corta em fim de palavra
        trecho = trecho.strip(' .,;:')
        if len(trecho) >= 6 and re.search(r'(?<!\w)' + re.escape(trecho) + r'(?!\w)', c):
            return True
    return False


def parse_prova(path):
    doc = fitz.open(path)
    paginas = [_lines(page) for page in doc]
    # cabeçalhos/rodapés: mesmo texto na mesma altura (faixa superior/inferior) em 3+ páginas
    from collections import Counter
    cont = Counter()
    for pg, ls in zip(doc, paginas):
        h = pg.rect.height
        cont.update({(r[3], round(r[1] / 3)) for r in ls if r[1] < 0.15 * h or r[1] > 0.85 * h})
    rep = {k for k, v in cont.items() if v >= 3 and not re.fullmatch(r'\d{1,3}', k[0])
           and not re.search(r'[.:?;]\s*$', k[0])}  # frase ("Leia o texto a seguir.") não é cabeçalho
    paginas = [[r for r in ls if (r[3], round(r[1] / 3)) not in rep] for ls in paginas]
    grande = any(_e_secao(r[3], r[4], r[5], False) and r[4] >= 11.5 for ls in paginas for r in ls)
    qs, cur, expected, section = [], None, 1, ''
    buf, buf_reg = [], None          # texto-base em construção (entre questões)
    texto = None                     # texto-base vigente: (texto, regioes, faixa | None, so_proxima)
    rotulados = {}                   # 'Texto 1' -> (texto, regioes)
    stop = False
    prev_fim = False

    def fecha_buffer(n_prox):
        nonlocal buf, buf_reg, texto
        t = limpa_paragrafos(' '.join(buf))
        if t and len(t) > 40 and not CAPA.search(t):
            mf = FAIXA.search(t)
            faixa = (int(mf.group(1)), int(mf.group(2))) if mf else None
            mq = QUANTAS.search(t)
            if not faixa and mq:
                k = mq.group(1) or mq.group(2)
                k = int(k) if k.isdigit() else NUMEROS[k.lower()]
                faixa = (n_prox, n_prox + k - 1)
            mr = re.match(r'^(?:<[ub]>)*Texto\s+([0-9]{1,2}|[IVX]{1,4})\b', t)
            if mr:
                rotulados[mr.group(1).upper()] = (t, buf_reg)
            texto = (t, buf_reg, faixa, not faixa and not mr and not LINGUA.search(section or ''), mr.group(1).upper() if mr else None)
        buf, buf_reg = [], None

    for pno, page in enumerate(doc):
        if stop:
            break
        lines = paginas[pno]
        margins = {}
        for c in (0, 1):
            xs = [r[2] for r in lines if r[0] == c]
            if xs:
                margins[c] = min(xs)
        prev_y1 = {}
        for col, y, x0, text, size, bold, y1 in lines:
            pos = (pno, col, y, y1)
            m = margins.get(col, x0)
            gap = y - prev_y1.get(col, y)
            prev_y1[col] = y1
            if re.fullmatch(r'[-_.\s]{5,}', text):
                continue  # linhas de rascunho
            if (qs or cur) and len(qs) >= 10 and re.match(r'^(prova\s+)?(discursiva|reda[cç][aã]o|quest[aã]o discursiva|rascunho|folha de (texto|resposta)s?)\b.{0,30}$', text, re.I):
                if cur:
                    qs.append(cur); cur = None
                stop = True
                break
            if re.fullmatch(r'\d{1,3}', text) and x0 - m < 15:
                n = int(text)
                last = cur['numero'] if cur else (qs[-1]['numero'] if qs else 0)
                if n > last and (n == expected or (not qs and cur is None and n == 1) or n == last + 1):
                    if cur:
                        qs.append(cur)
                    if buf:
                        fecha_buffer(n)
                    ctx, creg, ctx_rot, ctx_faixa = '', None, None, False
                    if texto:
                        t, treg, faixa, so_prox, rot = texto
                        if faixa is None or faixa[0] <= n <= faixa[1]:
                            ctx, creg, ctx_rot, ctx_faixa = t, treg, rot, faixa is not None
                        if so_prox or (faixa and n >= faixa[1]):
                            texto = None
                    cur = {'numero': n, 'partes': [], 'alts': {}, 'last': None, 'secao': section, 'pagina': pno + 1,
                           'reg': [pos, pos], 'contexto': ctx, 'ctx_reg': creg, 'ctx_rot': ctx_rot, 'ctx_faixa': ctx_faixa}
                    expected = n + 1
                    continue
            # títulos de seção
            if _e_secao(text, size, bold, grande):
                if cur is None or cur['alts'].get('E'):
                    if cur:
                        qs.append(cur); cur = None
                    if text != section:
                        texto = None; buf, buf_reg = [], None
                    section = text
                    continue
            if FOOT.search(text) and len(text) < 90 and not ALT.match(text):
                continue
            if cur is None:
                # texto-base (ou instruções) antes da próxima questão
                if buf and (((gap > 3.2 or x0 - m > 8) and re.search(r'[.!?:;”"»)…]\s*$', buf[-1])) or titulo_aberto(buf, text)):
                    buf.append('\n\n')
                buf.append(text)
                buf_reg = [buf_reg[0] if buf_reg else pos, pos]
                continue
            ma = ALT.match(text)
            if ma:
                cur['alts'][ma.group(1)] = ma.group(2)
                cur['last'] = ma.group(1); cur['reg'][1] = pos
                continue
            if cur['last']:
                limpo = re.sub(r'</?[ub]>', '', text)
                intro = re.search(r'^Texto\s+([0-9]{1,2}|[IVX]{1,4})\b|respond[ae]\s+(à|a)s?\s+quest|refere(?:m|-se)?\s+(?:à|a)s?\s+(?:\w+\s+){0,2}quest|^aten[çc][ãa]o\s*:|^leia\s+(o|os|com)\b|^(read|use)\s+(the\s+following|text)|'
                                  r'^(a\s+partir|com\s+base)\s+d[oa]s?\s+(texto|fragmento|trecho)', limpo, re.I)
                if cur['last'] == 'E' and len(cur['alts']['E']) > 0 and (x0 - m < 3 or intro):
                    # texto depois da alternativa E alinhado à margem: fim da questão, começo de texto-base
                    qs.append(cur); cur = None
                    buf, buf_reg = [text], [pos, pos]
                    continue
                cur['alts'][cur['last']] += ' ' + text; cur['reg'][1] = pos
            else:
                if gap > 3.2 and cur['partes'] and re.search(r'[.!?:;”"»)…]\s*$', cur['partes'][-1]):
                    cur['partes'].append('\n\n')
                cur['partes'].append(text); cur['reg'][1] = pos
    if cur:
        qs.append(cur)
    proprias = [regioes(doc, q['reg'][0], q['reg'][1]) for q in qs]
    out = []
    for k, q in enumerate(qs):
        en = limpa_paragrafos(' '.join(q['partes']))
        alts = {kk: re.sub(r'\s+', ' ', v).strip() for kk, v in sorted(q['alts'].items())}
        ctx = q.get('contexto') or ''
        mref = re.search(r'\btexto\s+([0-9]{1,2}|[IVX]{1,4})\b', en, re.I)
        if mref and mref.group(1).upper() in rotulados:
            ctx, q['ctx_reg'] = rotulados[mref.group(1).upper()]
        elif q.get('ctx_faixa'):
            pass  # o texto diz a que questões se refere
        elif ctx and q.get('ctx_rot') and not _cita_trecho(en + ' ' + ' '.join(alts.values()), ctx):
            ctx, q['ctx_reg'] = '', None  # texto rotulado ("Texto 3") só vale para quem o cita
        elif ctx and not LINGUA.search(q['secao'] or '') and not re.search(r'\btexto|“|"', en + ' '.join(alts.values()), re.I):
            ctx, q['ctx_reg'] = '', None  # fora de seção de língua, só fica com quem se refere a um texto
        flags = []
        allt = en + ' '.join(alts.values())
        if CTRL.search(allt + ctx):
            flags.append('formula_ilegivel')
        if len(alts) < 4:
            flags.append('alternativas_incompletas')
        if re.search(r'\b(figura|gráfico|tabela|quadro|quadrinho|tirinha|tiras?(?=\s+(?:a seguir|abaixo|acima|de\s+(?-i:[A-Z])))|charge|cartum|mapa|imagem|diagrama|planilha|janela(?= d[oae]s? (?-i:[A-Z]))|fluxograma|organograma|ilustração)\b', en + ' ' + ctx[:150], re.I):  # no texto-base, só a introdução ("A charge a seguir...")
            flags.append('pode_ter_imagem')
        if len(en) < 20:
            flags.append('texto_curto')
        creg = regioes(doc, q['ctx_reg'][0], q['ctx_reg'][1]) if q.get('ctx_reg') else []
        outros = [b for j, rs in enumerate(proprias) if j != k for b in rs]
        out.append({'numero': q['numero'], 'enunciado': CTRL.sub('�', en), 'contexto': CTRL.sub('�', ctx),
                    'alternativas': {kk: CTRL.sub('�', v) for kk, v in alts.items()},
                    'secao': q['secao'], 'pagina': q['pagina'], 'flags': flags,
                    'regioes': juntar_regioes(creg + proprias[k], outros)})
    return out


def parse_gabarito(path):
    """Gabaritos FGV: título da prova, depois pares de linhas (números / letras). '*' = anulada."""
    doc = fitz.open(path)
    res, title, nums, cab = {}, None, None, None   # cab: parte do gabarito ("PROVA ... – MANHÃ")
    for page in doc:
        rows = {}
        for w in page.get_text('words'):
            rows.setdefault(round(w[1] / 4), []).append(w)
        for k in sorted(rows):
            toks = [w[4].upper() if len(w[4]) == 1 else w[4] for w in sorted(rows[k], key=lambda w: w[0])]
            line = ' '.join(toks)
            if all(t.isdigit() for t in toks) and len(toks) >= 5:
                nums = [int(t) for t in toks]
                continue
            if nums and all(re.fullmatch(r'[A-E*X]|ANULADA|Anulada', t) for t in toks) and len(toks) == len(nums):
                chave = f'{cab} – {title}' if cab and title else (title or 'default')
                for n, g in zip(nums, toks):
                    res.setdefault(chave, {})[n] = 'X' if g in ('*', 'X', 'Anulada', 'ANULADA') else g
                nums = None
                continue
            if (re.match(r'\s*prova\b(?!s)', line, re.I) or re.search(r'\baplicad', line, re.I)) and re.search(r'\b(manh[ãa]|tarde|noite)\b', line, re.I) and len(line) < 120:
                cab = re.sub(r'\s+', ' ', line.strip())  # títulos repetidos em partes diferentes do gabarito
                continue
            if 8 <= len(line) < 220 and re.search(r'[a-zà-ú]{3}', line, re.I) and not re.search(
                    r'anulad|p[áa]gina\s+\d|^gabarito|edital|concurso p|provas? aplicad|^(assembleia|estado|tribunal|secretaria|prefeitura|minist)', line.strip(), re.I):
                title = line.strip()
    return res


if __name__ == '__main__':
    qs = parse_prova(sys.argv[1])
    print(len(qs), 'questões')
    for q in qs[: int(sys.argv[2]) if len(sys.argv) > 2 else 3]:
        print(json.dumps(q, ensure_ascii=False)[:700])
