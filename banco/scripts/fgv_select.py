"""Seleciona, do índice da FGV, os cadernos (tipo 1) de cargos de economia e os gabaritos definitivos do mesmo concurso."""
import json, re, sys
idx = json.load(open('raw/fgv_index.json'))
ECON = re.compile(r'(?<!bibliot)(?<!biblio)econom(ia|ista|icas?|ico-financeir|ico_financeir)|economico-financeir|economico_financeir|macroecon|microecon|financas-publicas|financas_publicas', re.I)
EXCL = re.compile(r'hipossuficient|bibliotec|edital|resultado|convoca|recurso|justificativa|padrao|discursiv|gabarito|retifica|homolog|demanda|locais|comunicado|relacao|inscri|desenvolvimento_economico_-_advogado|advogado|ambiental|engenh|arquitet|geolog|_(ANAADV|ANAAMB)', re.I)
TIPO1 = re.compile(r'tipo[-_ ]?0?1(?!\d)|_t01|tipo_01', re.I)
sel = []
for s, v in idx.items():
    provas = []
    for p in v['pdfs']:
        fn = p.split('/')[-1]
        if ECON.search(fn) and not EXCL.search(fn):
            if re.search(r'tipo|_t0', fn, re.I) and not TIPO1.search(fn):
                continue
            provas.append(p)
    if not provas:
        continue
    gabs = [p for p in v['pdfs'] if re.search(r'gabarito', p.split('/')[-1], re.I) and re.search(r'defin', p.split('/')[-1], re.I) and not re.search(r'discurs|padrao|justific', p.split('/')[-1], re.I)]
    if not gabs:  # fallback: qualquer gabarito
        gabs = [p for p in v['pdfs'] if re.search(r'gabarito', p.split('/')[-1], re.I) and not re.search(r'discurs|padrao|justific|preliminar', p.split('/')[-1], re.I)]
    sel.append({'concurso': s, 'titulo': v['title'], 'provas': provas, 'gabaritos': gabs})
json.dump(sel, open('raw/fgv_selecao.json', 'w'), ensure_ascii=False, indent=1)
print(len(sel), 'concursos', sum(len(x['provas']) for x in sel), 'provas', sum(len(x['gabaritos']) for x in sel), 'gabaritos')
for x in sel:
    print(x['concurso'], len(x['provas']), len(x['gabaritos']), '|', ', '.join(p.split('/')[-1][:60] for p in x['provas'][:3]))
