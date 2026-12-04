"""Extrai itens certo/errado de cadernos de prova do Cebraspe (layout em duas colunas).

Uso como módulo: parse_prova(pdf_path) -> list[dict]; parse_gabarito(pdf_path) -> dict[int, str]
Cada item: numero, texto, contexto, secao (cabeçalho de matéria do caderno), pagina, flags.
"""
import re
import sys
import json
import fitz  # PyMuPDF

CTRL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f-�]')
FOOTER = re.compile(r'^(CEBRASPE|CESPE)\s*[–-]|^Espaço livre|^RASCUNHO|www\.cebraspe|^-- *\d+ *--$', re.I)
SECTION = re.compile(r'^[A-ZÁÉÍÓÚÂÊÔÃÕÇÀÜ0-9 ,;:()/\-–—.ºª]+$')


def _lines(page):
    """Retorna linhas (col, y, x0, texto) ordenadas por coluna e altura."""
    W = page.rect.width
    H = page.rect.height
    mid = W / 2
    out = []
    d = page.get_text('dict')
    # números de item na margem própria da coluna da direita (pouco antes do meio): só se formam sequência
    faixa = []
    for b in d['blocks']:
        for l in b.get('lines', []):
            sp = [x for x in l['spans'] if x['text'].strip()]
            if sp:
                t = ''.join(x['text'] for x in sp).strip()
                if re.fullmatch(r'\d{1,3}', t) and mid - 30 < sp[0]['bbox'][0] < mid - 5:
                    faixa.append(int(t))
    faixa = sorted(faixa)
    faixa_ok = any(b_ - a_ == 1 for a_, b_ in zip(faixa, faixa[1:]))
    # glifos de fórmula codificados como caracteres de controle (\r, \t, \n...) são conteúdo, não
    # espaço: sem isso o x0 da linha pula para o caractere seguinte (ANTT 003 Q81, ANATEL 004 Q58)
    def _tem(t):
        return bool(t.strip()) or bool(re.search(r"[\x00-\x1f]", t))
    # página de largura inteira (sem colunas): muitas linhas atravessam o meio e toda linha que começa
    # na metade direita está na mesma linha visual de uma dessas (ícone no meio da frase)
    cruz, direita = [], []
    for b in d['blocks']:
        for l in b.get('lines', []):
            sp = [x for x in l['spans'] if _tem(x['text'])]
            if not sp:
                continue
            t = ''.join(x['text'] for x in l['spans']).strip()
            a0, a1, yy0, yy1 = sp[0]['bbox'][0], sp[-1]['bbox'][2], l['bbox'][1], l['bbox'][3]
            if yy0 < 0.045 * H or yy0 > 0.955 * H or FOOTER.search(t):
                continue
            if a0 < 0.3 * W and a1 > mid + 40 and len(t) >= 60:
                cruz.append((yy0, yy1))
            elif a0 >= mid - 30 and not re.fullmatch(r'\d{1,3}', t):
                direita.append((yy0, yy1))
    inteira = len(cruz) >= 5 and all(any(min(b1, c1) - max(b0, c0) > 0.5 * (b1 - b0) for c0, c1 in cruz) for b0, b1 in direita)
    for b in d['blocks']:
        for l in b.get('lines', []):
            spans = [s for s in l['spans'] if _tem(s['text'])]
            if not spans:
                continue
            x0 = spans[0]['bbox'][0]
            x1 = spans[-1]['bbox'][2]
            y0 = l['bbox'][1]
            y1 = l['bbox'][3]
            text = ''.join(s['text'] for s in l['spans']).strip()
            if y0 < 0.045 * H or y0 > 0.955 * H:
                if FOOTER.search(text) or len(text) < 60:
                    continue
            if FOOTER.search(text):
                continue
            # linha que cruza o meio da página: título centralizado
            col = 0 if x0 < mid - 5 else 1
            if col == 0 and faixa_ok and mid - 30 < x0 and re.fullmatch(r'\d{1,3}', text):
                col = 1
            if x0 < mid - 5 and x1 > mid + 40 and len(text) < 70:
                # título que atravessa as colunas; mas uma linha que começa na faixa da margem da coluna
                # da direita (pouco antes do meio) é texto dessa coluna, não título centralizado
                col = 1 if x0 > mid - 30 else -1
            if inteira:
                col = 0
            out.append([col, round(y0, 1), x0, text, y1, x1])
    # junta pedaços da mesma linha visual (mesma coluna, mesmo y)
    out.sort(key=lambda r: (r[0] if r[0] >= 0 else 0, r[1], r[2]))
    groups = []
    for r in out:
        num = bool(re.fullmatch(r'\d{1,3}', r[3].strip())) or (groups and bool(re.fullmatch(r'\d{1,3}', groups[-1][0][3].strip())))
        # número solto dentro da faixa vertical da linha anterior: a linha tem ícones altos (teclas,
        # botões) que sobem o seu topo, mas é a mesma linha visual
        dentro = num and groups and re.fullmatch(r'\d{1,3}', r[3].strip()) and groups[-1][0][1] < r[1] <= groups[-1][0][4] - 6
        if groups and groups[-1][0][0] == r[0] and (abs(groups[-1][0][1] - r[1]) < (5.0 if num else 3.5) or dentro):
            groups[-1].append(r)
        else:
            groups.append([r])
    merged = []
    for g in groups:
        g.sort(key=lambda r: r[2])
        xt = next((r[2] for r in g if not re.fullmatch(r'\d{1,3}', r[3].strip())), g[0][2])
        merged.append([g[0][0], min(r[1] for r in g), g[0][2], ' '.join(r[3] for r in g), max(r[4] for r in g), xt,
                       [(r[2], r[5], r[3]) for r in g]])
    # pedaço de fórmula um pouco mais alto ou mais baixo que o resto da linha (ANATEL 004 Q55, ANTT 003 Q72
    # e Q82): é a mesma linha visual quando nenhum pedaço de um se sobrepõe na horizontal a um pedaço do
    # outro e a faixa vertical comum cobre a maior parte da altura do menor
    juntas = []
    for r in merged:
        for q in juntas[-4:]:
            if q[0] != r[0] or abs(q[1] - r[1]) > 8:
                continue
            sob = min(q[4], r[4]) - max(q[1], r[1])
            menor = min(q[4] - q[1], r[4] - r[1])
            lado = all(b1 <= c0 + 2 or c1 <= b0 + 2 for b0, b1, _ in q[6] for c0, c1, _ in r[6])
            if menor > 0 and sob >= 0.7 * menor and lado and not re.fullmatch(r'\d{1,3}', r[3].strip()) \
                    and not re.fullmatch(r'\d{1,3}', q[3].strip()):
                pc = sorted(q[6] + r[6])
                xt_ = next((x for x, _, t in pc if not re.fullmatch(r'\d{1,3}', t.strip())), pc[0][0])
                q[:] = [q[0], min(q[1], r[1]), pc[0][0], ' '.join(t for _, _, t in pc), max(q[4], r[4]), xt_, pc]
                break
        else:
            juntas.append(r)
    merged = [r[:6] for r in juntas]
    # títulos que atravessam colunas vêm primeiro se estão no topo
    top = [r for r in merged if r[0] == -1]
    rest = [r for r in merged if r[0] != -1]
    return top + rest


def regioes(doc, start, end):
    """Converte início/fim (pagina, coluna, y) em retângulos [pagina, x0, y0, x1, y1] seguindo a ordem de leitura."""
    if not start or not end:
        return []
    out = []
    order = []
    for p in range(start[0], end[0] + 1):
        for c in (0, 1):
            order.append((p, c))
    sc = 0 if start[1] == -1 else start[1]
    ec = 0 if end[1] == -1 else end[1]
    try:
        i0, i1 = order.index((start[0], sc)), order.index((end[0], ec))
    except ValueError:
        return []
    if i1 < i0:
        i1 = i0
    for k in range(i0, i1 + 1):
        p, c = order[k]
        W, H = doc[p].rect.width, doc[p].rect.height
        top = start[2] if k == i0 else 0.05 * H
        bot = end[3] if k == i1 else 0.95 * H
        if bot <= top:
            continue
        full = start[1] == -1 and k == i0
        x0, x1 = (0, W) if full else ((0, W / 2) if c == 0 else (W / 2, W))
        out.append([p + 1, round(x0, 1), round(top - 2, 1), round(x1, 1), round(bot + 2, 1)])
    return out


def juntar_regioes(regs, barreiras=()):
    """Une retângulos da mesma página e coluna (assim um gráfico entre o texto-base e a questão entra no
    recorte), exceto quando o texto de outro item fica entre eles (barreiras: retângulos dos outros itens)."""
    out = []
    for r in regs:
        for o in out:
            if o[0] == r[0] and abs(o[1] - r[1]) < 1 and abs(o[3] - r[3]) < 1:
                lo, hi = min(o[4], r[4]), max(o[2], r[2])  # vão entre os dois retângulos
                if any(b[0] == r[0] and abs(b[1] - r[1]) < 1 and b[2] >= lo - 1 and b[4] <= hi + 1 for b in barreiras):
                    continue
                o[2], o[4] = min(o[2], r[2]), max(o[4], r[4])
                break
        else:
            out.append(list(r))
    return out


def linhas_numeradas(lines):
    """Índices de linhas que começam com número de LINHA de texto (progressão de 3 em 3 ou 5 em 5),
    para não confundir com número de item (que avança de 1 em 1)."""
    marc = set()
    for c in (0, 1):
        idx = [(i, int(re.match(r'^(\d{1,3})\b', r[3]).group(1))) for i, r in enumerate(lines)
               if r[0] == c and re.match(r'^\d{1,3}(\s|$)', r[3])]
        item_seq = set()
        for (i, n), (j, m) in zip(idx, idx[1:]):
            if m - n == 1:
                item_seq.update((i, j))  # números consecutivos: sequência de itens
        for (i, n), (j, m) in zip(idx, idx[1:]):
            if m - n in (3, 5) and j - i >= 2:
                marc.update(x for x in (i, j) if x not in item_seq)
    return marc


def pagina_capa(lines):
    """Capa com instruções numeradas ("1 Confira atentamente...", "6 A desobediência...") e sem
    nenhum comando de questão: os números das instruções não são itens."""
    t = ' '.join(L[3] for L in lines)
    return bool(re.search(r'(fiscal|chefe) de sala', t, re.I)) and not re.search(r'\bjulgue|\bassinale', t, re.I)


def pagina_rascunho(lines):
    """Folha de rascunho/resposta da discursiva: muitas linhas que são só números."""
    return sum(1 for r in lines if re.fullmatch(r'\d{1,3}', r[3].strip())) >= 15


COMANDO = r'julgue|juzgue|judge|decide|assinale|consider|com base|acerca|a respeito|\btexto|com relação|tendo em vista|à luz|segundo|de acordo|a partir|quest|item|itens|situação|hipotétic|tabela|gráfico|figura|quadro'
COMANDO_FORTE = r'\bjulgue|\bjuzgue|\bjudge|\bdecide|\bassinale|\bcom base|\bacerca d|\ba respeito d|\bcom relação|\btendo (em vista|como)|\bà luz d|\bconsiderando|\bem referência|\btexto\b|\bquest'
FIM_FRASE = re.compile(r'[.!?:;”"»)…]\s*$')


def recuo_tipico(lines):
    """x mais comum do início do texto (sem número de linha) por coluna."""
    from collections import Counter
    out = {}
    for c in (0, 1, -1):
        xs = [round(r[5]) for r in lines if r[0] == c]
        if xs:
            out[c] = Counter(xs).most_common(1)[0][0]
    return out


INSTR = re.compile(r'^.*?(único documento válido para a correção d[aeo]s? (suas )?(provas|respostas)( objetivas)?\.|para rascunho\.|anotações, rascunhos etc\.)\s*', re.S | re.I)


def _visivel(linha):
    return re.sub(r'</?[ubi]>|\[ℓ\d+\]\s*', '', linha or '').strip()


def e_cabecalho(linha, prox):
    """Linha que, sozinha no começo do texto-base, é rótulo ou título ("Texto CB1A1-I", "Texto 1 – Facebook",
    "Valores democráticos"): sem pontuação no fim, seguida de linha que começa com maiúscula, e bem mais curta
    que ela (as linhas comuns do texto quebram perto da largura da coluna)."""
    s, p = _visivel(linha), _visivel(prox)
    if not (0 < len(s) < 70 and p) or re.search(r'[.,;:!?…\-–—(“"/]$', s):
        return False
    if not (s[0].isupper() or s[0] in '“"') or not (p[0].isupper() or p[0] in '“"'):
        return False
    if len(s) < 3 or s.count('“') > s.count('”') or s.count('"') % 2:
        return False  # palavra solta ("A") ou citação aberta que continua na linha seguinte
    rotulo = re.fullmatch(r'Texto(\s+[A-Z0-9][\w-]*)?(\s*[–-]\s*[^“"]{1,45})?|Texto para (os itens|as questões|a questão)[^.]{0,30}', s)
    return bool(rotulo) or len(s) < 0.7 * len(p)


def titulo_aberto(linhas, prox):
    """O último parágrafo do buffer é uma linha só, de cabeçalho, entre as duas primeiras do texto: fecha-o."""
    ls = [x for x in linhas if x != '\n\n']
    return 1 <= len(ls) <= 2 and linhas[-1] != '\n\n' and (len(linhas) == 1 or linhas[-2] == '\n\n') and e_cabecalho(linhas[-1], prox)


def limpa_paragrafos(t):
    t = t or ''
    while INSTR.match(t) and len(INSTR.match(t).group(0)) < 1500:
        t = INSTR.sub('', t, count=1)
    t = re.sub(r'\s*!FimDoTexto!\s*', ' ', t)  # marcador de fim de texto de alguns cadernos
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r' ?\n\n ?', '\n\n', t)
    return re.sub(r'(\n\n)+', '\n\n', t).strip()


def _is_bloco(text):
    """Cabeçalho de bloco ("CONHECIMENTOS GERAIS", "Conhecimentos Específicos"), não uma linha
    de texto que só começa com a palavra ("conhecimentos variados. Eles são...")."""
    return len(text) < 70 and bool(re.search(r'CONHECIMENTOS', text) or
                                   re.match(r'^[\s\-–—]*Conhecimentos\s+[A-ZÁÉÍÓÚ]\w*\s*[\-–—]*\s*$', text))


def _is_section(text):
    t = text.strip(' -–—')
    if re.match(r'^(QUEST[ÃA]O|TEXTO)\b', t, re.I):
        return False
    if t.endswith(('.', ',', ';')) or re.fullmatch(r'[A-Z]{0,4}\d[\w-]*[,.;:]?', t):
        return False  # rótulo de texto (ex.: "CB1A1-III.") ou fim de frase, não cabeçalho
    if len(t) < 4 or len(t) > 80 or not SECTION.match(t):
        return False
    letters = [c for c in t if c.isalpha()]
    # (letras soltas como "P X P Y", denominadores de uma fórmula, não são cabeçalho)
    return len(letters) >= 4 and all(c.isupper() for c in letters) and bool(re.search(r'[^\W\d_]{2}', t))


PAGINACAO = re.compile(r'^(caderno\s+\w+\s*)?[–—-]\s*\d{1,3}\s*[–—-]$', re.I)


def cabecalhos_repetidos(doc):
    """Cabeçalhos e rodapés: linha na faixa superior ou inferior da página cujo texto exato se repete
    na mesma altura em 3 ou mais páginas. Devolve {(texto, y_arredondado)}. (Sem ignorar dígitos:
    "Questão 21" e "Questão 31" no alto de páginas diferentes são questões, não cabeçalho.)"""
    from collections import Counter
    cont = Counter()
    for page in doc:
        h = page.rect.height
        vistos = set()
        for L in _lines(page):
            if L[1] < 0.12 * h or L[1] > 0.88 * h:
                k = (L[3].strip(), round(L[1] / 3))
                if k not in vistos:
                    vistos.add(k); cont[k] += 1
    return {k for k, v in cont.items() if v >= 3}


def _sem_cabecalho(page, rep):
    h = page.rect.height
    out = []
    for L in _lines(page):
        if L[1] < 0.12 * h or L[1] > 0.88 * h:
            if (L[3].strip(), round(L[1] / 3)) in rep or PAGINACAO.match(L[3].strip()):
                continue
        out.append(L)
    return out


def parse_prova(path):
    doc = fitz.open(path)
    rep = cabecalhos_repetidos(doc)
    items = []
    cur = None            # item em construção
    expected = None       # próximo número esperado
    ctx_lines = []        # buffer de texto-base
    context = ''
    section = ''
    big = ''              # bloco (ex.: CONHECIMENTOS ESPECÍFICOS)
    in_text = False       # dentro de um texto com linhas numeradas
    ctx_reg = None        # [inicio, fim] do texto-base em construção
    context_reg = []      # lista de [inicio, fim]
    blocos = {}           # rótulo do texto -> (linhas, região) para repetir o texto em blocos de itens seguintes
    ultimo_bloco = None   # (linhas, região, página)
    rotulo = None
    faixa = None
    marca = None
    segmento = 0
    reinicio_ok = False   # cabeçalho de língua estrangeira: a numeração pode recomeçar          # número de linha pendente
    for pno, page in enumerate(doc):
        lines = _sem_cabecalho(page, rep)
        if not lines or pagina_rascunho(lines) or pagina_capa(lines):
            continue
        # fios horizontais (separam um bloco de itens do texto-base seguinte)
        fios = [(g['rect'].x0, g['rect'].x1, g['rect'].y0) for g in page.get_drawings()
                if g['rect'].height < 2 and g['rect'].width > 80]
        # margem esquerda de cada coluna
        margins = {}
        for c in (0, 1, -1):
            xs = [r[2] for r in lines if r[0] == c]
            if xs:
                margins[c] = min(xs)
        tip = recuo_tipico(lines)
        numeradas = linhas_numeradas(lines)
        for li, (col, y, x0, text, y1, xt) in enumerate(lines):
            pos = (pno, col, y, y1)
            m = margins.get(col, x0)
            novo_par = xt > tip.get(col, xt) + 12
            if li in numeradas and not in_text:
                # texto com linhas numeradas sem cabeçalho "Texto ..."
                if cur:
                    items.append(cur); cur = None
                in_text = True; rotulo = None; faixa = None
                ctx_lines = []; ctx_reg = [pos, pos]
            if _is_bloco(text):
                big = text.strip(' -–—')
                section = ''
                if cur is None and not in_text and ctx_lines and ctx_reg and ctx_reg[1][0] < pno:
                    # sobra da página anterior sem item: não pertence ao bloco novo. Se é o fim de um item
                    # que não fechou a frase (fórmula, TCDF 2011 Q90), volta para ele; senão é texto de dentro
                    # de uma figura (MPU 2010 p. 6) e é descartada
                    sobra = ' '.join(x for x in ctx_lines if x != '\n\n').strip()
                    if items and len(sobra) < 300 and not re.search(COMANDO, sobra, re.I) \
                            and not re.search(r'[.!?…]["”’)]?\s*$', items[-1]['texto']):
                        items[-1]['texto'] += ' ' + sobra
                    ctx_lines = []; ctx_reg = None
                continue
            if _is_section(text) and not re.match(r'^\d', text):
                if cur:
                    items.append(cur); cur = None
                section = text.strip(' -–—')
                ctx_lines = []; ctx_reg = None
                if re.match(r'^L[ÍI]NGUA (ESPANHOLA|FRANCESA|INGLESA|ITALIANA|ALEM)', section):
                    reinicio_ok = True
                continue
            if re.match(r'^Texto\s+[A-Z0-9IVX][\w-]*\s*$', text) or re.match(r'^Textos?\s+para\s+(os|as|o|a)\s+(itens|item|quest)', text, re.I):
                if cur:
                    items.append(cur); cur = None
                in_text = True
                mr_ = re.match(r'^Texto\s+([A-Z0-9IVX][\w-]*)\s*$', text)
                rotulo = mr_.group(1) if mr_ else None
                mf_ = re.search(r'(\d+)\s*(?:a|e)\s*(\d+)', text) if not mr_ else None
                faixa = (int(mf_.group(1)), int(mf_.group(2))) if mf_ else None
                ctx_lines = [text]; ctx_reg = [pos, pos]
                continue
            fim_por_item = False
            if in_text and li not in numeradas:
                mi = re.match(r'^(\d{1,3})\s+\S', text)
                fim_por_item = bool(mi and int(mi.group(1)) == (expected or 1) and x0 - m < 12 and len(ctx_lines) > 3)
            if in_text and (fim_por_item or re.search(r'\bjulgue|\bjuzgue|\bjudge the|\bdecide (if|whether)', text, re.I)):
                in_text = False
                corte = len(ctx_lines)
                if not fim_por_item and not re.match(r'^\s*(julgue|juzgue|judge|decide)', text, re.I):
                    # a frase de comando começou em linha(s) anterior(es) ("Em relação ao texto 1A1,"):
                    # tira esse pedaço do bloco que será repetido em outros itens
                    k = len(ctx_lines)
                    while k > 1 and not FIM_FRASE.search(ctx_lines[k - 1]) and ctx_lines[k - 1] != '\n\n':
                        k -= 1
                    if 0 < len(ctx_lines) - k <= 2:
                        corte = k
                bl = (list(ctx_lines[:corte]), list(ctx_reg) if ctx_reg else None)
                if rotulo:
                    blocos[rotulo] = bl
                ultimo_bloco = (bl[0], bl[1], pno, faixa)
            if in_text:
                if re.fullmatch(r'\d{1,3}', text.strip()):
                    marca = text.strip()  # número de linha solto: marca a próxima linha
                    continue
                mm = re.match(r'^(\d{1,3})\s+(.*)$', text)
                if mm and x0 < xt - 2:
                    marca, text = mm.group(1), mm.group(2)
                if (novo_par and len(ctx_lines) > 1 and FIM_FRASE.search(ctx_lines[-1])) or (ctx_lines and titulo_aberto(ctx_lines, text)):
                    ctx_lines.append('\n\n')
                ctx_lines.append((f'[ℓ{marca}] ' if marca else '') + text); marca = None
                ctx_reg = [ctx_reg[0] if ctx_reg else pos, pos]
                continue
            mnum = re.match(r'^(\d{1,3})\s+(.*)$', text, re.S) or re.match(r'^(\d{1,3})$', text)
            if mnum and x0 - m < 12:
                n = int(mnum.group(1))
                reinicio = reinicio_ok and expected is not None and n < expected and (not items or n <= max(i['numero'] for i in items if i.get('segmento', 0) == segmento) + 1)
                resto_ = mnum.group(2) if mnum.lastindex and mnum.lastindex >= 2 else ''
                meio_frase = bool(ctx_lines) and not FIM_FRASE.search(ctx_lines[-1]) and bool(re.match(r'[a-zà-ÿ]', resto_.strip()))
                if expected is None or n == expected or (cur is None and 0 < n - (expected or 0) <= 3 and not meio_frase) or reinicio:
                    if reinicio and n != expected:
                        segmento += 1
                    reinicio_ok = False
                    if cur:
                        items.append(cur)
                    sobra = ' '.join(x for x in ctx_lines if x != '\n\n').strip()
                    letras = sum(ch.isalpha() and ch.isascii() or ch in 'áéíóúâêôãõçàÁÉÍÓÚÂÊÔÃÕÇ' for ch in sobra)
                    if sobra and items and items[-1].get('segmento', 0) == segmento and len(sobra) < 300 \
                            and not re.search(COMANDO, sobra, re.I) \
                            and (not re.search(r'[.!?…]["”’)]?\s*$', items[-1]['texto']) or letras < 0.5 * len(sobra)):
                        # (um início de frase compartilhado pelos itens seguintes, como "A Constituição
                        # prevê como princípio", vem depois de item completo e é texto: não entra aqui)
                        # resto do item anterior (ex.: equação centralizada da justificativa), não um
                        # texto-base novo: volta para o item anterior e o contexto atual continua valendo
                        items[-1]['texto'] += ' ' + sobra
                        ctx_lines = []; ctx_reg = None
                    elif sobra and items and items[-1].get('segmento', 0) == segmento \
                            and items[-1]['texto'].startswith('Situação hipotética') and 'Assertiva' not in items[-1]['texto'] \
                            and re.match(r'Assertiva\s*:', next((x for x in ctx_lines if x.startswith('Assertiva')), '')):
                        # "Situação hipotética: ... [tabela] Assertiva: ..." (TCU 2015): a tabela e a assertiva são
                        # o resto do item; o que vier depois da assertiva (comando do grupo seguinte) é contexto
                        k = next(i for i, x in enumerate(ctx_lines) if x.startswith('Assertiva'))
                        j = next((i for i in range(k + 1, len(ctx_lines)) if re.match(r'[A-ZÀ-Ý]', ctx_lines[i])
                                  and re.search(COMANDO_FORTE, ctx_lines[i], re.I) and FIM_FRASE.search(ctx_lines[i - 1])), len(ctx_lines))
                        items[-1]['texto'] += ' ' + ' '.join(x for x in ctx_lines[:j] if x != '\n\n')
                        ctx_lines = ctx_lines[j:]
                        if not ctx_lines:
                            items[-1]['reg'][1] = ctx_reg[1]
                            ctx_reg = None
                    elif sobra and items and items[-1].get('segmento', 0) == segmento \
                            and re.search(r'\b(a seguir|seguinte|abaixo)\b[^.:]{0,80}[.:]?(\s+\S.{0,18})?\s*$', items[-1]['texto'], re.I):
                        # o item anterior anuncia um material ("da maneira apresentada a seguir", "o seguinte
                        # parágrafo"): o material vem logo depois dele e é parte do item
                        if '\n\n' in ctx_lines:
                            k = ctx_lines.index('\n\n')
                            prim = ' '.join(ctx_lines[:k]).strip()
                            resto = ' '.join(x for x in ctx_lines[k + 1:] if x != '\n\n')
                        else:
                            prim, resto = sobra, ''
                        if not re.search(COMANDO_FORTE, sobra, re.I) and len(sobra) < 600:
                            items[-1]['texto'] += ' ' + sobra
                            ctx_lines = []; ctx_reg = None
                        elif prim and len(prim) < 600 and not re.search(COMANDO, prim, re.I) and re.search(COMANDO, resto, re.I):
                            items[-1]['texto'] += ' ' + prim
                            ctx_lines = ctx_lines[k + 1:]
                    elif sobra and items and items[-1].get('segmento', 0) == segmento and len(sobra) < 600 \
                            and re.search(r'\b(tabela|quadro)\s+(a seguir|abaixo|seguinte)', items[-1]['texto'], re.I) \
                            and not re.search(COMANDO_FORTE, sobra, re.I) and ctx_reg and ctx_reg[0][0] == items[-1]['reg'][1][0]:
                        # o item anuncia uma tabela no meio do texto ("descritos na tabela a seguir; considere,
                        # ainda, ..."): a tabela e o fim do item vêm depois dele (ANM 016 Q88)
                        items[-1]['texto'] += ' ' + sobra
                        items[-1]['reg'][1] = ctx_reg[1]
                        ctx_lines = []; ctx_reg = None
                    if ctx_lines:
                        context = ' '.join(ctx_lines)
                        context_reg = [ctx_reg] if ctx_reg else []
                        if len(context) < 600:
                            mref = re.search(r'(?i:texto)\s+([A-Z]{0,4}\d[A-Za-z0-9-]*|[IVX]+\b)', context)
                            bl = blocos.get(mref.group(1)) if mref else None
                            dentro = not ultimo_bloco or not ultimo_bloco[3] or ultimo_bloco[3][0] <= n <= ultimo_bloco[3][1]
                            proprio = re.search(r'com adapta|Internet\s*:|https?://|www\.', context, re.I)  # o contexto já traz um texto completo
                            if bl is None and ultimo_bloco and dentro and re.search(r'\btexto\b', context, re.I) and pno - ultimo_bloco[2] <= 1 and not mref and not proprio:
                                bl = ultimo_bloco[:2]
                            if bl and ' '.join(bl[0])[:150] not in context:
                                context = ' '.join(bl[0]) + '\n\n' + context
                                context_reg = ([bl[1]] if bl[1] else []) + context_reg
                        ctx_lines = []; ctx_reg = None
                    rest = mnum.group(2) if mnum.lastindex and mnum.lastindex >= 2 else ''
                    cur = {'numero': n, 'texto': rest, 'contexto': context, 'secao': section,
                           'bloco': big, 'pagina': pno + 1, 'text_x': None, 'col': col, 'm0': m, 'xt0': xt,
                           'reg': [pos, pos], 'ctx_reg': context_reg, 'segmento': segmento}
                    expected = n + 1
                    continue
            if cur is not None:
                # pedaço solto de fórmula (numerador/denominador, símbolo): fica no item sem
                # definir o alinhamento da continuação
                if col == cur['col'] and x0 - m > 6 and re.fullmatch(r'[^\w\s]{1,3}|[\x00-\x1f\d\W]{1,6}', text.strip()) and not re.search(r'[A-Za-zÀ-ÿ]', text):
                    cur['texto'] += ' ' + text; cur['reg'][1] = pos
                    continue
                # item que segue na coluna (ou página) seguinte: a primeira linha da nova coluna
                # continua o item se tem o mesmo recuo do texto do item e o item não terminou a frase
                ult = cur['reg'][1]
                if (pno, col) != (ult[0], ult[1]) and cur['texto']:
                    ref = (cur['text_x'] if cur['text_x'] is not None else cur['xt0']) - cur['m0']
                    incompleto = not FIM_FRASE.search(cur['texto']) or re.match(r'^JUSTIFICATIVA\b', text)
                    if ref > 6 and abs((x0 - m) - ref) < 3 and incompleto:
                        cur['texto'] += ' ' + text; cur['reg'][1] = pos
                        cur['col'] = col; cur['text_x'] = x0; cur['m0'] = m
                        continue
                # parágrafo novo depois de um item já terminado (linha em branco antes, frase fechada,
                # letra maiúscula): é o começo do texto-base seguinte, não continuação do item, mesmo
                # que o recuo de parágrafo coincida com o recuo do texto do item (03/12/2026)
                fio_antes = any(ult[3] - 1 < fy < y + 1 and fx0 <= x0 + 5 and fx1 >= x0 for fx0, fx1, fy in fios)
                if ((pno, col) == (ult[0], ult[1]) and fio_antes and FIM_FRASE.search(cur['texto'])
                        and re.match(r'[A-ZÀ-Ý]', text.strip())):
                    items.append(cur)
                    cur = None
                    ctx_lines = [text]; ctx_reg = [pos, pos]
                    continue
                # lista com marcador dentro do item (INPI 004 Q107, TCU 2013 Q158): a segunda linha de um
                # marcador fica um pouco à direita do texto do item; continua o item enquanto a frase não fechou
                if (cur['text_x'] is not None and col == cur['col'] and '•' in cur['texto']
                        and 0 < x0 - cur['text_x'] <= 20 and not FIM_FRASE.search(cur['texto'])):
                    cur['texto'] += ' ' + text; cur['reg'][1] = pos
                    continue
                # continuação do item: alinhada com o texto do item (recuo deslocado)
                if cur['text_x'] is None:
                    if x0 - m > 6 and col == cur['col']:
                        cur['text_x'] = x0
                if cur['text_x'] is not None and abs(x0 - cur['text_x']) < 5 and col == cur['col']:
                    cur['texto'] += ' ' + text; cur['reg'][1] = pos
                    continue
                if cur['text_x'] is None and not cur['texto'] and col == cur['col']:
                    # número sozinho na linha: o texto vem na linha seguinte
                    cur['texto'] = text; cur['text_x'] = x0; cur['reg'][1] = pos
                    continue
                items.append(cur)
                cur = None
                ctx_lines = [text]; ctx_reg = [pos, pos]
                continue
            if novo_par and ctx_lines and FIM_FRASE.search(ctx_lines[-1]):
                ctx_lines.append('\n\n')
            ctx_lines.append(text)
            if ctx_reg is None:
                ctx_reg = [pos, pos]
            else:
                ctx_reg[1] = pos
    if cur:
        items.append(cur)
    numerar_segmentos(items)
    proprias = [regioes(doc, it['reg'][0], it['reg'][1]) for it in items]
    for k, it in enumerate(items):
        it.pop('text_x', None); it.pop('col', None); it.pop('m0', None); it.pop('xt0', None)
        r = it.pop('reg'); crs = it.pop('ctx_reg') or []
        outros = [b for j, rs in enumerate(proprias) if j != k for b in rs]
        it['regioes'] = juntar_regioes(sum((regioes(doc, c[0], c[1]) for c in crs), []) + proprias[k], outros)
        it['texto'] = re.sub(r'\s+', ' ', it['texto']).strip()
        it['contexto'] = limpa_paragrafos(it['contexto'])
        flags = []
        if CTRL.search(it['texto'] + it['contexto']):
            flags.append('formula_ilegivel')
        if re.search(r'\b(figura|gráfico|tabela|quadro|quadrinho|tirinha|tiras?(?=\s+(?:a seguir|abaixo|acima|de\s+(?-i:[A-Z])))|charge|cartum|mapa|ilustra|esquema|imagem|diagrama|planilha|janela(?= d[oae]s? (?-i:[A-Z]))|fluxograma|organograma)\b', it['contexto'] + ' ' + it['texto'], re.I):
            flags.append('pode_ter_imagem')
        if len(it['texto']) < 15:
            flags.append('texto_curto')
        it['flags'] = flags
        it['texto'] = CTRL.sub('�', it['texto'])
        it['contexto'] = CTRL.sub('�', it['contexto'])
    return items


def numerar_segmentos(items):
    """Opções de língua estrangeira reiniciam a numeração. O segmento com mais itens mantém os números;
    os demais recebem (segmento+1)*1000 + n, igual ao que parse_gabarito faz."""
    from collections import Counter
    c = Counter(i.get('segmento', 0) for i in items)
    if len(c) <= 1:
        for i in items:
            i.pop('segmento', None)
        return
    principal = c.most_common(1)[0][0]
    teto_alt = max(i['numero'] for i in items if i.get('segmento', 0) != principal)
    for i in items:
        sg = i.pop('segmento', 0)
        if sg != principal:
            i['numero'] = (sg + 1) * 1000 + i['numero']
        elif i['numero'] > teto_alt and re.match(r'^L[ÍI]NGUA (ESPANHOLA|FRANCESA|INGLESA|ITALIANA|ALEM)', i.get('secao') or ''):
            i['secao'] = ''  # numeração principal continuou depois do bloco de línguas


def parse_gabarito(path):
    """Lê tabelas 'Item ... / Gabarito ...'. Retorna {numero: 'C'|'E'|'X'} por caderno.
    Alguns PDFs trazem vários cadernos; devolve dict codigo_caderno -> {n: g}."""
    doc = fitz.open(path)
    txt = '\n'.join(p.get_text() for p in doc)
    lay = []
    for p in doc:
        # reconstrói linhas agrupando palavras com y próximo (faixas fixas cortam linhas na fronteira)
        ws_all = sorted(p.get_text('words'), key=lambda w: (w[1], w[0]))
        grupos = []
        for w in ws_all:
            if grupos and abs(grupos[-1][0][1] - w[1]) < 2.5:
                grupos[-1].append(w)
            else:
                grupos.append([w])
        for g in grupos:
            lay.append([w[4] for w in sorted(g, key=lambda w: w[0])])
    result = {}
    seq = {}
    caderno = 'default'
    pending = None
    for toks in lay:
        line = ' '.join(toks)
        mcad = re.search(r'\b(\d{3}_[A-Z0-9_]+_\d{2})\b', line)
        if mcad:
            caderno = mcad.group(1)
        if toks and toks[0].lower() in ('item', 'questão', 'questao'):
            pending = [t for t in toks[1:]]
            continue
        if toks and toks[0].lower() == 'gabarito' and pending:
            gs = toks[1:]
            for n, g in zip(pending, gs):
                if n.isdigit() and int(n) > 0 and g.upper() in ('C', 'E', 'X', 'A', 'B', 'D'):
                    seq.setdefault(caderno, []).append((int(n), g.upper()))
            pending = None
    for cad, lst in seq.items():
        segs, sg, ant = [], 0, 0
        for n, g in lst:
            if n <= ant:
                sg += 1
            segs.append((sg, n, g)); ant = n
        from collections import Counter
        cnt = Counter(x[0] for x in segs)
        principal = cnt.most_common(1)[0][0]
        result[cad] = {(n if s_ == principal else (s_ + 1) * 1000 + n): g for s_, n, g in segs}
    return result


if __name__ == '__main__':
    its = parse_prova(sys.argv[1])
    print(len(its), 'itens')
    for it in its[: int(sys.argv[2]) if len(sys.argv) > 2 else 5]:
        print(json.dumps(it, ensure_ascii=False))
    if len(sys.argv) > 3:
        print(parse_gabarito(sys.argv[3]))


def is_multipla_escolha(path):
    doc = fitz.open(path)
    t = ' '.join(doc[i].get_text() for i in range(min(3, len(doc))))
    return len(re.findall(r'(?mi)^\s*QUEST[ÃA]O\s+\d+\b[^\n]{0,40}$', t)) >= 2


def parse_prova_me(path):
    """Cadernos Cebraspe de múltipla escolha: 'Questão N', alternativas 'A texto' ... 'E texto', textos 'Texto XYZ'."""
    doc = fitz.open(path)
    rep = cabecalhos_repetidos(doc)
    qs, cur, section = [], None, ''
    texts, tid, tbuf = {}, None, []
    marca = None          # número de linha pendente
    tregs, treg = {}, None
    last_text = None
    for pno, page in enumerate(doc):
        lines = _sem_cabecalho(page, rep)
        if pagina_rascunho(lines) or pagina_capa(lines):
            continue
        margins = {}
        for c in (0, 1, -1):
            xs = [r[2] for r in lines if r[0] == c]
            if xs:
                margins[c] = min(xs)
        tip = recuo_tipico(lines)
        for col, y, x0, text, y1, xt in lines:
            pos = (pno, col, y, y1)
            m = margins.get(col, x0)
            novo_par = xt > tip.get(col, xt) + 12
            if _is_bloco(text) or text.startswith('-- PROVA'):
                continue
            if _is_section(text) and not re.match(r'^[A-E]\s', text):
                section = text.strip(' -–—')
                continue
            mt = re.match(r'^Texto\s+([A-Z0-9IVX][\w-]*)\s*$', text)
            mr = re.match(r'^Textos?\s+para\s+as?\s+quest\S*\s+(?:de\s+)?(\d+)\s*(?:a|e)\s*(\d+)', text, re.I)
            if mr:
                mt = mr
            mq = re.match(r'^QUEST[ÃA]O\s+(\d{1,3})\b\s*(<[^>]*>)?\s*$', text, re.I)
            if mt or mq:
                imediato = None
                if tid:
                    texts[tid] = ' '.join(tbuf); tregs[tid] = treg; imediato = tid
                    tid, tbuf = None, []
                if cur:
                    qs.append(cur); cur = None
                if mt:
                    tid, tbuf = (f'_r{mr.group(1)}_{mr.group(2)}' if mr else mt.group(1)), []
                    treg = [pos, pos]
                else:
                    n = int(mq.group(1))
                    if qs and n <= qs[-1]['numero']:
                        continue
                    cur = {'numero': n, 'partes': [], 'alts': {}, 'last': None, 'alt_x': None,
                           'secao': section, 'pagina': pno + 1, 'texto_ref': imediato, 'col': col, 'reg': [pos, pos]}
                continue
            if tid is not None:
                if re.fullmatch(r'\d{1,3}', text.strip()):
                    marca = text.strip()  # número de linha solto: marca a próxima linha
                    continue
                if novo_par and tbuf and FIM_FRASE.search(tbuf[-1]):
                    tbuf.append('\n\n')
                mm = re.match(r'^(\d{1,3})\s+(.*)$', text)
                if mm and x0 < xt - 2:  # número de linha à esquerda do texto, não um número que faz parte da frase
                    marca, text = mm.group(1), mm.group(2)
                tbuf.append((f'[ℓ{marca}] ' if marca else '') + text); marca = None
                treg = [treg[0] if treg else pos, pos]
                continue
            if cur is None:
                continue
            ma = re.match(r'^([A-E])\s+(.+)$', text)
            if ma and ma.group(1) == 'A' and list(cur['alts']) == ['A']:
                # um segundo 'A ...': o primeiro era parte do enunciado (ex.: "A ou B.")
                cur['partes'].append('A ' + cur['alts'].pop('A'))
                cur['last'] = None
            if ma and (x0 - m < 14 or (cur['alt_x'] is not None and abs(x0 - cur['alt_x']) < 4)) \
                    and (ma.group(1) == 'A' and not cur['alts'] or (cur['last'] and ord(ma.group(1)) == ord(cur['last']) + 1)):
                cur['alts'][ma.group(1)] = ma.group(2)
                cur['last'] = ma.group(1)
                cur['alt_x'] = x0; cur['reg'][1] = pos
                continue
            if cur['last']:
                if cur['last'] == 'E' and x0 - m < 3:
                    qs.append(cur); cur = None
                    tbuf, tid = [text], '_solto%d' % pno  # texto sem rótulo
                    treg = [pos, pos]
                    continue
                cur['alts'][cur['last']] += ' ' + text; cur['reg'][1] = pos
            else:
                cur['partes'].append(text); cur['reg'][1] = pos
    if tid:
        texts[tid] = ' '.join(tbuf); tregs[tid] = treg
    if cur:
        qs.append(cur)
    out = []
    for q in qs:
        en = re.sub(r'\s+', ' ', ' '.join(q['partes'])).strip()
        ref = re.search(r'texto\s+([A-Z0-9IVX][\w-]*)', en, re.I)
        faixa = next((k for k in texts if k.startswith('_r') and int(k.split('_')[2][0:] if False else k.split('_')[1][1:]) <= q['numero'] <= int(k.split('_')[2])), None)
        ctx_id = ref.group(1) if ref and ref.group(1) in texts else (faixa or (q['texto_ref'] if q['texto_ref'] and not q['texto_ref'].startswith('_') else None))
        ctx = texts.get(ctx_id) if ctx_id else ''
        cr = tregs.get(ctx_id) if ctx_id else None
        regs = juntar_regioes((regioes(doc, cr[0], cr[1]) if cr else []) + regioes(doc, q['reg'][0], q['reg'][1]))
        if ctx is None:
            ctx = ''
        alts = {k: re.sub(r'\s+', ' ', v).strip() for k, v in sorted(q['alts'].items())}
        flags = []
        allt = en + ' '.join(alts.values()) + ctx
        if CTRL.search(allt):
            flags.append('formula_ilegivel')
        if len(alts) < 4:
            flags.append('alternativas_incompletas')
        if re.search(r'\b(figura|gráfico|tabela|quadro|quadrinho|tirinha|tiras?(?=\s+(?:a seguir|abaixo|acima|de\s+(?-i:[A-Z])))|charge|cartum|mapa|imagem|diagrama|planilha|janela(?= d[oae]s? (?-i:[A-Z]))|fluxograma|organograma|ilustra)', en + ctx, re.I):
            flags.append('pode_ter_imagem')
        out.append({'numero': q['numero'], 'enunciado': CTRL.sub('�', en), 'contexto': CTRL.sub('�', limpa_paragrafos(ctx)),
                    'alternativas': {k: CTRL.sub('�', v) for k, v in alts.items()},
                    'secao': q['secao'], 'pagina': q['pagina'], 'flags': flags, 'regioes': regs})
    return out
