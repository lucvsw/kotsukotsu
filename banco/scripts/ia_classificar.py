"""Classificação, análise de padrão de cobrança e transcrição de questões com o Claude.

Para cada questão a IA devolve: matéria > tópico (taxonomia fixa em taxonomia.json), molde de cobrança
(como o tema foi cobrado), tipo de cobrança, conceito-chave, explicação do gabarito, se o gabarito
oficial parece consistente com o texto extraído e, nas questões com fórmula/figura, a transcrição
completa a partir da imagem recortada do PDF.

Uso (dentro de banco/):
  .venv/bin/python scripts/ia_classificar.py teste [--n 6] [--modelo M]   # chamadas diretas, mostra resultado e custo projetado
  .venv/bin/python scripts/ia_classificar.py enviar [--modelo M] [--limite N]  # envia lote(s) pela Batches API (50% mais barato)
  .venv/bin/python scripts/ia_classificar.py status
  .venv/bin/python scripts/ia_classificar.py coletar                      # baixa resultados e grava em ia_resultados
  .venv/bin/python scripts/ia_classificar.py aplicar                      # copia os resultados para a tabela questoes

Credenciais: o SDK lê ANTHROPIC_API_KEY (ou um perfil do `ant auth login`). Nunca coloque a chave no código.
"""
import argparse
import base64
import hashlib
import json
import os
import random
import sqlite3
import sys
import time

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

# Lê banco/.env (linhas CHAVE=valor) se a variável ainda não estiver no ambiente. O arquivo fica só na máquina local.
if os.path.exists('.env'):
    for _linha in open('.env'):
        _linha = _linha.strip()
        if _linha and not _linha.startswith('#') and '=' in _linha:
            _k, _v = _linha.split('=', 1)
            _k = _k.replace('export', '').strip()
            os.environ.setdefault(_k, _v.strip().strip('"').strip("'"))

DB = 'data/questoes.db'
BATCHES = 'data/ia_batches.json'
MODELO_PADRAO = 'claude-opus-5-5'
# US$ por milhão de tokens (entrada, saída) - preço padrão; a Batches API cobra 50%
PRECOS = {'claude-opus-5-5': (4.0, 20.0), 'claude-sonnet-5-5': (2.0, 10.0), 'claude-haiku-5-5': (0.10, 0.50)}

TAXONOMIA = json.load(open(os.path.join(os.path.dirname(__file__), 'taxonomia.json')))
MATERIA_TOPICO = [f'{m} > {t}' for m, ts in TAXONOMIA.items() for t in ts]
TIPOS = [
    'Conceito ou definição direta',
    'Troca de conceito vizinho',
    'Generalização ou absolutização indevida',
    'Exceção à regra',
    'Inversão de causa, efeito ou sentido da relação',
    'Cálculo numérico',
    'Interpretação de gráfico, tabela ou dados',
    'Aplicação a caso hipotético',
    'Literalidade de lei ou norma',
    'Classificação ou enquadramento',
    'Comparação entre teorias, modelos ou institutos',
    'Compreensão e inferência de texto',
    'Reescrita, correção gramatical e sentido',
    'Associação de colunas ou V/F múltiplo',
    'Jurisprudência ou entendimento de tribunal',
    'Dado factual ou atualidade',
]

SYSTEM = f"""Você analisa questões reais de concursos públicos brasileiros de nível superior (cargos de economista e afins) para um banco de estudos.

Para cada questão, devolva:
- materia_topico: a categoria mais específica da taxonomia abaixo que corresponde ao que a questão de fato avalia (o conteúdo cobrado, não o tema do texto de apoio). Em Português, por exemplo, uma questão sobre texto de economia que pergunta sobre crase é "Língua Portuguesa > Crase".
- molde: uma frase curta (até 25 palavras) e genérica descrevendo COMO o tema foi cobrado, de modo que questões cobradas do mesmo jeito tenham moldes parecidos. Exemplos: "Julgar se a supressão do acento grave mantém a correção gramatical"; "Calcular quantidade e preço de equilíbrio de monopolista com demanda linear"; "Identificar o efeito de política fiscal expansionista sob câmbio flutuante e mobilidade perfeita de capitais".
- tipo_cobranca: o tipo geral, da lista fornecida.
- conceito_chave: o conceito, regra ou fórmula que resolve a questão, em poucas palavras.
- explicacao: de 2 a 4 frases explicando por que o gabarito oficial é o correto (em certo/errado, por que o item está certo ou errado; em múltipla escolha, por que a alternativa correta é a correta e, se útil, o erro da distratora mais tentadora). Seja preciso e direto.
- gabarito_confere: "sim" se o gabarito oficial é consistente com o texto da questão; "nao" se parece incompatível (pode indicar erro na extração do texto ou no pareamento); "incerto" se não dá para avaliar (texto incompleto, depende de figura ausente, questão controversa).
- confianca: "alta", "media" ou "baixa" para a classificação.
Quando imagens da questão forem enviadas, elas são o recorte original da prova e prevalecem sobre o texto extraído (que pode ter fórmulas ilegíveis marcadas com �). Nesse caso preencha também a transcrição completa: contexto (texto-base), enunciado e alternativas, com fórmulas em LaTeX entre $...$, e descreva figuras ou gráficos de forma objetiva em descricao_figura (vazio se não houver).

Tipos de cobrança: {json.dumps(TIPOS, ensure_ascii=False)}

Taxonomia (Matéria > Tópico):
""" + '\n'.join(MATERIA_TOPICO)

BASE_PROPS = {
    'materia_topico': {'type': 'string', 'enum': MATERIA_TOPICO},
    'molde': {'type': 'string'},
    'tipo_cobranca': {'type': 'string', 'enum': TIPOS},
    'conceito_chave': {'type': 'string'},
    'explicacao': {'type': 'string'},
    'gabarito_confere': {'type': 'string', 'enum': ['sim', 'nao', 'incerto']},
    'confianca': {'type': 'string', 'enum': ['alta', 'media', 'baixa']},
}
SCHEMA_TEXTO = {'type': 'object', 'properties': BASE_PROPS, 'required': list(BASE_PROPS), 'additionalProperties': False}
TRANSC = {
    'type': 'object',
    'properties': {
        'contexto': {'type': 'string'},
        'enunciado': {'type': 'string'},
        'alternativas': {'type': 'array', 'items': {'type': 'string'}},
        'descricao_figura': {'type': 'string'},
    },
    'required': ['contexto', 'enunciado', 'alternativas', 'descricao_figura'],
    'additionalProperties': False,
}
SCHEMA_IMAGEM = {'type': 'object', 'properties': dict(BASE_PROPS, transcricao=TRANSC),
                 'required': list(BASE_PROPS) + ['transcricao'], 'additionalProperties': False}


def carregar(con, ids=None, pendentes=True):
    con.row_factory = sqlite3.Row
    q = 'select * from questoes'
    if pendentes:
        q += ' where id not in (select id from ia_resultados)'
    rows = [dict(r) for r in con.execute(q)]
    if ids is not None:
        rows = [r for r in rows if r['id'] in ids]
    return rows


def montar_params(q, modelo):
    alts = json.loads(q['alternativas']) if q['alternativas'] else None
    imgs = [p for p in json.loads(q['imagens'] or '[]') if os.path.exists(p)]
    partes = [f"Banca: {q['banca']} | Órgão: {q['orgao']} | Ano: {q['ano']} | Cargo: {q['cargo']}",
              f"Formato: {'certo/errado' if q['formato'] == 'CE' else 'múltipla escolha'}",
              f"Seção do caderno: {q['secao_caderno'] or '-'}"]
    if q['contexto']:
        partes.append(f"Texto-base / comando:\n{q['contexto']}")
    partes.append(f"{'Item' if q['formato'] == 'CE' else 'Enunciado'}:\n{q['enunciado']}")
    if alts:
        partes.append('Alternativas:\n' + '\n'.join(f'({k}) {v}' for k, v in alts.items()))
    partes.append(f"Gabarito oficial definitivo: {q['gabarito']}" if not q['anulada'] else 'Questão ANULADA pela banca (gabarito_confere = "incerto").')
    if q.get('justificativa_banca'):
        partes.append(f"Justificativa oficial da banca: {q['justificativa_banca']}")
    content = []
    for p in imgs:
        content.append({'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png',
                                                    'data': base64.standard_b64encode(open(p, 'rb').read()).decode()}})
    content.append({'type': 'text', 'text': '\n\n'.join(partes)})
    return dict(
        model=modelo,
        max_tokens=6000,
        output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA_IMAGEM if imgs else SCHEMA_TEXTO}},
        system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
        messages=[{'role': 'user', 'content': content}],
    )


def preparar_tabela(con):
    con.execute('''create table if not exists ia_resultados (
        id TEXT PRIMARY KEY, modelo TEXT, resultado TEXT, status TEXT,
        input_tokens INTEGER, output_tokens INTEGER, cache_read INTEGER, cache_write INTEGER, criado TEXT)''')
    con.commit()


def ler_resposta(msg):
    if msg.stop_reason == 'refusal':
        return None, 'recusa'
    if msg.stop_reason == 'max_tokens':
        return None, 'max_tokens'
    txt = next((b.text for b in msg.content if b.type == 'text'), '')
    try:
        return json.loads(txt), 'ok'
    except json.JSONDecodeError:
        return None, 'json_invalido'


def gravar(con, qid, modelo, dados, status, usage):
    con.execute('insert or replace into ia_resultados values (?,?,?,?,?,?,?,?,datetime("now"))',
                (qid, modelo, json.dumps(dados, ensure_ascii=False) if dados else None, status,
                 usage.input_tokens, usage.output_tokens, usage.cache_read_input_tokens or 0,
                 usage.cache_creation_input_tokens or 0))


def custo(usos, modelo, lote):
    pin, pout = PRECOS.get(modelo, PRECOS[MODELO_PADRAO])
    f = 0.5 if lote else 1.0
    t = 0
    for u in usos:
        t += (u.input_tokens * pin + (u.cache_creation_input_tokens or 0) * pin * 1.25
              + (u.cache_read_input_tokens or 0) * pin * 0.1 + u.output_tokens * pout) / 1e6
    return t * f


def cmd_teste(con, args):
    client = anthropic.Anthropic()
    todas = carregar(con, pendentes=False)
    com_img = [q for q in todas if q['imagens'] and json.loads(q['imagens'])]
    random.seed(args.seed)
    amostra = random.sample([q for q in todas if not (q['imagens'] and json.loads(q['imagens']))], max(1, args.n - 2)) + random.sample(com_img, min(2, len(com_img)))
    usos = []
    for q in amostra:
        msg = client.messages.create(**montar_params(q, args.modelo))
        dados, st = ler_resposta(msg)
        usos.append(msg.usage)
        gravar(con, q['id'], args.modelo, dados, st, msg.usage)
        print('=' * 100)
        print(q['id'], '| gabarito', q['gabarito'], '| status', st)
        print((q['contexto'] or '')[:200], '|', q['enunciado'][:300])
        print(json.dumps(dados, ensure_ascii=False, indent=1)[:2500])
        print('uso:', msg.usage.input_tokens, 'in /', msg.usage.output_tokens, 'out / cache leitura', msg.usage.cache_read_input_tokens)
    con.commit()
    n_total = len(todas)
    c = custo(usos, args.modelo, lote=False)
    print('\nCusto desta amostra (preço padrão): US$ %.3f' % c)
    print('Projeção para %d questões via Batches API (50%%): ~US$ %.0f' % (n_total, c / len(amostra) * n_total * 0.5))


def cmd_enviar(con, args):
    client = anthropic.Anthropic()
    pend = carregar(con)
    if args.limite:
        pend = pend[:args.limite]
    if not pend:
        print('Nada pendente.'); return
    reg = json.load(open(BATCHES)) if os.path.exists(BATCHES) else []
    for i in range(0, len(pend), args.tamanho):
        bloco = pend[i:i + args.tamanho]
        reqs = [Request(custom_id='q' + hashlib.sha1(q['id'].encode()).hexdigest()[:40],
                        params=MessageCreateParamsNonStreaming(**montar_params(q, args.modelo))) for q in bloco]
        mapa = {r['custom_id']: q['id'] for r, q in zip(reqs, bloco)}
        b = client.messages.batches.create(requests=reqs)
        reg.append({'batch_id': b.id, 'modelo': args.modelo, 'n': len(bloco), 'mapa': mapa, 'coletado': False})
        json.dump(reg, open(BATCHES, 'w'), indent=1)
        print('Lote enviado:', b.id, len(bloco), 'questões')


def cmd_status(con, args):
    client = anthropic.Anthropic()
    for r in json.load(open(BATCHES)) if os.path.exists(BATCHES) else []:
        b = client.messages.batches.retrieve(r['batch_id'])
        print(r['batch_id'], b.processing_status, dict(b.request_counts), 'coletado' if r['coletado'] else '')


def cmd_coletar(con, args):
    client = anthropic.Anthropic()
    reg = json.load(open(BATCHES)) if os.path.exists(BATCHES) else []
    for r in reg:
        if r['coletado']:
            continue
        b = client.messages.batches.retrieve(r['batch_id'])
        if b.processing_status != 'ended':
            print(r['batch_id'], 'ainda processando'); continue
        ok = err = 0
        for res in client.messages.batches.results(r['batch_id']):
            qid = r['mapa'].get(res.custom_id, res.custom_id)
            if res.result.type == 'succeeded':
                dados, st = ler_resposta(res.result.message)
                gravar(con, qid, r['modelo'], dados, st, res.result.message.usage)
                ok += st == 'ok'
                err += st != 'ok'
            else:
                err += 1  # errored / canceled / expired: fica pendente e entra no próximo envio
        con.commit()
        r['coletado'] = True
        json.dump(reg, open(BATCHES, 'w'), indent=1)
        print(r['batch_id'], 'ok', ok, 'com problema', err)
    # remove falhas para que sejam reenviadas
    con.execute("delete from ia_resultados where status != 'ok'")
    con.commit()


def cmd_aplicar(con, args):
    for col in ('molde', 'tipo_cobranca', 'conceito_chave', 'explicacao', 'gabarito_confere', 'transcricao', 'classificado_por'):
        try:
            con.execute(f'alter table questoes add column {col} TEXT')
        except sqlite3.OperationalError:
            pass
    n = 0
    for qid, res in con.execute("select id, resultado from ia_resultados where status='ok'").fetchall():
        d = json.loads(res)
        mat, top = d['materia_topico'].split(' > ', 1)
        con.execute('''update questoes set materia=?, topico=?, conf_classificacao=?, molde=?, tipo_cobranca=?,
                       conceito_chave=?, explicacao=?, gabarito_confere=?, transcricao=?, classificado_por='ia' where id=?''',
                    (mat, top, d['confianca'], d['molde'], d['tipo_cobranca'], d['conceito_chave'], d['explicacao'],
                     d['gabarito_confere'], json.dumps(d.get('transcricao'), ensure_ascii=False) if d.get('transcricao') else None, qid))
        n += 1
    con.commit()
    print(n, 'questões atualizadas com a análise da IA')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['teste', 'enviar', 'status', 'coletar', 'aplicar', 'previa'])
    ap.add_argument('--modelo', default=MODELO_PADRAO)
    ap.add_argument('--n', type=int, default=6)
    ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--limite', type=int, default=0)
    ap.add_argument('--tamanho', type=int, default=2000)
    args = ap.parse_args()
    con = sqlite3.connect(DB)
    preparar_tabela(con)
    if args.cmd == 'previa':  # sem chamar a API: mostra um pedido montado e o tamanho dos lotes
        qs = carregar(con)
        p = montar_params(qs[0], args.modelo)
        print('pendentes:', len(qs), '| com imagem:', sum(1 for q in qs if q['imagens'] and json.loads(q['imagens'])))
        print('opções de matéria>tópico:', len(MATERIA_TOPICO), '| tamanho do prompt de sistema (caracteres):', len(SYSTEM))
        print(p['messages'][0]['content'][-1]['text'][:1200])
        sys.exit()
    {'teste': cmd_teste, 'enviar': cmd_enviar, 'status': cmd_status, 'coletar': cmd_coletar, 'aplicar': cmd_aplicar}[args.cmd](con, args)
