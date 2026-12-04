"""Análise das questões em lotes, feita pelo Claude nesta sessão (sem API).

  python3 -I scripts/lotes.py exportar --materia "Língua Portuguesa" --prefixo pt [--tamanho 25]
      -> data/lotes/pt_001.json ... (questões agrupadas por texto-base; cada texto aparece uma vez)
  python3 -I scripts/lotes.py importar
      -> valida data/lotes/*.resultado.json e grava em ia_resultados (modelo = 'claude-sessao')
  python3 -I scripts/lotes.py status

O formato da resposta e as regras estão em data/lotes/INSTRUCOES.md (gerado pelo exportar).
"""
import argparse
import re
import glob
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(__file__))
DB = 'data/questoes.db'
DIR = 'data/lotes'
TAX = json.load(open(os.path.join(os.path.dirname(__file__), 'taxonomia.json')))
MT = {f'{m} > {t}' for m, ts in TAX.items() for t in ts}
TIPOS = [
    'Conceito ou definição direta', 'Troca de conceito vizinho', 'Generalização ou absolutização indevida', 'Exceção à regra',
    'Inversão de causa, efeito ou sentido da relação', 'Cálculo numérico', 'Interpretação de gráfico, tabela ou dados',
    'Aplicação a caso hipotético', 'Literalidade de lei ou norma', 'Classificação ou enquadramento',
    'Comparação entre teorias, modelos ou institutos', 'Compreensão e inferência de texto', 'Reescrita, correção gramatical e sentido',
    'Associação de colunas ou V/F múltiplo', 'Jurisprudência ou entendimento de tribunal', 'Dado factual ou atualidade',
]

INSTRUCOES = """# Instruções para análise de lotes

Você analisa questões reais de concursos (cargos de economista e afins) para um app de estudo baseado em
reconhecimento de padrões de cobrança. Qualidade é mais importante que velocidade: leia cada questão inteira,
inclusive o texto-base, e confira o gabarito oficial antes de explicar.

## Entrada
Cada arquivo `data/lotes/<lote>.json` tem:
- `textos`: textos-base compartilhados, por chave (ex.: "T1"). A sequência "\n\n" separa parágrafos. Marcadores
  como "[ℓ4]" indicam o início da linha 4 do texto original: use-os quando a questão citar "R.4", "ℓ.4" ou
  "linha 4". Nas provas da FGV, "<u>...</u>" marca o trecho sublinhado no caderno e "<b>...</b>" o trecho em
  negrito: são os termos "sublinhados" ou "destacados" a que a questão se refere. Quando houver figura (tirinha, gráfico, tabela), o recorte em `imagens` mostra o original. Pode haver
  frase de comando ("julgue os itens...") colada ao fim do texto: ela só indica a que itens o texto se refere.
- `questoes`: lista com `id`, `banca`, `formato` ("CE" = certo/errado, "ME" = múltipla escolha), `texto` (chave
  em `textos` ou null), `comando` (frase de comando do bloco, ex.: "Julgue os itens a seguir, relativos a aspectos
  linguísticos do texto", quando existir), `enunciado`, `alternativas`, `gabarito` (C/E ou A–E; null se anulada), `anulada`,
  `justificativa_banca` (quando existir) e `imagens` (PNG do recorte original; se houver, abra com a ferramenta
  Read: a imagem prevalece sobre o texto extraído, que pode ter fórmulas ilegíveis marcadas com �).

## Saída
Grave `data/lotes/<lote>.resultado.json`: uma lista JSON com um objeto por questão, na mesma ordem, com
exatamente estes campos:

- `id`: copiado da entrada.
- `materia_topico`: uma linha EXATA da taxonomia abaixo ("Matéria > Tópico"). Classifique pelo que a questão
  avalia, não pelo assunto do texto de apoio (um texto sobre economia com pergunta de crase é
  "Língua Portuguesa > Crase"). Se a questão não for da matéria esperada do lote, classifique na matéria certa.
- `molde`: até 25 palavras, GENÉRICO e REUTILIZÁVEL, descrevendo COMO o tema é cobrado, sem detalhes do texto
  específico, para que questões cobradas do mesmo jeito tenham moldes iguais ou muito parecidos. Use sempre o
  mesmo vocabulário para o mesmo molde. Exemplos bons:
  "Julgar se a supressão do acento grave mantém a correção gramatical"
  "Julgar se a substituição de um conectivo por outro preserva o sentido e a correção do texto"
  "Julgar se a retirada ou inserção de vírgulas mantém a correção e o sentido"
  "Identificar o referente de um pronome no texto"
  "Julgar se a reescrita de um trecho preserva a correção gramatical e o sentido original"
  "Inferir ideia do texto a partir de trecho específico"
  Exemplo ruim (específico demais): "Julgar se a crase em 'à medida que' na linha 12 do texto sobre inflação está correta".
- `tipo_cobranca`: uma das opções da lista de tipos abaixo.
- `conceito_chave`: a regra ou conceito que resolve a questão, em poucas palavras (ex.: "Crase facultativa antes
  de pronome possessivo feminino").
- `explicacao`: 2 a 4 frases, precisas, explicando por que o gabarito oficial está correto. Em certo/errado,
  diga por que o item está certo ou errado; em múltipla escolha, por que a correta é a correta e, se útil, o erro
  da distratora mais tentadora. Se a banca deu justificativa, use-a como base. Não invente regra.
- `gabarito_confere`: "sim" se o gabarito oficial é consistente com a questão; "nao" se parece incompatível
  (pode indicar erro de extração do texto ou de pareamento com o gabarito; explique em `observacao`);
  "incerto" se não dá para avaliar (texto truncado, depende de figura ausente, questão controversa ou anulada).
- `confianca`: "alta", "media" ou "baixa" para a classificação.
- `observacao`: string vazia, ou uma nota curta sobre problemas no texto extraído (truncado, misturado com outra
  questão, alternativas faltando etc.) ou sobre pontos da explicação que você não conseguiu confirmar.
- `transcricao`: null quando a questão não tem `imagens`. Quando tem, um objeto com `contexto`, `enunciado`,
  `alternativas` (lista de strings, vazia em certo/errado) e `descricao_figura` (vazio se não houver figura),
  transcritos da imagem, com fórmulas em LaTeX entre $...$. Não repita o texto-base inteiro se ele já estiver
  legível em `textos`: nesse caso, transcreva só a parte que estava ilegível e o item.
- `conteudo`: a matéria que a pessoa precisa saber para responder, mostrada num botão antes da resposta. De 2 a 5
  frases, no nível que a questão cobra (nem aula completa, nem só um rótulo): o conceito, a regra ou o método, com o
  dispositivo legal quando houver. NÃO revele o gabarito nem julgue o item ou as alternativas. Se a questão estiver
  desatualizada, explique a regra vigente. Fórmulas em LaTeX entre \\( e \\); "$" não delimita fórmula (o app lê R$
  como moeda). Toda questão analisada precisa do `conteudo`: é o botão "Entender a matéria" do app.
- `atualizada` (opcional): só quando a questão está desatualizada (a resposta dependia de norma depois revogada
  ou alterada). Comece a `observacao` com "Desatualizada:" e a regra de hoje, e preencha aqui a versão atualizada
  da questão, mantendo o mesmo padrão de cobrança: um objeto com `contexto` (opcional: só quando o texto-base ou o
  comando também cita a norma antiga; traz o texto-base reescrito, que substitui o original), `enunciado` (reescrito pela regra vigente),
  `alternativas` (objeto A–E reescrito, ou null em certo/errado), `gabarito` (C/E ou A–E pela regra vigente),
  `explicacao` (pela regra vigente, citando a norma atual) e `fonte` (por exemplo "Adaptada da questão 25 do
  concurso FUB 2018 (Cebraspe), atualizada pela Lei 14.133/2021"). O app mostra esta versão no lugar da original.
- `regra_antiga` (obrigatório sempre que houver `atualizada`): uma segunda questão nova, no mesmo formato da original
  (certo/errado ou múltipla escolha), que cobra exatamente que a regra antiga não vale mais: por exemplo, um item que
  afirma a regra revogada como se estivesse em vigor (gabarito E), ou alternativas em que a correta diz o que mudou.
  Objeto com `enunciado`, `alternativas` (A–E ou null), `gabarito`, `explicacao` (qual era a regra, qual norma a
  revogou ou alterou e quando, e qual é a regra de hoje) e `fonte` (por exemplo "Elaborada a partir da questão 25
  do concurso FUB 2018 (Cebraspe): cobra a regra revogada pela Lei 14.133/2021").

## Rigor
- Confira o gabarito oficial raciocinando a questão por conta própria antes de explicar. Em cálculos, refaça a conta.
- Não invente dispositivos de lei, súmulas ou números. Se não tiver certeza de um detalhe normativo, explique o
  princípio geral, diga que é o entendimento do gabarito oficial e registre a dúvida em `observacao`.
- Gabaritos oficiais definitivos às vezes são controversos; não "corrija" a banca. Se discordar, explique o
  raciocínio da banca, marque `gabarito_confere` como "incerto" e justifique em `observacao`.

Antes de gravar, confira que o arquivo é JSON válido, que há um objeto por questão e que cada
`materia_topico` e `tipo_cobranca` foi copiado exatamente das listas.

## Tipos de cobrança
{tipos}

## Taxonomia (Matéria > Tópico)
{taxonomia}
"""


COMANDO = re.compile(r'(julgue|juzgue|judge|assinale|considerando|com base n|acerca d|a respeito d|no que se refere|com rela[cç][aã]o|de acordo com|segundo o texto|tendo em vista)', re.I)


def separar_comando(ctx):
    """Separa a frase de comando colada ao fim do texto-base (ex.: '... Julgue os itens a seguir.')."""
    if not ctx:
        return ctx, ''
    partes = ctx.rsplit('\n\n', 1)
    if len(partes) == 2 and len(partes[1]) < 400 and COMANDO.search(partes[1]):
        ult = partes[1]
        m = COMANDO.search(ult)
        corte = max(ult.rfind('. ', 0, m.start()), ult.rfind('> ', 0, m.start()), ult.rfind(') ', 0, m.start()))
        if corte > 0:  # comando colado ao fim da referência bibliográfica
            return (partes[0] + '\n\n' + ult[:corte + 1]).strip(), ult[corte + 2:].strip()
        return partes[0], ult
    # comando na mesma linha final, depois da referência bibliográfica
    m = re.search(r'(\(com adaptações\)\.?|>\.?)\s+([^\n]{10,400})$', ctx)
    if m and COMANDO.search(m.group(2)):
        return ctx[:m.start(2)].strip(), m.group(2).strip()
    return ctx, ''


def _norm(t):
    t = re.sub(r'\[ℓ\d+\]', ' ', t or '')
    t = re.sub(r'</?[ub]>', '', t)
    return re.sub(r'\W+', ' ', t).strip().lower()


def quarentena(con):
    """ids de questões fora do app e dos lotes (data/quarentena.json), por exemplo com gabarito trocado."""
    f = os.path.join(os.path.dirname(DIR), 'quarentena.json')
    if not os.path.exists(f):
        return set()
    ids = set()
    for q in json.load(open(f)):
        ids |= {r[0] for r in con.execute('select id from questoes where fonte_pdf like ?', ('%' + q['fonte_pdf_sufixo'],))}
    return ids


def duplicatas(con):
    """Questões repetidas entre cadernos (mesmo enunciado, alternativas, gabarito e início do texto-base): devolve
    {id: id_representante} só para as que NÃO são representantes. O representante é a já analisada, senão a que
    já está num lote exportado (o primeiro lote), senão a primeira na ordem de exportação."""
    from collections import defaultdict
    feitos = {r[0] for r in con.execute('select id from ia_resultados')}
    no_lote = {}
    for f in sorted(glob.glob(os.path.join(DIR, '*.json'))):
        if not f.endswith('.resultado.json') and not f.endswith('INSTRUCOES.json'):
            try:
                for q in json.load(open(f))['questoes']:
                    no_lote.setdefault(q['id'], f)
            except Exception:
                pass
    grupos = defaultdict(list)
    for qid, en, alts, gab, ctx in con.execute('select id, enunciado, alternativas, gabarito, contexto from questoes '
                                               'order by banca, fonte_pdf, numero'):
        if len(_norm(en)) < 25:
            continue
        a = json.loads(alts) if alts else None
        grupos[(_norm(en), _norm(json.dumps(a, ensure_ascii=False)) if a else '', gab or '', _norm(ctx)[:200])].append(qid)
    out = {}
    for ids in grupos.values():
        if len(ids) < 2:
            continue
        an = [i for i in ids if i in feitos]
        lo = sorted((no_lote[i], k, i) for k, i in enumerate(ids) if i in no_lote)
        rep = an[0] if an else (lo[0][2] if lo else ids[0])
        for i in ids:
            if i != rep:
                out[i] = rep
    return out


def copiar_duplicatas(con):
    """Copia a análise do representante para as repetidas ainda sem análise (modelo 'copia:<id>')."""
    dup = duplicatas(con)
    feitos = dict(con.execute("select id, resultado from ia_resultados where modelo not like 'copia:%'"))
    copias = dict(con.execute("select id, modelo from ia_resultados where modelo like 'copia:%'"))
    # cópia cujo representante perdeu a análise (ou deixou de ser o representante) sai
    for qid, mod in copias.items():
        if dup.get(qid) not in feitos or mod != 'copia:' + dup.get(qid, ''):
            con.execute('delete from ia_resultados where id=?', (qid,))
    n = 0
    for qid, rep in dup.items():
        if qid in feitos or rep not in feitos:
            continue
        x = json.loads(feitos[rep]); x['id'] = qid
        con.execute('insert or replace into ia_resultados values (?,?,?,?,0,0,0,0,datetime("now"))',
                    (qid, 'copia:' + rep, json.dumps(x, ensure_ascii=False), 'ok'))
        n += 1
    con.commit()
    return n


def exportar(args):
    os.makedirs(DIR, exist_ok=True)
    open(os.path.join(DIR, 'INSTRUCOES.md'), 'w').write(INSTRUCOES.replace('{tipos}', '\n'.join('- ' + t for t in TIPOS)).replace(
        '{taxonomia}', '\n'.join(f'- {m} > {t}' for m, ts in TAX.items() for t in ts)))
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    con.execute('create table if not exists ia_resultados (id TEXT PRIMARY KEY, modelo TEXT, resultado TEXT, status TEXT, '
                'input_tokens INTEGER, output_tokens INTEGER, cache_read INTEGER, cache_write INTEGER, criado TEXT)')
    ja = {os.path.basename(f) for f in glob.glob(os.path.join(DIR, '*.json'))}
    exportados = set()
    for f in glob.glob(os.path.join(DIR, '*.json')):
        if not f.endswith('.resultado.json'):
            exportados |= {q['id'] for q in json.load(open(f))['questoes']}
    rows = [dict(r) for r in con.execute(
        'select * from questoes where materia=? and id not in (select id from ia_resultados) order by banca, fonte_pdf, numero',
        (args.materia,))]
    dup = duplicatas(con)
    pulas = [r for r in rows if r['id'] in dup and r['id'] not in exportados]
    quar = quarentena(con)
    rows = [r for r in rows if r['id'] not in exportados and r['id'] not in dup and r['id'] not in quar]
    if pulas:
        print(len(pulas), 'repetidas de outra questão ficaram de fora (recebem a análise do representante ao importar)')
    n0 = len([x for x in ja if x.startswith(args.prefixo + '_') and not x.endswith('.resultado.json')])
    lotes, cur, chars = [], [], 0
    for r in rows:
        ctx_len = len(r['contexto'] or '') if not cur or r['contexto'] != cur[-1]['contexto'] else 0
        if cur and (len(cur) >= args.tamanho or chars + ctx_len > args.max_chars):
            lotes.append(cur); cur, chars = [], 0
            ctx_len = len(r['contexto'] or '')
        cur.append(r); chars += ctx_len + len(r['enunciado']) + len(r['alternativas'] or '')
    if cur:
        lotes.append(cur)
    for i, lote in enumerate(lotes, start=n0 + 1):
        textos, chave = {}, {}
        qs = []
        for r in lote:
            t = None
            texto_base, comando = separar_comando(r['contexto'])
            if texto_base:
                if texto_base not in chave:
                    chave[texto_base] = f'T{len(chave) + 1}'
                    textos[chave[texto_base]] = texto_base
                t = chave[texto_base]
            qs.append({'id': r['id'], 'banca': r['banca'], 'orgao': r['orgao'], 'ano': r['ano'], 'formato': r['formato'],
                       'texto': t, 'comando': comando or None, 'enunciado': r['enunciado'],
                       'alternativas': json.loads(r['alternativas']) if r['alternativas'] else None,
                       'gabarito': r['gabarito'], 'anulada': bool(r['anulada']),
                       'justificativa_banca': r['justificativa_banca'],
                       'imagens': [os.path.abspath(p) for p in json.loads(r['imagens'] or '[]')]})
        nome = f'{args.prefixo}_{i:03d}'
        json.dump({'lote': nome, 'materia_esperada': args.materia, 'textos': textos, 'questoes': qs},
                  open(os.path.join(DIR, nome + '.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(rows), 'questões em', len(lotes), 'lotes novos')


def validar(itens, entrada):
    erros = []
    ids = [q['id'] for q in entrada['questoes']]
    if [x.get('id') for x in itens] != ids:
        erros.append('ids diferentes da entrada (faltando, sobrando ou fora de ordem)')
    campos = ['id', 'materia_topico', 'molde', 'tipo_cobranca', 'conceito_chave', 'explicacao', 'gabarito_confere', 'confianca', 'observacao', 'transcricao']
    for x in itens:
        for c in campos:
            if c not in x:
                erros.append(f"{x.get('id')}: falta {c}")
        if x.get('materia_topico') not in MT:
            erros.append(f"{x.get('id')}: materia_topico fora da taxonomia: {x.get('materia_topico')}")
        if x.get('tipo_cobranca') not in TIPOS:
            erros.append(f"{x.get('id')}: tipo_cobranca inválido: {x.get('tipo_cobranca')}")
        if x.get('gabarito_confere') not in ('sim', 'nao', 'incerto'):
            erros.append(f"{x.get('id')}: gabarito_confere inválido")
        if x.get('confianca') not in ('alta', 'media', 'baixa'):
            erros.append(f"{x.get('id')}: confianca inválida")
        if len((x.get('molde') or '').split()) > 30:
            erros.append(f"{x.get('id')}: molde longo demais")
        if len((x.get('conteudo') or '').strip()) < 80:
            # erro desde 03/12/2026: todas as analisadas já têm o campo (ct_001 a ct_016), e o botão "Entender a matéria" depende dele
            erros.append(f"{x.get('id')}: falta o conteudo (a matéria necessária para responder, de 2 a 5 frases)")
        if (x.get('observacao') or '').startswith('Desatualizada') and not x.get('atualizada'):
            print(f"aviso: {x.get('id')}: desatualizada ainda sem a versão atualizada (campo atualizada)")
        at = x.get('atualizada')
        if at is not None:
            if not isinstance(at, dict) or not all(at.get(k) for k in ('enunciado', 'gabarito', 'explicacao', 'fonte')):
                erros.append(f"{x.get('id')}: atualizada precisa de enunciado, gabarito, explicacao e fonte")
            ra = x.get('regra_antiga')
            if not isinstance(ra, dict) or not all(ra.get(k) for k in ('enunciado', 'gabarito', 'explicacao', 'fonte')):
                erros.append(f"{x.get('id')}: regra_antiga (questão sobre o que deixou de valer) precisa de enunciado, gabarito, explicacao e fonte")
    return erros


def importar(args):
    con = sqlite3.connect(DB)
    ok = 0
    for f in sorted(glob.glob(os.path.join(DIR, '*.resultado.json'))):
        entrada = json.load(open(f.replace('.resultado.json', '.json')))
        try:
            itens = json.load(open(f))
        except json.JSONDecodeError as e:
            print(os.path.basename(f), 'JSON inválido:', e); continue
        erros = validar(itens, entrada)
        if erros:
            print(os.path.basename(f), len(erros), 'erros:'); [print('   ', e) for e in erros[:10]]
            continue
        for x in itens:
            con.execute('insert or replace into ia_resultados values (?,?,?,?,0,0,0,0,datetime("now"))',
                        (x['id'], 'claude-sessao', json.dumps(x, ensure_ascii=False), 'ok'))
        ok += len(itens)
    con.commit()
    nc = copiar_duplicatas(con)
    print(ok, 'resultados importados |', nc, 'cópias para questões repetidas |', catalogo(), 'moldes distintos no catálogo (data/lotes/MOLDES.md)')


def catalogo():
    """Gera data/lotes/MOLDES.md: moldes já usados, agrupados por matéria > tópico, com contagem."""
    from collections import Counter, defaultdict
    por = defaultdict(Counter)
    for f in glob.glob(os.path.join(DIR, '*.resultado.json')):
        try:
            for x in json.load(open(f)):
                por[x['materia_topico']][x['molde']] += 1
        except Exception:
            pass
    linhas = ['# Moldes já usados (reutilize o mesmo texto quando a questão for cobrada do mesmo jeito)', '']
    for mt in sorted(por):
        linhas.append(f'## {mt}')
        linhas += [f'- {m}  ({c})' for m, c in por[mt].most_common()]
        linhas.append('')
    open(os.path.join(DIR, 'MOLDES.md'), 'w').write('\n'.join(linhas))
    return sum(len(v) for v in por.values())


def status(args):
    ent = sorted(f for f in glob.glob(os.path.join(DIR, '*.json')) if not f.endswith('.resultado.json'))
    feitos = [f for f in ent if os.path.exists(f.replace('.json', '.resultado.json'))]
    print(len(feitos), 'de', len(ent), 'lotes com resultado')
    pend = [os.path.basename(f) for f in ent if f not in feitos]
    print('próximos:', pend[:5])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['exportar', 'importar', 'status'])
    ap.add_argument('--materia', default='Língua Portuguesa')
    ap.add_argument('--prefixo', default='pt')
    ap.add_argument('--tamanho', type=int, default=25)
    ap.add_argument('--max-chars', dest='max_chars', type=int, default=24000)
    args = ap.parse_args()
    {'exportar': exportar, 'importar': importar, 'status': status}[args.cmd](args)
