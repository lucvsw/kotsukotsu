"""Monta data/questoes.db a partir dos PDFs baixados (Cebraspe + FGV).

Uso: python3 -I scripts/build_db.py
"""
import json
import os
import re
import sqlite3
import sys
import unicodedata
from difflib import SequenceMatcher

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import cebraspe_parse as cp  # noqa: E402
import fgv_parse as fp       # noqa: E402
from classify import classify  # noqa: E402

DB = 'data/questoes.db'
LOG = []
PAIRS = []


def nrm(s):
    return re.sub(r'[^a-z0-9 ]', ' ', unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower())


def sim(a, b):
    return SequenceMatcher(None, nrm(a), nrm(b)).ratio()


GENERICAS = set('analista tecnico legislativo legislativa judiciario judiciaria area especialidade especializado apoio tipo turno manha tarde '
                'de do da dos das e em a o nivel superior prova ns cns cargo grupo agente auditor auditora controle externo consultor '
                'gestao publica publico municipal estado fiscal ii iii i'.split())


def palavras(s):
    s = re.sub(r'(cns?|ns|e\dcns)\d+\w*', ' ', nrm(s))
    return {w[:6] for w in s.split() if len(w) > 2 and w not in GENERICAS and not w.isdigit()}


SCHEMA = """
DROP TABLE IF EXISTS questoes;
CREATE TABLE questoes (
  id TEXT PRIMARY KEY,
  banca TEXT, orgao TEXT, concurso TEXT, ano INTEGER, cargo TEXT,
  formato TEXT,            -- CE (certo/errado) ou ME (múltipla escolha)
  numero INTEGER,
  contexto TEXT,           -- texto-base / comando compartilhado
  enunciado TEXT,
  alternativas TEXT,       -- JSON {A:..., B:...} (ME)
  gabarito TEXT,           -- C/E ou A–E
  anulada INTEGER,
  materia TEXT, topico TEXT, conf_classificacao TEXT,
  secao_caderno TEXT,
  flags TEXT,              -- JSON: formula_ilegivel, pode_ter_imagem...
  justificativa_banca TEXT, -- quando o caderno traz a justificativa oficial (cadernos MATRIZ do Cebraspe)
  fonte_pdf TEXT, fonte_url TEXT, pagina INTEGER,
  regioes TEXT,            -- JSON [[pagina, x0, y0, x1, y1], ...] posição no PDF (texto-base + questão)
  imagens TEXT             -- JSON lista de PNGs recortados (questões com fórmula/figura)
);
"""


CODIGO_DIAGRAMACAO = re.compile(r'\s*<<[^<>\s]{5,120}>>')  # ex.: <<F1501279_\\&2308_P220001A01I1&2308\\_Qt1>>


def insert(con, row):
    for c in ('enunciado', 'contexto', 'alternativas', 'justificativa_banca'):
        if isinstance(row.get(c), str):
            row[c] = CODIGO_DIAGRAMACAO.sub('', row[c])
    cols = list(row)
    con.execute(f"INSERT OR REPLACE INTO questoes ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                [row[c] for c in cols])


# ---------------------------------------------------------------- Cebraspe
CADERNO = re.compile(r'_(\d{3}|C[BG]\d)_\d{2}(?=_|\.|$)')

def build_cebraspe(con, arquivo='raw/cebraspe_selecao.json'):
    sel = json.load(open(arquivo))
    total = 0
    for c in sel:
        base = c.get('base') or os.path.join('raw/pdf/cebraspe', c['concurso'])
        gab_cache = {}
        for g in c['gabaritos']:
            path = os.path.join(base, g['arquivo'])
            if os.path.exists(path):
                try:
                    gab_cache[g['arquivo']] = (g, cp.parse_gabarito(path))
                except Exception as e:
                    LOG.append(f'gab-erro {path} {e}')
        for p in c['provas']:
            path = os.path.join(base, p['arquivo'])
            if not os.path.exists(path):
                continue
            try:
                me = cp.is_multipla_escolha(path)
                if me:
                    items = [dict(q, texto=q['enunciado']) for q in cp.parse_prova_me(path)]
                else:
                    items = cp.parse_prova(path)
            except Exception as e:
                LOG.append(f'prova-erro {path} {e}'); continue
            if not items:
                LOG.append(f'sem-itens {path}'); continue
            if me:
                if sum(1 for q in items if not q.get('alternativas')) > 0.5 * len(items):
                    LOG.append(f'discursiva-ignorada {path}'); continue
                items = [q for q in items if q.get('alternativas')]
            # escolhe gabarito: nome do arquivo, depois descrição, depois sobreposição de números
            stem = re.sub(r'\.pdf$', '', p['arquivo'], flags=re.I).upper()
            best, best_score = None, 0
            nums = {it['numero'] for it in items}
            cod = CADERNO.search(stem)
            for fn, (g, cads) in gab_cache.items():
                # nunca usar o gabarito de outro caderno numerado (SUSEP 2025: o 001 recebeu o do 002)
                cg = CADERNO.search(fn.upper())
                if cod and cg and cod.group(1) != cg.group(1):
                    continue
                for cad, gm in cads.items():
                    score = 0
                    if stem in fn.upper() or cad.upper() == stem:
                        score += 10
                    score += 3 * sim(p['desc'].upper().replace('PROVA OBJETIVA', ''), g['desc'].upper().replace('GABARITO DEFINITIVO', '').replace('GABARITOS OFICIAIS DEFINITIVOS', ''))
                    overlap = len(nums & set(gm)) / max(len(nums), 1)
                    score += 2 * overlap
                    if overlap < 0.8:
                        score -= 5
                    if score > best_score:
                        best, best_score = gm, score
            if best is None:
                LOG.append(f'sem-gabarito {path}'); continue
            ano = int((p.get('data') or str(c['ano']))[:4])
            cargo = re.sub(r'^PROVA OBJETIVA\s*[–-]\s*', '', p['desc'], flags=re.I)
            if re.search(r'B[AÁ]SICOS|GERAIS|COMUNS|TODOS', cargo, re.I) and c['cargos']:
                cargo = cargo + ' (' + '; '.join(c['cargos'])[:150] + ')'
            elif not re.search(r'econom', cargo, re.I) and c['cargos']:
                cargo = '; '.join(c['cargos'])[:200]
            n_ok = 0
            for it in items:
                g = best.get(it['numero'])
                if g is None:
                    continue
                alts = it.get('alternativas')
                just = None
                mj = re.search(r'\s*JUSTIFICATIVA\s*[-–]\s*', it['texto'])
                if mj:
                    just = it['texto'][mj.end():].strip()
                    it['texto'] = it['texto'][:mj.start()].strip()
                    jg = re.match(r'(CERTO|ERRADO)', just)
                    if jg and g in ('C', 'E') and jg.group(1)[0] != g:
                        LOG.append(f"justificativa-diverge {path} item {it['numero']} gab={g} just={jg.group(1)}")
                mat, top, conf = classify(it['secao'], it['texto'] + ' ' + ' '.join((alts or {}).values()), it['contexto'])
                insert(con, {
                    'id': f"CEB-{c['concurso']}-{stem}-{it['numero']}",
                    'banca': 'Cebraspe', 'orgao': c['nome'], 'concurso': c['concurso'], 'ano': ano, 'cargo': cargo,
                    'formato': 'ME' if me else 'CE', 'numero': it['numero'], 'contexto': it['contexto'], 'enunciado': it['texto'],
                    'alternativas': json.dumps(alts, ensure_ascii=False) if alts else None,
                    'gabarito': None if g == 'X' else g, 'anulada': int(g == 'X'),
                    'materia': mat, 'topico': top, 'conf_classificacao': conf, 'secao_caderno': it['secao'],
                    'flags': json.dumps(it['flags']), 'justificativa_banca': just,
                    'fonte_pdf': path, 'fonte_url': p['url'], 'pagina': it['pagina'],
                    'regioes': json.dumps(it.get('regioes', [])), 'imagens': None})
                n_ok += 1
            total += n_ok
            if len(items) < 0.8 * len(best):
                LOG.append(f'extracao-incompleta {path} extraidos={len(items)} gabarito={len(best)}')
            if n_ok < 0.7 * len(items):
                LOG.append(f'pareamento-fraco {path} itens={len(items)} com_gab={n_ok}')
    return total


# ---------------------------------------------------------------- FGV
DEFINITIVO = {}


def build_fgv(con):
    sel = json.load(open('raw/fgv_selecao.json'))
    total = 0
    for c in sel:
        base = os.path.join('raw/pdf/fgv', c['concurso'])
        gabs = {}
        ano = None
        for g in c['gabaritos']:
            path = os.path.join(base, g.split('/')[-1])
            if not os.path.exists(path):
                continue
            try:
                gabs.update({(path, k): v for k, v in fp.parse_gabarito(path).items()})
                import fitz
                DEFINITIVO[path] = bool(re.search(r'definitiv', ' '.join(pg.get_text() for pg in fitz.open(path))[:3000] + path, re.I))
                if ano is None:
                    import fitz
                    t = fitz.open(path)[0].get_text()
                    m = re.search(r'\d{1,2}/\d{1,2}/(20\d{2})', t) or re.search(r'\b(20\d{2})\b', t)
                    ano = int(m.group(1)) if m else None
            except Exception as e:
                LOG.append(f'gab-erro {path} {e}')
        if ano is None:
            m = re.search(r'(\d{2,4})$', c['concurso'])
            ano = (2000 + int(m.group(1)) if len(m.group(1)) == 2 else int(m.group(1))) if m else None
        orgao = re.sub(r'^Concurso P[úu]blico para (a|o|as|os)?\s*', '', c['titulo']).split('|')[0].strip()
        for purl in c['provas']:
            fn = purl.split('/')[-1]
            path = os.path.join(base, fn)
            if not os.path.exists(path):
                continue
            try:
                qs = fp.parse_prova(path)
            except Exception as e:
                LOG.append(f'prova-erro {path} {e}'); continue
            if len(qs) < 10:
                LOG.append(f'poucas-questoes {path} {len(qs)}'); continue
            if sum(1 for q in qs if not q['alternativas']) > 0.5 * len(qs):
                LOG.append(f'discursiva-ignorada {path}'); continue
            qs = [q for q in qs if q['alternativas']]
            cargo_txt = re.sub(r'(cns?\w*\d+)?[_-]?tipo[-_ ]?0?1.*$', '', fn, flags=re.I)
            cargo_txt = re.sub(r'[_-]+', ' ', re.sub(r'\.pdf$', '', cargo_txt, flags=re.I)).strip()
            code = re.search(r'(cns?\d{2,3}|ns\d{2,3}|e\dcns\d+|a\d{2})', fn, re.I)
            nums = {q['numero'] for q in qs}
            import fitz
            capa = nrm(' '.join(fitz.open(path)[i].get_text() for i in range(min(2, fitz.open(path).page_count))))
            tc = set(re.findall(r'\b(manha|tarde|noite)\b', capa))
            turno_capa = re.search(r'manha|tarde|noite', tc.pop()) if len(tc) == 1 else None
            best, bs = None, -1
            for (gp, title), gm in gabs.items():
                mt = re.search(r'tipo\s*0?(\d)|\s-\s(\d)\s-\s|-\s*(\d)\s*$', title, re.I)
                tipo = next((x for x in (mt.groups() if mt else []) if x), None)
                if tipo and tipo != '1':
                    continue
                comuns = palavras(cargo_txt) & palavras(title)
                if not comuns:
                    continue
                s = 0.5 * sim(cargo_txt, title) + len(comuns) / max(len(palavras(title)), 1)
                if code and code.group(1).lower() in nrm(title).replace(' ', ''):
                    s += 1
                ov = len(nums & set(gm)) / max(len(nums), 1)
                if ov < 0.8:
                    continue
                # turno no nome do caderno (manhã/tarde) e gabarito do mesmo tamanho que o caderno
                turno = re.search(r'manh[aã]|tarde|noite', nrm(fn)) or turno_capa
                if turno:
                    tt = nrm(title)
                    if turno.group(0)[:4] in tt:
                        s += 0.5
                    elif re.search(r'manh[aã]|tarde|noite', tt):
                        s -= 0.5
                s += 0.3 * min(len(nums), len(gm)) / max(len(nums), len(gm), 1)
                if DEFINITIVO.get(gp):
                    s += 1.0  # gabarito definitivo prevalece sobre o preliminar
                if s > bs:
                    best, bs, btitle = gm, s, title
            if best is None:
                LOG.append(f'sem-gabarito {path}'); continue
            PAIRS.append(f'{bs:.2f} | {fn[:70]} -> {btitle[:90]}')
            if bs < 0.35 and len(gabs) > 1:
                LOG.append(f'pareamento-incerto {path} score={bs:.2f}')
            n_ok = 0
            for q in qs:
                g = best.get(q['numero'])
                if g is None:
                    continue
                mat, top, conf = classify(q['secao'], q['enunciado'] + ' ' + ' '.join(q['alternativas'].values()), q.get('contexto', ''))
                insert(con, {
                    'id': f"FGV-{c['concurso']}-{re.sub(r'.pdf$', '', fn, flags=re.I)[:60]}-{q['numero']}",
                    'banca': 'FGV', 'orgao': orgao, 'concurso': c['concurso'], 'ano': ano, 'cargo': cargo_txt,
                    'formato': 'ME', 'numero': q['numero'], 'contexto': q.get('contexto', ''), 'enunciado': q['enunciado'],
                    'alternativas': json.dumps(q['alternativas'], ensure_ascii=False),
                    'gabarito': None if g == 'X' else g, 'anulada': int(g == 'X'),
                    'materia': mat, 'topico': top, 'conf_classificacao': conf, 'secao_caderno': q['secao'],
                    'flags': json.dumps(q['flags']), 'fonte_pdf': path, 'fonte_url': purl, 'pagina': q['pagina'],
                    'regioes': json.dumps(q.get('regioes', [])), 'imagens': None})
                n_ok += 1
            total += n_ok
    return total


if __name__ == '__main__':
    os.makedirs('data', exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    nc = build_cebraspe(con) if os.path.exists('raw/cebraspe_selecao.json') else 0
    if os.path.exists('raw/cespe_antigo_selecao.json'):
        na = build_cebraspe(con, 'raw/cespe_antigo_selecao.json')
        print('Cespe antigo:', na)
    nf = build_fgv(con) if os.path.exists('raw/fgv_selecao.json') else 0
    con.commit()
    print('Cebraspe:', nc, '| FGV:', nf)
    open('data/build_log.txt', 'w').write('\n'.join(LOG))
    open('data/pareamento_fgv.txt', 'w').write('\n'.join(sorted(PAIRS)))
    print(len(LOG), 'avisos em data/build_log.txt')
