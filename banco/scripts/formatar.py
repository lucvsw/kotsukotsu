"""Formatação das questões que ainda dependem do recorte da prova (imagens).

Uso (de dentro de banco/):
  python3 -I scripts/formatar.py exportar [--por-lote 25]   # gera data/formatacao/fmt_NNN.json com as que faltam
  python3 -I scripts/formatar.py importar data/formatacao/fmt_001.resultado.json
  python3 -I scripts/formatar.py status

Cada lote reúne grupos inteiros: as questões de um mesmo caderno que compartilham o texto-base ficam juntas,
para o texto-base ser formatado uma vez só. As com caracteres quebrados (\\ufffd) vêm primeiro.
O resultado vai para a tabela `formatacao` (a questão original não muda). O app_data.py usa a versão formatada
e deixa de mandar o recorte, a não ser que o agente marque `precisa_imagem` (figura que não cabe em texto).
"""
import json, os, re, sqlite3, subprocess, sys, tempfile, importlib.util
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, 'data', 'questoes.db')
DIR = os.path.join(BASE, 'data', 'formatacao')
APP = os.path.join(os.path.dirname(BASE), 'app', 'index.html')
Q = '�'

def con():
    c = sqlite3.connect(DB)
    c.execute('''create table if not exists formatacao (
        id text primary key, contexto text, enunciado text, alternativas text,
        precisa_imagem integer default 0, obs text, lote text, criado text default (datetime('now')))''')
    return c

def lotes_mod():
    s = importlib.util.spec_from_file_location('lotes', os.path.join(BASE, 'scripts', 'lotes.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def exportar(por_lote=25):
    c = con(); L = lotes_mod()
    dup = L.duplicatas(c); quar = L.quarentena(c)
    feitos = {r[0] for r in c.execute('select id from formatacao')}
    rows = c.execute("""select id, fonte_pdf, numero, formato, contexto, enunciado, alternativas, gabarito, materia, imagens, anulada
                        from questoes where imagens is not null and imagens != '[]' order by fonte_pdf, numero""").fetchall()
    grupos = defaultdict(list)
    for r in rows:
        qid = r[0]
        if qid in feitos or qid in dup or qid in quar:  # repetida herda a formatação do representante
            continue
        grupos[(r[1], r[4] or ('#' + qid))].append(r)
    def quebrado(g): return any(Q in ((x[4] or '') + (x[5] or '') + (x[6] or '')) for x in g)
    ordem = sorted(grupos.values(), key=lambda g: (not quebrado(g), g[0][8] or '', g[0][1], g[0][2]))
    os.makedirs(DIR, exist_ok=True)
    existentes = [f for f in os.listdir(DIR) if re.fullmatch(r'fmt_\d{3}\.json', f)]
    n = max([int(f[4:7]) for f in existentes] or [0])
    lote, tot, arquivos = [], 0, []
    def grava():
        nonlocal n, lote, tot
        if not lote: return
        n += 1
        nome = f'fmt_{n:03d}'
        json.dump({'lote': nome, 'grupos': lote}, open(os.path.join(DIR, nome + '.json'), 'w'), ensure_ascii=False, indent=1)
        arquivos.append((nome, tot)); lote, tot = [], 0
    for k, g in enumerate(ordem):
        if tot and tot + len(g) > por_lote:
            grava()
        ctx = g[0][4]
        lote.append({
            'grupo': f'g{k}', 'caderno': os.path.basename(g[0][1] or ''), 'materia': g[0][8],
            'contexto_extraido': ctx,
            'questoes': [{'id': x[0], 'numero': x[2], 'formato': x[3], 'enunciado_extraido': x[5],
                          'alternativas_extraidas': json.loads(x[6]) if x[6] else None, 'gabarito_oficial': x[7],
                          'anulada': bool(x[10]),
                          'imagens': [os.path.join(BASE, p) for p in json.loads(x[9])]} for x in g]})
        tot += len(g)
    grava()
    for nome, t in arquivos:
        print(nome, t, 'questões')
    print(len(arquivos), 'lotes')

def tex_desconhecidos(textos):
    """Passa os textos pelo richText do próprio app (node) e devolve os comandos LaTeX que ele não conhece."""
    html = open(APP, encoding='utf-8').read()
    a = html.index('const TEX = (() => {'); b = html.index('const DAY = 864e5;')
    js = 'const esc = s => String(s ?? "").replace(/[&<>"\']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", \'"\': "&quot;", "\'": "&#39;" }[c]));\n' \
         + html[a:b] + '\nconst T = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));\n' \
         'const out = {}; for (const [k, t] of Object.entries(T)) { const h = richText(t); const m = [...h.matchAll(/<mtext>\\\\([a-zA-Z]+)<\\/mtext>/g)].map(x => x[1]); if (m.length || h.includes("<code>")) out[k] = m.length ? m : ["erro de leitura"]; }\n' \
         'console.log(JSON.stringify(out));'
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, 'r.js'), 'w').write(js)
        json.dump(textos, open(os.path.join(d, 't.json'), 'w'), ensure_ascii=False)
        r = subprocess.run(['node', os.path.join(d, 'r.js'), os.path.join(d, 't.json')], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('node falhou: ' + r.stderr[-500:])
        return json.loads(r.stdout)

def checa(campo, t, erros, onde):
    if not isinstance(t, str): return
    if Q in t: erros.append(f'{onde}: {campo} ainda tem caractere quebrado')
    if t.count('\\(') != t.count('\\)'): erros.append(f'{onde}: {campo} com \\( e \\) desbalanceados')
    if t.count('\\[') != t.count('\\]'): erros.append(f'{onde}: {campo} com \\[ e \\] desbalanceados')
    if re.search(r'(?<![A-Z])\$(?![A-Z]{1,3}\$?\d)[^\s$)][^$]*\$', t): erros.append(f'{onde}: {campo} usa $…$ (use \\( \\))')

def importar(path):
    c = con()
    res = json.load(open(path))
    lote = os.path.basename(path).split('.')[0]
    orig = json.load(open(os.path.join(DIR, lote + '.json')))
    esperado = {q['id']: (g, q) for g in orig['grupos'] for q in g['questoes']}
    erros, textos, linhas = [], {}, []
    vistos = set()
    for g in res['grupos']:
        go = next((x for x in orig['grupos'] if x['grupo'] == g.get('grupo')), None)
        if not go:
            erros.append(f'grupo desconhecido {g.get("grupo")}'); continue
        ctx = g.get('contexto')
        if go['contexto_extraido'] and not ctx:
            erros.append(f'{g["grupo"]}: falta o contexto formatado')
        checa('contexto', ctx, erros, g['grupo']); textos[g['grupo'] + ':ctx'] = ctx or ''
        norm = lambda x: re.sub(r'[^A-Za-z0-9]', '', x or '')
        for q in g['questoes']:
            qid = q.get('id')
            if qid not in esperado:  # id copiado com um caractere trocado: aceita se só um id do lote bate sem a pontuação
                cand = [k for k in esperado if norm(k) == norm(qid)]
                if len(cand) == 1:
                    print(f'aviso: id corrigido {qid} -> {cand[0]}'); qid = q['id'] = cand[0]
            if qid not in esperado:
                erros.append(f'id desconhecido {qid}'); continue
            vistos.add(qid)
            qo = esperado[qid][1]
            if not (q.get('enunciado') or '').strip():
                erros.append(f'{qid}: enunciado vazio')
            alt = q.get('alternativas')
            if qo['alternativas_extraidas']:
                # a extração às vezes junta alternativas (C, D e E numa só): vale um conjunto consecutivo A, B, C…
                # que contenha as letras originais e a do gabarito
                ks = sorted(alt) if isinstance(alt, dict) else []
                ok = ks == [chr(65 + i) for i in range(len(ks))] and set(qo['alternativas_extraidas']) <= set(ks) \
                    and (qo['gabarito_oficial'] in ks or qo['gabarito_oficial'] in ('', None, 'X') or qo['anulada'])
                if not ok:
                    erros.append(f'{qid}: alternativas {ks} não batem com as originais {sorted(qo["alternativas_extraidas"])}')
                elif len(ks) != len(qo['alternativas_extraidas']):
                    print(f'aviso: {qid} tem {len(ks)} alternativas (a extração tinha {len(qo["alternativas_extraidas"])})')
            checa('enunciado', q.get('enunciado'), erros, qid); textos[qid] = q.get('enunciado') or ''
            for k, v in (alt or {}).items():
                checa('alternativa ' + k, v, erros, qid); textos[f'{qid}:{k}'] = v or ''
            linhas.append((qid, ctx if go['contexto_extraido'] else None, q.get('enunciado'), json.dumps(alt, ensure_ascii=False) if alt else None,
                           1 if q.get('precisa_imagem') else 0, q.get('obs') or '', lote))
    faltam = set(esperado) - vistos
    if faltam:
        erros.append(f'faltam {len(faltam)} questões: {sorted(faltam)[:5]}')
    for k, cmds in tex_desconhecidos(textos).items():
        erros.append(f'{k}: LaTeX que o app não desenha: {", ".join(sorted(set(cmds)))}')
    if erros:
        print('NADA IMPORTADO. Problemas:'); print('\n'.join(erros)); sys.exit(1)
    c.executemany('insert or replace into formatacao (id, contexto, enunciado, alternativas, precisa_imagem, obs, lote) values (?,?,?,?,?,?,?)', linhas)
    c.commit()
    print(f'{lote}: {len(linhas)} importadas, {sum(l[4] for l in linhas)} mantêm a imagem')
    for l in linhas:
        if l[5]: print(' obs', l[0], '-', l[5][:200])

def status():
    c = con()
    tot = c.execute("select count(*) from questoes where imagens is not null and imagens != '[]'").fetchone()[0]
    f, pi = c.execute('select count(*), coalesce(sum(precisa_imagem),0) from formatacao').fetchone()
    nl = len([x for x in os.listdir(DIR) if re.fullmatch(r'fmt_\d{3}\.json', x)]) if os.path.isdir(DIR) else 0
    print(f'com recorte: {tot} | formatadas: {f} (mantêm imagem: {pi}) | lotes exportados: {nl}')

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if cmd == 'exportar':
        exportar(int(sys.argv[sys.argv.index('--por-lote') + 1]) if '--por-lote' in sys.argv else 25)
    elif cmd == 'importar':
        importar(sys.argv[2])
    else:
        status()
