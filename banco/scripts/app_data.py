"""Gera os dados do app (pasta app/data) a partir do banco.

Uso: python3 -I scripts/app_data.py

- index.json   : uma linha por questão (o que o app precisa para escolher e agendar), carregado na abertura
- meta.json    : listas (bancas, matérias, tópicos, cadernos) e o mapa de incidência (peso e moldes por tópico)
- c/<slug>.json: conteúdo de cada matéria (enunciado, alternativas, textos-base sem repetição, análise)
- i/<slug>-N.json: imagens da matéria em WebP (data URI), em pacotes de até ~2 MB, carregadas sob demanda
"""
import base64
import io
import json
import os
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uma_questao import adapta  # noqa: E402

from PIL import Image

OUT = '../app/data'
os.makedirs(OUT + '/c', exist_ok=True)
os.makedirs(OUT + '/i', exist_ok=True)
for d in ('c', 'i'):
    for f in os.listdir(f'{OUT}/{d}'):
        os.remove(f'{OUT}/{d}/{f}')


def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'x'


con = sqlite3.connect('data/questoes.db')
ia = {}
for qid, res in con.execute('select id, resultado from ia_resultados'):
    try:
        ia[qid] = json.loads(res)
    except Exception:
        pass

cols = 'id banca orgao concurso ano cargo formato numero contexto enunciado alternativas gabarito anulada materia topico ' \
       'justificativa_banca fonte_pdf fonte_url pagina imagens'.split()
rows = [dict(zip(cols, r)) for r in con.execute(f"select {', '.join(cols)} from questoes order by fonte_pdf, numero")]

# questões repetidas entre cadernos: mesmo grupo (dg) para todas; as não representantes ganham a flag 64
import importlib.util as _u
_s = _u.spec_from_file_location('lotes', os.path.join(os.path.dirname(__file__), 'lotes.py')); _l = _u.module_from_spec(_s); _s.loader.exec_module(_l)
dup = _l.duplicatas(con)
_quar = _l.quarentena(con)  # gabarito suspeito: fica fora do app até ser corrigido
rows = [r for r in rows if r['id'] not in _quar]
grupo = {}
for qid, rep in dup.items():
    grupo.setdefault(rep, len(grupo))
dg = {qid: grupo[rep] for qid, rep in dup.items()}
dg.update({rep: g for rep, g in grupo.items()})

bancas, materias, topicos, cadernos, moldes = [], [], [], [], []
def idx(lst, v):
    if v not in lst:
        lst.append(v)
    return lst.index(v)

cad_info = {}
index = []
conteudo = defaultdict(lambda: {'textos': {}, 'q': {}})
texto_id = {}
imgs_por_materia = defaultdict(list)
inc = defaultdict(lambda: {'n': Counter(), 'moldes': Counter()})

# versões formatadas (scripts/formatar.py): texto com LaTeX e tabelas no lugar do recorte da prova.
# A repetida herda a do representante. O recorte só continua quando a figura não cabe em texto (precisa_imagem).
fmt = {}
if con.execute("select 1 from sqlite_master where name='formatacao'").fetchone():
    for fid, fctx, fen, falt, fimg in con.execute('select id, contexto, enunciado, alternativas, precisa_imagem from formatacao'):
        fmt[fid] = (fctx, fen, falt, fimg)
n_fmt = 0
for r in rows:
    f = fmt.get(r['id']) or fmt.get(dup.get(r['id']))
    if f:
        n_fmt += 1
        if f[0] is not None:
            r['contexto'] = f[0]
        r['enunciado'] = f[1]
        if f[2]:
            r['alternativas'] = f[2]
        if not f[3]:
            r['imagens'] = '[]'
    r['contexto'], r['enunciado'] = adapta(r['contexto']), adapta(r['enunciado'])  # cada tela é uma questão só (uma_questao.py)
    a = ia.get(r['id'])
    materia, topico = r['materia'] or 'Não classificada', r['topico'] or ''
    if a and ' > ' in (a.get('materia_topico') or ''):
        materia, topico = a['materia_topico'].split(' > ', 1)
    if materia in ('', None):
        materia = 'Não classificada'
    banca = 'Cebraspe' if r['banca'] in ('Cebraspe', 'Cespe') else r['banca']
    ci = idx(cadernos, r['fonte_pdf'])
    if ci not in cad_info:
        cad_info[ci] = {'banca': banca, 'orgao': r['orgao'] or r['concurso'], 'ano': r['ano'], 'cargo': (r['cargo'] or '')[:90],
                        'formato': r['formato'], 'url': r['fonte_url'] if (r['fonte_url'] or '').startswith('https://') else '', 'n': 0}
    cad_info[ci]['n'] += 1
    ms = slug(materia)
    c = conteudo[ms]
    tid = None
    if r['contexto']:
        tid = texto_id.get(r['contexto'])
        if tid is None:
            tid = texto_id[r['contexto']] = f't{len(texto_id)}'
        c['textos'][tid] = r['contexto']
    imgs = json.loads(r['imagens'] or '[]')
    q = {'e': r['enunciado']}
    if tid:
        q['t'] = tid
    if r['alternativas']:
        q['a'] = json.loads(r['alternativas'])
    if r['justificativa_banca']:
        q['j'] = r['justificativa_banca']
    if imgs:
        q['i'] = [os.path.basename(p) for p in imgs]
        imgs_por_materia[ms] += [p for p in imgs if os.path.exists(p)]
    if r['pagina']:
        q['p'] = r['pagina']
    gconf = ''
    if a:
        q['x'] = {k2: a.get(k1) for k1, k2 in (('molde', 'm'), ('conceito_chave', 'k'), ('tipo_cobranca', 'c'), ('explicacao', 'x'),
                                              ('observacao', 'o'), ('transcricao', 'r'), ('confianca', 'f'), ('gabarito_confere', 'g'), ('conteudo', 'n'))
                  if a.get(k1)}
        gconf = a.get('gabarito_confere') or ''
        at = a.get('atualizada')
        if isinstance(at, dict) and at.get('enunciado') and at.get('gabarito'):
            # versão atualizada pela norma vigente: o app mostra esta e corrige pelo gabarito dela
            q['x']['u'] = {k2: at.get(k1) for k1, k2 in (('contexto', 't'), ('enunciado', 'e'), ('alternativas', 'a'), ('gabarito', 'g'),
                                                        ('explicacao', 'x'), ('fonte', 's')) if at.get(k1)}
    c['q'][r['id']] = q
    u = q.get('x', {}).get('u')
    flags = (1 if imgs else 0) | (2 if a else 0) | (4 if gconf == 'nao' else 0) | (8 if gconf == 'incerto' else 0) | (16 if r['justificativa_banca'] else 0) \
        | (32 if u else 0) | (64 if r['id'] in dup else 0)
    if u:
        q['g0'] = r['gabarito'] or ''  # gabarito oficial da questão original
    index.append([r['id'], idx(bancas, banca), r['ano'] or 0, ci, r['numero'], 'C' if r['formato'] == 'CE' else 'M',
                  idx(materias, materia), idx(topicos, topico) if topico else -1, (u['g'] if u else r['gabarito']) or '', int(r['anulada'] or 0), flags,
                  idx(moldes, a['molde']) if a and a.get('molde') else -1, dg.get(r['id'], -1)])
    ra = a.get('regra_antiga') if (a and u) else None
    # a repetida só ganha cartão próprio se a sua questão sobre a regra antiga for diferente da do representante
    ra_rep = ((ia.get(dup[r['id']]) or {}).get('regra_antiga') or {}) if r['id'] in dup else {}
    if isinstance(ra, dict) and ra.get('enunciado') and ra.get('gabarito') and ra.get('enunciado') != ra_rep.get('enunciado'):
        # segunda questão nova a partir da desatualizada: cobra que a regra antiga não vale mais (cartão próprio, flag 128)
        rid = r['id'] + '~r'
        c['q'][rid] = {'e': ra['enunciado'], 'x': {'x': ra.get('explicacao') or '', 'g': 'sim', **({'n': a['conteudo']} if a.get('conteudo') else {})}, 'ra': {'s': ra.get('fonte') or '', 'o': r['id']}}
        if ra.get('alternativas'):
            c['q'][rid]['a'] = ra['alternativas']
        index.append([rid, idx(bancas, banca), r['ano'] or 0, ci, r['numero'], 'C' if r['formato'] == 'CE' else 'M',
                      idx(materias, materia), idx(topicos, topico) if topico else -1, ra['gabarito'], 0, 2 | 128, -1, -1])
    if not r['anulada'] and r['id'] not in dup:  # repetida conta uma vez na incidência
        k = (materia, topico)
        inc[k]['n'][banca] += 1
        if a and a.get('molde'):
            inc[k]['moldes'][a['molde']] += 1

# imagens: WebP, no máximo 1100 px de largura, em pacotes por matéria
img_pack = {}
for ms, paths in imgs_por_materia.items():
    pack, tam, k = {}, 0, 0
    def grava():
        global k
    for p in sorted(set(paths)):
        im = Image.open(p)
        if im.mode not in ('RGB', 'L'):
            im = im.convert('RGB')
        if im.width > 1100:
            im = im.resize((1100, round(im.height * 1100 / im.width)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=62, method=6)
        uri = 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()
        if tam + len(uri) > 2_000_000 and pack:
            json.dump(pack, open(f'{OUT}/i/{ms}-{k}.json', 'w'), separators=(',', ':'))
            pack, tam, k = {}, 0, k + 1
        pack[os.path.basename(p)] = uri
        img_pack[os.path.basename(p)] = f'{ms}-{k}'
        tam += len(uri)
    if pack:
        json.dump(pack, open(f'{OUT}/i/{ms}-{k}.json', 'w'), separators=(',', ':'))

for ms, c in conteudo.items():
    for q in c['q'].values():
        if 'i' in q:
            q['i'] = [[img_pack[f], f] for f in q['i'] if f in img_pack]
    # o caractere de substituição (símbolo perdido no PDF) vai escapado: o publicador recusa o literal
    open(f'{OUT}/c/{ms}.json', 'w').write(json.dumps(c, ensure_ascii=False, separators=(',', ':')).replace('\ufffd', '\\ufffd'))

meta = {'bancas': bancas, 'materias': materias, 'slugs': [slug(m) for m in materias], 'topicos': topicos, 'moldes': moldes,
        'cadernos': [dict(cad_info[i], id=i) for i in range(len(cadernos))],
        'incidencia': [{'materia': m, 'topico': t, 'n': dict(v['n']), 'moldes': v['moldes'].most_common(8)}
                       for (m, t), v in sorted(inc.items(), key=lambda kv: -sum(kv[1]['n'].values()))],
        'gerado': __import__('datetime').date.today().isoformat()}
json.dump(meta, open(f'{OUT}/meta.json', 'w'), ensure_ascii=False, separators=(',', ':'))
with open(f'{OUT}/index.json', 'w') as f:
    f.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in index) + '\n]\n')

tot = lambda d: sum(os.path.getsize(os.path.join(d, x)) for x in os.listdir(d))
print(f'{len(index)} questões | index {os.path.getsize(OUT + "/index.json")/1e6:.1f} MB | meta {os.path.getsize(OUT + "/meta.json")/1e3:.0f} KB | '
      f'conteúdo {tot(OUT + "/c")/1e6:.1f} MB em {len(os.listdir(OUT + "/c"))} arquivos | imagens {tot(OUT + "/i")/1e6:.1f} MB em {len(os.listdir(OUT + "/i"))} pacotes')
print(f'formatadas (sem recorte da prova, salvo figura): {n_fmt}')
