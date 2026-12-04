"""Preenche o campo `conteudo` (a matéria necessária para responder) nas questões já analisadas antes de 27/11/2026.

  python3 -I scripts/conteudo.py exportar [--tamanho 150]   -> data/lotes/conteudo/ct_NNN.json
  python3 -I scripts/conteudo.py exportar-texto --materia "Língua Portuguesa"  -> cx_NNN.json: refaz o conteudo das questões
                                                            com texto-base, agora com o texto junto (agrupadas por texto)
  python3 -I scripts/conteudo.py importar                   -> grava ct_NNN e cx_NNN.resultado.json ({id: texto}) nos .resultado.json
                                                            (cx vem depois e substitui o ct da mesma questão)
  depois: python3 -I scripts/lotes.py importar && python3 -I scripts/app_data.py

O texto vai para os arquivos .resultado.json dos lotes (e não só para o banco), porque `lotes.py importar` relê esses
arquivos e sobrescreveria um campo gravado só no banco.
"""
import argparse, glob, json, os

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'lotes')
OUT = os.path.join(DIR, 'conteudo')

INSTR = """Para cada questão, escreva `conteudo`: a matéria que a pessoa precisa saber para responder, mostrada num botão
ANTES da resposta. De 2 a 5 frases, no nível que a questão cobra (nem aula completa, nem só um rótulo): o conceito,
a regra ou o método, com o dispositivo legal quando houver. NÃO revele o gabarito nem julgue o item ou as
alternativas: quem lê ainda vai responder. Use a `explicacao` (que já confere o gabarito) como base, sem copiá-la.
Se houver `atualizada`, a questão é desatualizada e a `explicacao` descreve a regra ANTIGA: explique a regra vigente, com base em `observacao` e `atualizada.explicacao`. Fórmulas em LaTeX entre \\( e \\) (em destaque, entre \\[ e \\]); "$" não delimita fórmula, porque o app lê R$ como moeda.
Grave ct_NNN.resultado.json como um objeto JSON {id: conteudo} com todos os ids da entrada."""


INSTR_TEXTO = """Estas questões dependem de um texto-base, que agora vem junto (`textos`, ligado pela chave `texto` de cada questão).
Reescreva o `conteudo` de cada questão: a matéria que a pessoa precisa saber para responder, mostrada num botão ANTES da
resposta. De 2 a 5 frases. Diferente da versão anterior (escrita sem o texto, só com o conceito geral), agora ligue o
conceito ao texto: situe o trecho ou a ideia que o item cobra (que parágrafo, a que se refere o termo, qual o tema e a
estrutura do argumento, qual o papel do conectivo ou da palavra naquele ponto) e diga o que a habilidade exige ali
(distinguir o que o texto afirma do que se pode inferir e do que extrapola; o valor semântico do conectivo; o referente
do pronome; o efeito da mudança de pontuação etc.).
NÃO revele o gabarito: não diga se o item está certo ou errado, não parafraseie a resposta, não aponte a alternativa e
não afirme nem negue a afirmação específica do item. Dê ao aluno o caminho e o contexto, e deixe o julgamento para ele.
Sem dicas de pegadinha ("atenção à palavra 'sempre'"). Use a `explicacao` (que já confere o gabarito) como base factual,
sem copiá-la. Questões anuladas (gabarito vazio ou X) recebem só o conceito ligado ao texto.
Fórmulas, se houver, em LaTeX entre \\( e \\); "$" não delimita fórmula.
Grave cx_NNN.resultado.json como um objeto JSON {id: conteudo} com todos os ids da entrada."""


def exportar_texto(a):
    import sqlite3, re
    con = sqlite3.connect(os.path.join(DIR, '..', 'questoes.db'))
    fmt = {r[0]: r[1] for r in con.execute('select id, contexto from formatacao where contexto is not null')}
    q = {r[0]: r[1:] for r in con.execute('select id, contexto, enunciado, alternativas, gabarito, topico from questoes where materia=?', (a.materia,))}
    grupos = {}
    for f, itens in resultados():
        for x in itens:
            if x['id'] not in q: continue
            ctx, en, alt, gab, top = q[x['id']]
            ctx = fmt.get(x['id']) or ctx
            if not ctx or len(ctx) < a.minimo: continue
            chave = re.sub(r'\W+', '', ctx)[:300]
            g = grupos.setdefault(chave, {'texto': ctx, 'questoes': []})
            g['questoes'].append({'id': x['id'], 'topico': top, 'enunciado': en, 'alternativas': json.loads(alt) if alt else None,
                                  'gabarito': gab, 'explicacao': x.get('explicacao'), 'conteudo_anterior': x.get('conteudo')})
    for f in glob.glob(os.path.join(OUT, 'cx_*.json')):
        if not f.endswith('.resultado.json') and not os.path.exists(f.replace('.json', '.resultado.json')):
            os.remove(f)
    feitos = glob.glob(os.path.join(OUT, 'cx_*.resultado.json'))
    n = max([int(os.path.basename(f)[3:6]) for f in feitos] or [0])
    lote, tot, nq = {}, 0, 0
    def grava():
        nonlocal n, lote, tot
        if not lote: return
        n += 1
        textos = {f't{k}': g['texto'] for k, g in enumerate(lote.values())}
        qs = [dict(qq, texto=f't{k}') for k, g in enumerate(lote.values()) for qq in g['questoes']]
        json.dump({'instrucoes': INSTR_TEXTO, 'textos': textos, 'questoes': qs},
                  open(os.path.join(OUT, f'cx_{n:03d}.json'), 'w'), ensure_ascii=False, indent=1)
        print(f'cx_{n:03d}', len(textos), 'textos', len(qs), 'questões'); lote, tot = {}, 0
    for k, g in grupos.items():
        if tot and tot + len(g['questoes']) > a.tamanho: grava()
        lote[k] = g; tot += len(g['questoes']); nq += len(g['questoes'])
    grava()
    print(nq, 'questões,', len(grupos), 'textos')


def resultados():
    for f in sorted(glob.glob(os.path.join(DIR, '*.resultado.json'))):
        yield f, json.load(open(f))


def exportar(a):
    os.makedirs(OUT, exist_ok=True)
    pend = []
    for f, itens in resultados():
        ent = {q['id']: q for q in json.load(open(f.replace('.resultado.json', '.json')))['questoes']}
        for x in itens:
            if len((x.get('conteudo') or '').strip()) >= 80:
                continue
            q = ent.get(x['id'], {})
            item = {'id': x['id'], 'materia_topico': x['materia_topico'], 'molde': x.get('molde'),
                    'enunciado': (q.get('enunciado') or '')[:1500], 'alternativas': q.get('alternativas'),
                    'gabarito': q.get('gabarito'), 'explicacao': x.get('explicacao')}
            if x.get('atualizada'):
                # a explicacao da original descreve a regra antiga: mande também a regra vigente
                item['atualizada'] = {k: x['atualizada'].get(k) for k in ('enunciado', 'gabarito', 'explicacao')}
                item['observacao'] = x.get('observacao')
            pend.append(item)
    # não sobrescreve arquivos já respondidos: apaga só os pendentes e continua a numeração
    feitos = sorted(glob.glob(os.path.join(OUT, 'ct_*.resultado.json')))
    for f in glob.glob(os.path.join(OUT, 'ct_*.json')):
        if not f.endswith('.resultado.json') and f.replace('.json', '.resultado.json') not in feitos:
            os.remove(f)
    base = max([int(os.path.basename(f)[3:6]) for f in feitos] or [0])
    for i in range(0, len(pend), a.tamanho):
        n = base + i // a.tamanho + 1
        json.dump({'instrucoes': INSTR, 'questoes': pend[i:i + a.tamanho]},
                  open(os.path.join(OUT, f'ct_{n:03d}.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(pend), 'questões sem conteudo em', -(-len(pend) // a.tamanho), 'arquivos em', OUT)


def importar(a):
    novo = {}
    for f in sorted(glob.glob(os.path.join(OUT, 'ct_*.resultado.json'))) + sorted(glob.glob(os.path.join(OUT, 'cx_*.resultado.json'))):
        d = json.load(open(f))
        ids = {q['id'] for q in json.load(open(f.replace('.resultado.json', '.json')))['questoes']}
        curtos = [k for k, v in d.items() if len((v or '').strip()) < 80]
        if set(d) != ids or curtos:
            print(os.path.basename(f), 'ignorado: ids diferentes da entrada ou textos curtos', curtos[:3]); continue
        novo.update(d)
    n = 0
    for f, itens in resultados():
        mudou = False
        for x in itens:
            if x['id'] in novo and x.get('conteudo') != novo[x['id']]:
                x['conteudo'] = novo[x['id']]; mudou = True; n += 1
        if mudou:
            json.dump(itens, open(f, 'w'), ensure_ascii=False, indent=1)
    print(n, 'conteudos gravados nos .resultado.json; rode lotes.py importar e app_data.py')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest='cmd', required=True)
    e = s.add_parser('exportar'); e.add_argument('--tamanho', type=int, default=150); e.set_defaults(f=exportar)
    x = s.add_parser('exportar-texto'); x.add_argument('--materia', required=True); x.add_argument('--tamanho', type=int, default=80)
    x.add_argument('--minimo', type=int, default=200); x.set_defaults(f=exportar_texto)
    s.add_parser('importar').set_defaults(f=importar)
    a = p.parse_args(); a.f(a)
