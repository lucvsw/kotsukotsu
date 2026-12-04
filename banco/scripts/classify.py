"""Classificação de questões em matéria e tópico.

1) Se o cabeçalho de seção do caderno identifica a matéria, usa ele (confiança alta).
2) Senão, pontua palavras-chave do enunciado + texto-base (confiança média/baixa).
O tópico dentro da matéria é sempre por palavras-chave.
"""
import re
import unicodedata


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', s)


# matéria -> padrões do cabeçalho de seção
SECAO = [
    ('Direito Civil e Empresarial', r'direito (civil|empresarial|comercial|do consumidor|societario)|empresarial'),
    ('Direito Penal e Processual', r'penal|criminal|medicina legal|criminalistic'),
    ('Política Internacional', r'politica internacional|relacoes internacionais|direito internacional'),
    ('História e Geografia', r'historia|geografia'),
    ('Seguros, Previdência e Atuária', r'seguro|atuari|previdencia complementar|resseguro'),
    ('Meio Ambiente e Sustentabilidade', r'ambiental|meio ambiente|sustentab'),
    ('Língua Portuguesa', r'portugu|redacao oficial|compreensao.*texto|interpretacao de texto'),
    ('Língua Espanhola', r'espanhol'),
    ('Língua Francesa', r'frances'),
    ('Língua Inglesa', r'ingles|english|^text [ivx]+'),
    ('Raciocínio Lógico e Matemática', r'raciocinio|logic|matematica(?! financ)'),
    ('Matemática Financeira', r'matematica financ'),
    ('Estatística e Econometria', r'estatistic|econometri|metodos quantitativos'),
    ('Direito Constitucional', r'constitucional|processo legislativo'),
    ('Direito Administrativo', r'administrativo|licitac'),
    ('Direito Financeiro e Tributário', r'direito financeiro|tributari'),
    ('AFO e Orçamento Público', r'orcament|financas publicas e orcamento|administracao financeira'),
    ('Contabilidade', r'contab'),
    ('Auditoria e Controle', r'auditoria|controle externo|controle interno'),
    ('Administração Pública e Gestão', r'administracao publica|administracao geral|gestao publica|gestao de pessoas|governanca'),
    ('Políticas Públicas', r'politicas publicas|avaliacao de politicas'),
    ('Ciência Política', r'ciencia politica'),
    ('Ética e Legislação', r'etica|legislacao|regimento|estatuto|comissao de etica'),
    ('Tecnologia da Informação', r'informatica|tecnologia da informacao|dados|seguranca da informacao'),
    ('Atualidades e Realidade Brasileira', r'atualidade|realidade|conhecimentos gerais|historia|geografia|sustentabilidade|diversidade'),
    ('Microeconomia', r'microecon|teoria do consumidor|teoria da firma|organizacao industrial|regulacao'),
    ('Macroeconomia', r'macroecon|economia monetaria|politica monetaria'),
    ('Economia do Setor Público', r'setor publico|economia publica|financas publicas'),
    ('Economia Internacional', r'economia internacional|comercio internacional'),
    ('Economia Brasileira', r'economia brasileira|formacao economica'),
    ('Finanças e Sistema Financeiro', r'^financas$|mercado financeiro|sistema financeiro|mercado de capitais|financas corporativas'),
    ('Desenvolvimento e Crescimento', r'desenvolvimento economico|crescimento economico|economia regional'),
    ('Economia do Trabalho', r'economia do trabalho|mercado de trabalho|previdencia'),
]

# palavras-chave por matéria (peso 1 cada ocorrência; termos fortes peso 3 com prefixo '!')
KW = {
    'Direito Civil e Empresarial': ['!codigo civil', 'sociedade limitada', 'sociedade anonima', 'fusao', 'incorporacao', 'cisao', 'falencia', 'recuperacao judicial', 'contrato', 'obrigacoes', 'pessoa juridica', 'lei nova', 'revoga', 'prescricao', 'decadencia', 'codigo de defesa do consumidor', 'consumidor', 'titulos de credito', 'empresario'],
    'Direito Penal e Processual': ['crime', 'pena', 'codigo penal', 'inquerito', 'delito', 'dolo', 'culpa', 'prisao', 'processo penal', 'pericia', 'perito', 'cadaver', 'lesao', 'local de crime', 'vestigio'],
    'Política Internacional': ['geopolitica', 'onu', 'conselho de seguranca', 'otan', 'oriente medio', 'guerra fria', 'politica externa', 'itamaraty', 'mercosul', 'brics', 'diplomacia', 'tratado', 'acordo nuclear', 'uniao europeia'],
    'História e Geografia': ['imperio', 'colonia', 'republica velha', 'era vargas', 'regime militar', 'bioma', 'caatinga', 'cerrado', 'amazonia', 'relevo', 'clima', 'urbanizacao', 'populacao', 'seculo'],
    'Seguros, Previdência e Atuária': ['seguro', 'segurado', 'seguradora', 'resseguro', 'premio', 'sinistro', 'susep', 'atuarial', 'tabua de mortalidade', 'previdencia complementar', 'capitalizacao', 'provisoes tecnicas', 'apolice', 'corretor de seguros'],
    'Meio Ambiente e Sustentabilidade': ['meio ambiente', 'ambiental', 'sustentabilidade', 'efeito estufa', 'emissao', 'carbono', 'biocombustiveis', 'renovabio', 'licenciamento', 'desmatamento', 'mudancas climaticas', 'reciclagem', 'residuos'],
    'Microeconomia': ['!curva de demanda', '!curva de oferta', 'demanda', 'oferta', 'bem substituto', 'bens substitutos', 'complementar', 'retornos crescentes', 'retornos de escala', 'preco de equilibrio', 'excedente', 'consumidor', 'firma', 'empresa maximizadora', '!utilidade', '!curva de indiferenca', '!elasticidade', '!excedente do consumidor', '!monopolio', '!oligopolio', '!cournot', '!bertrand', '!stackelberg', '!equilibrio de nash', '!teoria dos jogos', 'estrategia dominante', '!custo marginal', '!receita marginal', 'funcao de producao', 'rendimentos de escala', '!slutsky', 'bem inferior', 'bem de giffen', '!concorrencia perfeita', 'concorrencia monopolistica', '!externalidade', 'bens publicos', '!selecao adversa', '!risco moral', 'assimetria de informacao', 'principal e agente', 'pareto', 'caixa de edgeworth', 'equilibrio geral', 'teorema do bem-estar', 'lei de walras', 'preferencias', 'cobb-douglas', 'isoquanta', 'maximizacao de lucro', 'economia comportamental', 'aversao ao risco', 'utilidade esperada', 'regulacao', 'poder de mercado', 'discriminacao de precos', 'barreiras a entrada', 'antitruste', 'cade'],
    'Macroeconomia': ['!is-lm', '!is lm', '!mundell', '!curva de phillips', '!multiplicador', '!demanda agregada', '!oferta agregada', '!produto interno bruto', '!pib', 'contas nacionais', '!politica monetaria', '!selic', '!copom', '!inflacao', '!taxa de juros', 'propensao marginal a consumir', 'keynes', '!solow', 'crescimento economico', 'ciclos economicos', 'novo-keynesian', 'novo keynesian', 'expectativas racionais', 'taxa natural de desemprego', 'nairu', 'regra de taylor', 'metas de inflacao', 'base monetaria', 'meios de pagamento', 'multiplicador monetario', 'deposito compulsorio', 'agregados monetarios', 'equivalencia ricardiana', 'consumo', 'investimento', 'poupanca', 'hiato do produto', 'estagflacao', 'deflacao', 'teoria quantitativa da moeda'],
    'Economia Internacional': ['!balanco de pagamentos', '!taxa de cambio', '!cambio', 'paridade do poder de compra', 'paridade de juros', 'vantagem comparativa', 'vantagens comparativas', 'ricardo', 'heckscher', 'ohlin', 'tarifa', 'protecionismo', 'balanca comercial', 'conta corrente', 'conta financeira', 'reservas internacionais', 'omc', 'fmi', 'termos de troca', 'exportacoes liquidas'],
    'Economia do Setor Público': ['!tributacao', '!tributo', 'imposto', 'carga tributaria', 'curva de laffer', 'incidencia tributaria', 'peso morto', 'bens publicos', 'resultado primario', 'resultado nominal', 'divida publica', 'divida bruta', 'divida liquida', 'deficit', 'superavit', 'teto de gastos', 'arcabouco fiscal', 'regra fiscal', 'federalismo fiscal', 'transferencias', 'progressivo', 'regressivo', 'equidade', 'falhas de governo', 'escolha publica', 'politica fiscal', 'gasto publico', 'necessidades de financiamento'],
    'Economia Brasileira': ['!plano real', '!plano cruzado', 'paeg', 'milagre economico', 'ii pnd', 'substituicao de importacoes', 'era vargas', 'juscelino', 'plano de metas', 'decada perdida', 'hiperinflacao', 'economia brasileira', 'plano collor', 'plano bresser', 'cafe', 'industrializacao brasileira', 'furtado', 'cepal', 'bolsa familia', 'desigualdade', 'gini'],
    'Finanças e Sistema Financeiro': ['!capm', '!wacc', 'valor presente liquido', '!vpl', '!tir', 'beta', 'carteira', 'markowitz', 'risco sistematico', 'acoes', 'debentures', 'derivativos', 'opcoes', 'swap', 'mercado futuro', 'renda fixa', 'tesouro direto', 'titulos publicos', 'cvm', 'basileia', 'conselho monetario nacional', 'cmn', 'sistema financeiro nacional', 'instituicoes financeiras', 'banco central', 'fgc', 'liquidez', 'credito', 'spread', 'duration', 'macroprudencia', 'cooperativas de credito', 'compliance', 'lavagem de dinheiro', 'open finance', 'pix'],
    'Estatística e Econometria': ['!regressao', '!minimos quadrados', '!mqo', 'heterocedasticidade', 'autocorrelacao', 'multicolinearidade', 'variavel instrumental', 'endogeneidade', 'dados em painel', 'efeito fixo', 'efeitos fixos', 'efeito aleatorio', 'serie temporal', 'series temporais', 'estacionari', 'raiz unitaria', 'cointegracao', 'arima', 'vetor autorregressivo', 'var ', 'probit', 'logit', 'diferencas em diferencas', 'variancia', 'desvio padrao', 'esperanca', 'distribuicao normal', 'intervalo de confianca', 'teste de hipotese', 'p-valor', 'estimador', 'maxima verossimilhanca', 'probabilidade', 'amostra', 'media', 'mediana', 'correlacao', 'cadeia de markov', 'qui-quadrado', 'binomial', 'poisson'],
    'Matemática Financeira': ['juros simples', 'juros compostos', 'taxa equivalente', 'taxa nominal', 'taxa efetiva', 'desconto comercial', 'desconto racional', 'amortizacao', 'tabela price', 'sac', 'montante', 'capitalizacao', 'anuidade', 'prestacoes', 'serie uniforme'],
    'Desenvolvimento e Crescimento': ['desenvolvimento economico', 'subdesenvolvimento', 'idh', 'armadilha da pobreza', 'romer', 'crescimento endogeno', 'capital humano', 'convergencia', 'economia regional', 'polos de crescimento', 'myrdal', 'hirschman', 'schumpeter', 'inovacao'],
    'Economia do Trabalho': ['mercado de trabalho', 'salario minimo', 'desemprego', 'previdencia', 'aposentadoria', 'informalidade', 'sindicato', 'capital humano', 'oferta de trabalho', 'salario de eficiencia', 'rotatividade'],
    'Contabilidade': ['!ativo', '!passivo', 'patrimonio liquido', 'balanco patrimonial', 'demonstracao do resultado', 'dre', 'dfc', 'fluxo de caixa', 'depreciacao', 'amortizacao', 'provisao', 'cpc', 'lancamento', 'debito', 'credito', 'escrituracao', 'mcasp', 'pcasp', 'ifrs', 'estoques', 'intangivel', 'imobilizado', 'contabilidade'],
    'AFO e Orçamento Público': ['!loa', '!ldo', '!ppa', 'lei orcamentaria', 'credito suplementar', 'credito especial', 'credito extraordinario', 'empenho', 'liquidacao da despesa', 'restos a pagar', 'receita corrente', 'despesa corrente', 'despesa de capital', 'lei de responsabilidade fiscal', 'lrf', 'lei 4.320', 'lei n.º 4.320', 'siafi', 'orcamento', 'dotacao', 'contingenciamento', 'principio da anualidade', 'principio da universalidade'],
    'Direito Constitucional': ['constituicao federal', 'cf/88', 'cf de 1988', 'emenda constitucional', 'direitos fundamentais', 'stf', 'supremo tribunal federal', 'controle de constitucionalidade', 'adi', 'mandado de seguranca', 'habeas', 'poder legislativo', 'poder executivo', 'poder judiciario', 'processo legislativo', 'medida provisoria', 'competencia da uniao', 'federacao', 'congresso nacional', 'senado federal', 'camara dos deputados', 'tribunal de contas'],
    'Direito Administrativo': ['ato administrativo', 'atos administrativos', 'licitacao', 'lei 14.133', 'lei n.º 14.133', 'contrato administrativo', 'servidor publico', 'servidores publicos', 'improbidade', 'poder de policia', 'administracao indireta', 'autarquia', 'fundacao publica', 'empresa publica', 'sociedade de economia mista', 'agencia reguladora', 'responsabilidade civil do estado', 'concessao', 'permissao', 'pregao', 'lei 8.112', 'processo administrativo', 'lei 9.784', 'principio da legalidade', 'principio da impessoalidade', 'moralidade', 'agentes publicos', 'bens publicos', 'desapropriacao', 'servico publico'],
    'Direito Financeiro e Tributário': ['codigo tributario', 'ctn', 'fato gerador', 'obrigacao tributaria', 'credito tributario', 'lancamento tributario', 'imunidade', 'isencao', 'icms', 'ipi', 'iss', 'contribuicoes sociais', 'taxa', 'competencia tributaria', 'reforma tributaria', 'ibs', 'cbs'],
    'Língua Portuguesa': ['vocabulo', 'frase', 'palavra', 'termo', 'sentido', 'significado', 'gramatical', 'gramatica', 'norma-padrao', 'norma culta', 'ortografia', 'acentuacao', 'semantic', 'sintatic', 'morfolog', 'figura de linguagem', 'metafora', 'ironia', 'tipologia textual', 'genero textual', '!texto', 'trecho', 'paragrafo', 'periodo', 'oracao', 'concordancia', 'regencia', 'crase', 'pontuacao', 'virgula', 'sentido original', 'correcao gramatical', 'coesao', 'coerencia', 'sinonimo', 'pronome', 'verbo', 'substantivo', 'adjetivo', 'adverbio', 'conjuncao', 'linha', 'autor', 'redacao oficial', 'manual de redacao', 'reescrita'],
    'Raciocínio Lógico e Matemática': ['distribuid', 'gavetas', 'quantas', 'quantos', 'numero de maneiras', 'probabilidade de', 'proposicao', 'proposicoes', 'tabela-verdade', 'tautologia', 'contradicao', 'conectivo', 'negacao', 'silogismo', 'conjuntos', 'diagrama', 'permutacao', 'arranjo', 'combinacao', 'analise combinatoria', 'progressao aritmetica', 'progressao geometrica', 'porcentagem', 'razao', 'proporcao', 'sequencia', 'equacao', 'funcao', 'geometria', 'logica'],
    'Tecnologia da Informação': ['rest', 'api', 'servidor', 'requisicoes', 'http', 'java', 'linguagem de programacao', 'banco de dados', 'sql', 'python', 'algoritmo', 'software', 'hardware', 'rede de computadores', 'nuvem', 'cloud', 'machine learning', 'aprendizado de maquina', 'inteligencia artificial', 'big data', 'lgpd', 'seguranca da informacao', 'criptografia', 'excel', 'planilha', 'power bi', 'business intelligence', 'data warehouse'],
    'Administração Pública e Gestão': ['planejamento estrategico', 'balanced scorecard', 'gestao de processos', 'gestao de projetos', 'gestao de pessoas', 'lideranca', 'motivacao', 'cultura organizacional', 'administracao publica gerencial', 'burocracia', 'patrimonialismo', 'governanca', 'nova gestao publica', 'governo eletronico', 'gestao por competencias', 'gestao de riscos', 'coso'],
    'Políticas Públicas': ['politica publica', 'politicas publicas', 'ciclo de politicas', 'formulacao', 'implementacao', 'avaliacao de impacto', 'agenda', 'policy', 'kingdon', 'incrementalismo', 'analise de impacto regulatorio', 'monitoramento e avaliacao', 'indicadores', 'grupo de controle', 'contrafactual'],
    'Auditoria e Controle': ['auditoria', 'auditor', 'controle externo', 'controle interno', 'tcu', 'parecer de auditoria', 'evidencia de auditoria', 'amostragem em auditoria', 'normas de auditoria', 'nbc ta', 'issai', 'tomada de contas', 'fiscalizacao'],
    'Ética e Legislação': ['codigo de etica', 'comissao de etica', 'conflito de interesses', 'decreto 1.171', 'conduta etica', 'sigilo', 'assedio', 'integridade'],
    'Língua Inglesa': [' the ', ' and ', ' of ', ' is ', ' are ', ' which ', ' that '],
}

# tópicos por matéria (o primeiro que pontuar mais ganha)
TOPICOS = {
    'Microeconomia': {
        'Teoria do consumidor': ['utilidade', 'indiferenca', 'preferencia', 'slutsky', 'restricao orcamentaria', 'bem inferior', 'giffen', 'demanda marshalliana', 'hicksiana', 'efeito renda', 'efeito substituicao', 'elasticidade'],
        'Teoria da firma e custos': ['funcao de producao', 'isoquanta', 'custo', 'rendimentos de escala', 'produtividade marginal', 'cobb-douglas', 'curto prazo', 'longo prazo'],
        'Estruturas de mercado': ['concorrencia perfeita', 'monopolio', 'oligopolio', 'cournot', 'bertrand', 'stackelberg', 'concorrencia monopolistica', 'cartel', 'discriminacao de precos', 'poder de mercado', 'markup'],
        'Teoria dos jogos': ['jogo', 'nash', 'estrategia dominante', 'estrategias mistas', 'subjogo', 'dilema dos prisioneiros', 'pay-off', 'payoff'],
        'Equilíbrio geral e bem-estar': ['equilibrio geral', 'bem-estar', 'pareto', 'edgeworth', 'walras', 'curva de contrato'],
        'Falhas de mercado e informação': ['externalidade', 'bens publicos', 'selecao adversa', 'risco moral', 'assimetria', 'principal', 'sinalizacao', 'coase', 'pigou'],
        'Incerteza e economia comportamental': ['risco', 'utilidade esperada', 'comportamental', 'kahneman', 'vies', 'heuristica', 'prospect'],
        'Regulação e organização industrial': ['regulacao', 'regulatoria', 'antitruste', 'cade', 'concentracao', 'herfindahl', 'barreiras a entrada', 'monopolio natural', 'tarifa', 'price cap'],
    },
    'Macroeconomia': {
        'Contas nacionais': ['pib', 'produto interno', 'renda nacional', 'contas nacionais', 'valor adicionado', 'deflator', 'pnb', 'renda disponivel'],
        'Modelo IS-LM e demanda agregada': ['is-lm', 'is lm', 'curva is', 'curva lm', 'demanda agregada', 'multiplicador', 'keynesian', 'armadilha da liquidez', 'crowding'],
        'Economia aberta (Mundell-Fleming)': ['mundell', 'fleming', 'cambio fixo', 'cambio flutuante', 'mobilidade de capitais', 'economia aberta'],
        'Oferta agregada, inflação e Phillips': ['oferta agregada', 'phillips', 'inflacao', 'nairu', 'taxa natural', 'expectativas', 'estagflacao'],
        'Política monetária e moeda': ['politica monetaria', 'selic', 'copom', 'base monetaria', 'multiplicador monetario', 'compulsorio', 'meios de pagamento', 'metas de inflacao', 'regra de taylor', 'moeda', 'operacoes compromissadas'],
        'Política fiscal e dívida': ['politica fiscal', 'divida', 'deficit', 'equivalencia ricardiana', 'resultado primario', 'gastos do governo'],
        'Crescimento econômico': ['solow', 'crescimento', 'estado estacionario', 'regra de ouro', 'progresso tecnico', 'romer'],
        'Consumo e investimento': ['consumo', 'investimento', 'poupanca', 'renda permanente', 'ciclo de vida', 'q de tobin', 'acelerador'],
        'Ciclos econômicos e escolas': ['ciclos', 'novo-keynesian', 'novo classico', 'ciclos reais', 'monetarismo', 'expectativas racionais', 'rigidez'],
    },
}


def _score(text, kws):
    s = 0
    for k in kws:
        w = 3 if k.startswith('!') else 1
        k = k.lstrip('!')
        if k.startswith(' '):
            s += w * text.count(k)
        else:
            s += w * len(re.findall(r'\b' + re.escape(k), text))
    return s


GENERIC = r'conhecimentos (especificos|basicos|gerais|complementares)|subarea|^$|especialidade|area|cargo|^parte|disciplina'


def classify(secao, texto, contexto=''):
    """Retorna (materia, topico, confianca)."""
    ns = norm(secao)
    materia, conf = None, 'baixa'
    if ns and not re.search(GENERIC, ns):
        for m, pat in SECAO:
            if re.search(pat, ns):
                materia, conf = m, 'alta'
                break
    t = ' ' + norm(texto + ' ' + contexto) + ' '
    if materia is None:
        scores = {m: _score(t, kws) for m, kws in KW.items()}
        best = sorted(scores.items(), key=lambda x: -x[1])
        if best[0][1] > 0:
            materia = best[0][0]
            second = best[1][1] if len(best) > 1 else 0
            conf = 'media' if best[0][1] >= 3 and best[0][1] >= 2 * max(second, 1) else 'baixa'
        else:
            materia = 'Não classificada'
    topico = None
    if materia in TOPICOS:
        ts = {k: _score(t, v) for k, v in TOPICOS[materia].items()}
        b = max(ts.items(), key=lambda x: x[1])
        if b[1] > 0:
            topico = b[0]
    return materia, topico, conf
