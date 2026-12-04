"""Arquivo antigo do Cespe (2003-2017): seleciona cadernos de economia PELO CONTEÚDO.

1) Filtra concursos de órgãos relevantes para economista (lista ORGAOS).
2) Baixa os cadernos objetivos tipo I que têm gabarito definitivo correspondente.
3) Um caderno de conhecimentos específicos é "de economia" se o texto tiver cabeçalhos/termos de economia suficientes.
4) Inclui os cadernos de conhecimentos básicos do mesmo concurso destinados à mesma área/cargo.
Gera raw/cespe_antigo_selecao.json no formato de raw/cebraspe_selecao.json. Cadernos não selecionados são apagados.
"""
import json, os, re, sys, time, unicodedata, urllib.request, urllib.parse
import fitz
def fix(s):
    if s and ('Ã' in s or 'â\x80' in s):
        try:
            return s.encode('latin-1').decode('utf-8')
        except Exception:
            return s
    return s
def n(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper()
ORGAOS = re.compile(r'^(_antigos/)?(\d{4}/)?(BACEN|BCB|IPEA|TCU|CGU|STN|MPU|MPOG|MP_|MDIC|ANAC|ANATEL|ANCINE|ANEEL|ANP|ANS|ANTAQ|ANTT|ANVISA|ANA_|ANA20|PREVIC|SUSEP|CVM|FUNPRESP|SERPRO|EMBRAPA|IBGE|SUFRAMA|BASA|BNB|BRB|CEF|CAIXA|BB_|PETROBRAS|TCE|TCDF|TCM|SEFAZ|SEGER|SEPLAG|SEAD|SEFIN|SEEC|SECONT|CAMARA|CD_|SENADO|ABIN|EBSERH|FUB|MS_|MI_|MTE|MPS|MEC|MCT|MCTI|INPI|INMETRO|IBAMA|ICMBIO|DPU|AGU|PGFN|MPE|MPC|DATAPREV|CODEVASF|SUDENE|SUDAM|INCRA|FINEP|CNPQ|CAPES|DNIT|EPE|TRANSPETRO|CPRM|HEMOBRAS|PRF|DEPEN|MRE|IRBR|ECONOM|SAEB|SEGEP|SEPLAN)', re.I)
ECON_HDR = re.compile(r'\b(MICROECONOMIA|MACROECONOMIA|ECONOMIA|TEORIA ECONOMICA|ECONOMIA DO SETOR PUBLICO|ECONOMIA BRASILEIRA|ECONOMIA INTERNACIONAL|ECONOMETRIA|POLITICA ECONOMICA|FINANCAS PUBLICAS)\b')
ECON_KEYS = ['microecon', 'macroecon', 'teoria econ', 'elasticidade', 'curva de demanda', 'curva de oferta', 'custo marginal', 'receita marginal',
             'monop', 'oligop', 'concorrência perfeita', 'teoria da firma', 'utilidade', 'curva de indiferen', 'bem público', 'bens públicos', 'externalidade',
             'equilíbrio de nash', 'teoria dos jogos', 'is-lm', 'is/lm', 'multiplicador', 'curva de phillips', 'pib', 'produto interno', 'inflação',
             'política monetária', 'política fiscal', 'balanço de pagamentos', 'taxa de câmbio', 'contas nacionais', 'crescimento econômico', 'solow',
             'keynes', 'propensão marginal', 'demanda agregada', 'oferta agregada', 'econometr', 'mínimos quadrados', 'regressão', 'déficit público',
             'dívida pública', 'tributação', 'peso morto', 'excedente do consumidor', 'seleção adversa', 'risco moral', 'vantagem comparativa', 'pareto']
def econ_score(txt):
    t = txt.lower()
    return sum(1 for k in ECON_KEYS if k in t)
SKIP = re.compile(r'BIBLIOTEC|DISCURSIV|CURSO DE FORMACAO|PROGRAMA DE CAPACITACAO|PADRAO|JUSTIFICATIVA|PRELIMINAR|ESPECIAL|AMPLIADA|BRAILLE|LIBRAS|NIVEL MEDIO|LEDOR|ADAPTADA')

idx = json.load(open('raw/cespe_antigo_index.json'))
CACHE_F = 'raw/cespe_antigo_decisoes.json'
CACHE = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}
def baixar(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return True
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    try:
        data = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(url, safe=':/?=&%'), headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
    except Exception as e:
        print('ERR', url, e, flush=True); return False
    if data[:4] != b'%PDF':
        return False
    open(dest, 'wb').write(data); time.sleep(0.4)
    return True

def stem(fn):
    return re.sub(r'\.PDF$', '', fn.upper())

sel = []
for slug, v in sorted(idx.items()):
    if not ORGAOS.match(slug):
        continue
    cad, gab = [], {}
    for url, txt in v['links']:
        txt = fix(txt)
        d = n(txt); fn = url.split('/')[-1]
        if SKIP.search(d):
            continue
        if 'GABARITO' in d and 'DEFINITIV' in d:
            gab[stem(fn)] = (url, txt)
        elif re.search(r'CADERNO|PROVA OBJETIVA|PROVAS OBJETIVAS', d) and not re.search(r'GABARITO', d):
            if re.search(r'TIPO (I|1)\b', d) or re.search(r'_0?1$', stem(fn)) or 'TIPO' not in d:
                cad.append((url, txt))
    def gab_de(fn):
        s = stem(fn)
        for k, val in gab.items():
            core = re.sub(r'^(GAB(ARITO)?_?(OFICIAL_)?DEFINITIVO_?|GAB_)', '', k, flags=re.I)
            core = re.sub(r'^[A-Z0-9]+_GAB_DEFINITIVO_', '', core)
            if core == s or k.endswith(s) or s.endswith(core):
                return val
        return None
    pares = [(u, t, gab_de(u.split('/')[-1])) for u, t in cad]
    pares = [p for p in pares if p[2]]
    if not pares:
        continue
    base = os.path.join('raw/pdf/cespe_antigo', slug.replace('/', '_'))
    esp_econ, basicos = [], []
    for u, t, g in pares:
        dest = os.path.join(base, u.split('/')[-1])
        if CACHE.get(dest) == 'nao':
            continue
        if not baixar(u, dest):
            continue
        try:
            txt = '\n'.join(p.get_text() for p in fitz.open(dest))
        except Exception:
            continue
        T = n(txt)
        hdr = 0; terms = econ_score(txt)
        is_basico = bool(re.search(r'BASICO|GERAIS|COMUNS', n(t))) or 'CONHECIMENTOS BASICOS' in T[:3000] and 'CONHECIMENTOS ESPECIFICOS' not in T
        CACHE[dest] = 'basico' if is_basico else ('econ' if terms >= 10 else 'nao')
        if is_basico:
            basicos.append((u, t, g, dest))
        elif terms >= 10:
            esp_econ.append((u, t, g, dest, hdr, terms))
        else:
            os.remove(dest)
    json.dump(CACHE, open(CACHE_F, 'w'), indent=0)
    if not esp_econ:
        for b in basicos:
            os.path.exists(b[3]) and os.remove(b[3])
        continue
    # básicos: se a descrição indicar áreas/cargos, exige coincidência com as áreas dos específicos
    def nums(d):
        out = set()
        for m in re.finditer(r'(?:AREAS?|CARGOS?)\s+((?:\d+|\s|,|\bAO?\b|\bE\b)+)', d):
            for a, b in re.findall(r'(\d+)(?:\s*AO?\s*(\d+))?', m.group(1)):
                out |= set(range(int(a), int(b or a) + 1))
        return out
    alvo = set().union(*[nums(n(e[1])) for e in esp_econ])
    keep_b = []
    for u, t, g, dest in basicos:
        ns = nums(n(t))
        if (not ns and len(basicos) == 1) or (ns and alvo and ns & alvo) or (not ns and re.search(r'TODOS', n(t))):
            keep_b.append((u, t, g, dest))
        else:
            os.remove(dest)
    provas, gabs = [], []
    for item in [e[:4] for e in esp_econ] + keep_b:
        u, t, g, dest = item
        baixar(g[0], os.path.join(base, g[0].split('/')[-1]))
        provas.append({'desc': t, 'arquivo': u.split('/')[-1], 'url': u, 'data': None})
        gabs.append({'desc': g[1], 'arquivo': g[0].split('/')[-1], 'url': g[0], 'data': None})
    m = re.search(r'(20\d{2})', slug) or re.search(r'_(\d{2})(?:_|$)', slug)
    ano = (int(m.group(1)) if len(m.group(1)) == 4 else 2000 + int(m.group(1))) if m else None
    sel.append({'concurso': 'ANT_' + slug.replace('/', '_'), 'nome': fix(v['title']) or slug, 'ano': ano, 'cargos_econ': sorted(alvo),
                'cargos': [e[1] for e in esp_econ], 'provas': provas, 'gabaritos': gabs, 'base': base})
    print(slug, ano, 'especificos econ:', len(esp_econ), 'basicos:', len(keep_b), flush=True)
json.dump(sel, open('raw/cespe_antigo_selecao.json', 'w'), ensure_ascii=False, indent=1)
json.dump(CACHE, open(CACHE_F, 'w'), indent=0)
print(len(sel), 'concursos', sum(len(x['provas']) for x in sel), 'cadernos')
