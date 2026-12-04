"""Seleciona provas objetivas + gabaritos definitivos de cargos de economia nos concursos do Cebraspe."""
import json, os, re, glob, unicodedata

def n(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper()

ECON = re.compile(r'ECONOMI|CIENCIAS ECONOMICAS|ECONOMISTA|ECONOMICO[- ]FINANCEIR')
WHITE = re.compile(r'^(TCU_\d+_AUFC|CGU_\d+_AFFC|SUSEP_\d+|IRBR_\d+_DIPLOMACIA|SEEC_AUDITOR_\d+|MPU_\d+)$')
SKIP = re.compile(r'TECNOLOGIA|INFORMACAO|ENGENHARIA|NIVEL MEDIO|TECNICO|MEDIC|SAUDE|ARQUITET|DIREITO|JURIDIC|PROCURADOR|LIBRAS|BRAILLE')
sel = []
for fn in sorted(glob.glob('raw/cebraspe_api/*.json')):
    try:
        d = json.load(open(fn))
    except Exception:
        continue
    cargos = d.get('eventoCargos') or []
    econ_ids = set()
    for c in cargos:
        a = n(c.get('area'))
        if ECON.search(a) and 'BIBLIOTEC' not in a:
            m = re.search(r'CARGO\s*(\d+)', a)
            econ_ids.add(int(m.group(1)) if m else int(c['idArea']) if str(c.get('idArea', '')).isdigit() else None)
    econ_ids.discard(None)
    arqs = (d.get('arquivosGabarito') or []) + (d.get('arquivosEdital') or [])
    def url(a):
        if a.get('isGuid'):
            return 'https://cdn.cebraspe.org.br/' + a['nomeArquivo']
        return f"https://cdn.cebraspe.org.br/{d.get('eventoTipo','concursos')}/{d['eventoURL']}/arquivos/{a['nomeArquivo']}"
    provas, gabs = [], []
    for a in arqs:
        desc = n(a['descricaoArquivo'])
        if not a['nomeArquivo'].upper().endswith('.PDF'):
            continue
        is_prova = 'PROVA OBJETIVA' in desc or desc.startswith('CADERNO') or re.match(r'^PROVA\s*[–-]', desc)
        # tolera erro de digitação na descrição (SUSEP 2025: "GABARITO DFINITIVO") e usa o nome do arquivo
        is_gab = ('GABARITO' in desc and re.search(r'D\w?FINITIV', desc)) or a['nomeArquivo'].upper().startswith('GAB_DEFINITIVO')
        if is_prova and (re.match(r'^(GABARITO|EDITAL|COMUNICADO|RESULTADO|JUSTIFICATIVA|RELACAO)', desc) or re.search(r'ESPECIAL|ADAPTADA|AMPLIADA|LIBRAS|BRAILLE|LEDOR|SUPERAMPLIADA', desc)):
            is_prova = False
        if is_gab and re.search(r'ESPECIAL|ADAPTADA|AMPLIADA|LIBRAS|BRAILLE', desc):
            is_gab = False
        if not (is_prova or is_gab) or 'DISCURSIV' in desc or 'PADRAO' in desc or 'PROCAP' in desc or 'CURSO DE FORMACAO' in desc:
            continue
        # vínculo com cargo de economia (aceita faixas: "CARGOS 1 A 4, 6 AO 10 E 12")
        cargo_nums = []
        mc = re.search(r'CARGOS?\s+((?:\d+|\s|,|\bAO?\b|\bE\b)+)', desc)
        if mc:
            for a_, b_ in re.findall(r'(\d+)(?:\s*AO?\s*(\d+))?', mc.group(1)):
                cargo_nums += list(range(int(a_), int(b_ or a_) + 1))
        mcode = re.search(r'^\d{3}_[A-Z0-9]+_(\d{3})_\d{2}', a['nomeArquivo'].upper().replace('GAB_DEFINITIVO_', ''))
        if mcode and not cargo_nums and not re.search(r'BASIC|GERA|COMUNS|TODOS', desc):
            cargo_nums = [int(mcode.group(1))]
        if cargo_nums:
            rel = bool(ECON.search(desc)) or bool(set(cargo_nums) & econ_ids)
        else:
            rel = bool(ECON.search(desc)) or (bool(econ_ids) and bool(re.search(r'BASICOS|GERAIS|COMUNS|TODOS OS CARGOS', desc))
                                             and not re.search(r'NIVEL MEDIO|TECNICO|NIVEL INTERMEDIARIO', desc))
        if WHITE.match(d['eventoURL']) and not SKIP.search(desc):
            rel = True
        if not rel:
            continue
        item = {'desc': a['descricaoArquivo'].strip(), 'arquivo': a['nomeArquivo'], 'url': url(a), 'data': a.get('dataArquivoObj')}
        (gabs if is_gab else provas).append(item)
    if WHITE.match(d['eventoURL']) and not econ_ids:
        econ_ids = {0}
    if provas and gabs:
        sel.append({'concurso': d['eventoURL'], 'nome': d.get('eventoNomeCompleto') or d.get('eventoNomeAbreviado'),
                    'ano': d.get('eventoAno'), 'cargos_econ': sorted(econ_ids),
                    'cargos': [c['area'] for c in cargos if ECON.search(n(c['area']))], 'provas': provas, 'gabaritos': gabs})
json.dump(sel, open('raw/cebraspe_selecao.json', 'w'), ensure_ascii=False, indent=1)
print(len(sel), 'concursos', sum(len(x['provas']) for x in sel), 'provas', sum(len(x['gabaritos']) for x in sel), 'gabaritos')
for x in sel:
    print(x['concurso'], x['ano'], len(x['provas']), len(x['gabaritos']), '|', '; '.join(c[:50] for c in x['cargos'][:2]))
