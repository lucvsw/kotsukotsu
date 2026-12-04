# Instruções para análise de lotes

Você analisa questões reais de concursos (cargos de economista e afins) para um app de estudo baseado em
reconhecimento de padrões de cobrança. Qualidade é mais importante que velocidade: leia cada questão inteira,
inclusive o texto-base, e confira o gabarito oficial antes de explicar.

## Entrada
Cada arquivo `data/lotes/<lote>.json` tem:
- `textos`: textos-base compartilhados, por chave (ex.: "T1"). A sequência "

" separa parágrafos. Marcadores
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
  desatualizada, explique a regra vigente. Fórmulas em LaTeX entre \( e \); "$" não delimita fórmula (o app lê R$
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
- Conceito ou definição direta
- Troca de conceito vizinho
- Generalização ou absolutização indevida
- Exceção à regra
- Inversão de causa, efeito ou sentido da relação
- Cálculo numérico
- Interpretação de gráfico, tabela ou dados
- Aplicação a caso hipotético
- Literalidade de lei ou norma
- Classificação ou enquadramento
- Comparação entre teorias, modelos ou institutos
- Compreensão e inferência de texto
- Reescrita, correção gramatical e sentido
- Associação de colunas ou V/F múltiplo
- Jurisprudência ou entendimento de tribunal
- Dado factual ou atualidade

## Taxonomia (Matéria > Tópico)
- Língua Portuguesa > Compreensão e interpretação de texto
- Língua Portuguesa > Tipologia e gêneros textuais
- Língua Portuguesa > Reescrita de frases (correção e sentido)
- Língua Portuguesa > Pontuação
- Língua Portuguesa > Concordância verbal e nominal
- Língua Portuguesa > Regência verbal e nominal
- Língua Portuguesa > Crase
- Língua Portuguesa > Colocação pronominal
- Língua Portuguesa > Pronomes e coesão referencial
- Língua Portuguesa > Conectivos e relações de sentido
- Língua Portuguesa > Sintaxe do período (coordenação e subordinação)
- Língua Portuguesa > Termos da oração
- Língua Portuguesa > Classes de palavras e morfologia
- Língua Portuguesa > Tempos e modos verbais
- Língua Portuguesa > Semântica e significação das palavras
- Língua Portuguesa > Ortografia e acentuação
- Língua Portuguesa > Redação oficial
- Língua Portuguesa > Coesão e coerência
- Língua Inglesa > Compreensão de texto
- Língua Inglesa > Vocabulário e significado contextual
- Língua Inglesa > Gramática
- Língua Inglesa > Referência pronominal e conectivos
- Língua Espanhola > Compreensão de texto
- Língua Espanhola > Vocabulário e significado contextual
- Língua Espanhola > Gramática
- Língua Francesa > Compreensão de texto
- Língua Francesa > Vocabulário e significado contextual
- Língua Francesa > Gramática
- Raciocínio Lógico e Matemática > Lógica proposicional (conectivos, tabelas-verdade)
- Raciocínio Lógico e Matemática > Equivalências e negações
- Raciocínio Lógico e Matemática > Argumentação e silogismos
- Raciocínio Lógico e Matemática > Lógica de primeira ordem e quantificadores
- Raciocínio Lógico e Matemática > Conjuntos e diagramas
- Raciocínio Lógico e Matemática > Análise combinatória
- Raciocínio Lógico e Matemática > Probabilidade
- Raciocínio Lógico e Matemática > Porcentagem, razão e proporção
- Raciocínio Lógico e Matemática > Sequências e progressões
- Raciocínio Lógico e Matemática > Equações, funções e problemas aritméticos
- Raciocínio Lógico e Matemática > Geometria
- Raciocínio Lógico e Matemática > Raciocínio sequencial e problemas lógicos
- Matemática Financeira > Juros simples
- Matemática Financeira > Juros compostos
- Matemática Financeira > Taxas (nominal, efetiva, equivalente, real)
- Matemática Financeira > Descontos
- Matemática Financeira > Séries de pagamentos e anuidades
- Matemática Financeira > Sistemas de amortização (SAC, Price)
- Matemática Financeira > VPL, TIR e análise de investimentos
- Estatística e Econometria > Estatística descritiva
- Estatística e Econometria > Probabilidade e variáveis aleatórias
- Estatística e Econometria > Distribuições de probabilidade
- Estatística e Econometria > Amostragem e inferência
- Estatística e Econometria > Testes de hipóteses e intervalos de confiança
- Estatística e Econometria > Regressão linear e MQO
- Estatística e Econometria > Violações de hipóteses (heterocedasticidade, autocorrelação, multicolinearidade)
- Estatística e Econometria > Endogeneidade e variáveis instrumentais
- Estatística e Econometria > Dados em painel
- Estatística e Econometria > Séries temporais
- Estatística e Econometria > Modelos de escolha discreta
- Estatística e Econometria > Avaliação de impacto (DiD, RDD, pareamento)
- Microeconomia > Teoria do consumidor
- Microeconomia > Demanda, oferta e elasticidades
- Microeconomia > Teoria da firma: produção e custos
- Microeconomia > Concorrência perfeita
- Microeconomia > Monopólio e discriminação de preços
- Microeconomia > Oligopólio (Cournot, Bertrand, Stackelberg)
- Microeconomia > Concorrência monopolística
- Microeconomia > Teoria dos jogos
- Microeconomia > Equilíbrio geral e bem-estar
- Microeconomia > Externalidades e bens públicos
- Microeconomia > Informação assimétrica (seleção adversa, risco moral, sinalização)
- Microeconomia > Incerteza e escolha sob risco
- Microeconomia > Economia comportamental
- Microeconomia > Mercados de fatores
- Microeconomia > Regulação e organização industrial
- Microeconomia > Defesa da concorrência e antitruste
- Macroeconomia > Contas nacionais
- Macroeconomia > Agregados monetários e criação de moeda
- Macroeconomia > Modelo keynesiano e multiplicador
- Macroeconomia > Modelo IS-LM
- Macroeconomia > Modelo IS-LM-BP / Mundell-Fleming
- Macroeconomia > Oferta agregada e curva de Phillips
- Macroeconomia > Inflação e expectativas
- Macroeconomia > Política monetária e regime de metas
- Macroeconomia > Política fiscal e dívida pública
- Macroeconomia > Consumo e investimento
- Macroeconomia > Crescimento econômico (Solow e endógeno)
- Macroeconomia > Ciclos econômicos e escolas de pensamento
- Macroeconomia > Mercado de trabalho e desemprego
- Economia do Setor Público > Funções do governo e falhas de mercado
- Economia do Setor Público > Bens públicos e externalidades
- Economia do Setor Público > Teoria da tributação (incidência, eficiência, equidade)
- Economia do Setor Público > Sistema tributário brasileiro e reforma tributária
- Economia do Setor Público > Gasto público e escolha pública
- Economia do Setor Público > Resultado fiscal (primário, nominal, operacional)
- Economia do Setor Público > Dívida pública e sustentabilidade
- Economia do Setor Público > Regras fiscais (LRF, arcabouço fiscal)
- Economia do Setor Público > Federalismo fiscal e transferências
- Economia do Setor Público > Previdência e seguridade social
- Economia Internacional > Teorias do comércio (Ricardo, Heckscher-Ohlin, novas teorias)
- Economia Internacional > Política comercial (tarifas, cotas, protecionismo)
- Economia Internacional > Balanço de pagamentos
- Economia Internacional > Taxa de câmbio e regimes cambiais
- Economia Internacional > Paridades (PPC, juros coberta e descoberta)
- Economia Internacional > Organismos e acordos internacionais
- Economia Internacional > Integração econômica e blocos
- Economia Brasileira > Brasil Colônia, Império e República Velha
- Economia Brasileira > Industrialização e substituição de importações
- Economia Brasileira > Plano de Metas e PAEG
- Economia Brasileira > Milagre econômico e II PND
- Economia Brasileira > Crise da dívida e anos 1980
- Economia Brasileira > Planos de estabilização e Plano Real
- Economia Brasileira > Economia brasileira recente
- Economia Brasileira > Distribuição de renda e desigualdade
- Economia Brasileira > Pensamento econômico brasileiro e CEPAL
- Desenvolvimento e Crescimento > Teorias do desenvolvimento
- Desenvolvimento e Crescimento > Desenvolvimento regional e urbano
- Desenvolvimento e Crescimento > Indicadores de desenvolvimento
- Desenvolvimento e Crescimento > Inovação e mudança tecnológica
- Desenvolvimento e Crescimento > Capital humano
- Economia do Trabalho > Oferta e demanda de trabalho
- Economia do Trabalho > Salário mínimo e instituições do mercado de trabalho
- Economia do Trabalho > Desemprego e informalidade
- Economia do Trabalho > Capital humano e retornos à educação
- Economia do Trabalho > Previdência e mercado de trabalho
- Finanças e Sistema Financeiro > Sistema Financeiro Nacional (estrutura e órgãos)
- Finanças e Sistema Financeiro > Banco Central e política monetária operacional
- Finanças e Sistema Financeiro > Regulação prudencial e Basileia
- Finanças e Sistema Financeiro > Mercado de capitais e valores mobiliários
- Finanças e Sistema Financeiro > Títulos públicos e renda fixa
- Finanças e Sistema Financeiro > Ações e mercado acionário
- Finanças e Sistema Financeiro > Derivativos
- Finanças e Sistema Financeiro > Risco e retorno (CAPM, carteiras, Markowitz)
- Finanças e Sistema Financeiro > Finanças corporativas (custo de capital, estrutura de capital)
- Finanças e Sistema Financeiro > Avaliação de empresas e projetos
- Finanças e Sistema Financeiro > Instituições financeiras e produtos bancários
- Finanças e Sistema Financeiro > Prevenção à lavagem de dinheiro e compliance
- Seguros, Previdência e Atuária > Mercado de seguros e resseguros
- Seguros, Previdência e Atuária > Previdência complementar
- Seguros, Previdência e Atuária > Matemática atuarial
- Seguros, Previdência e Atuária > Regulação de seguros (SUSEP)
- Contabilidade > Princípios e estrutura conceitual
- Contabilidade > Patrimônio e equação patrimonial
- Contabilidade > Escrituração e lançamentos
- Contabilidade > Balanço patrimonial
- Contabilidade > DRE e demais demonstrações
- Contabilidade > Análise das demonstrações contábeis
- Contabilidade > Estoques
- Contabilidade > Ativo imobilizado, depreciação e intangível
- Contabilidade > Provisões e passivos contingentes
- Contabilidade > Investimentos societários
- Contabilidade > Contabilidade de custos
- Contabilidade > Contabilidade pública (MCASP, PCASP)
- Contabilidade > Contabilidade de instituições financeiras
- AFO e Orçamento Público > Princípios orçamentários
- AFO e Orçamento Público > Ciclo orçamentário e instrumentos (PPA, LDO, LOA)
- AFO e Orçamento Público > Receita pública (classificação e estágios)
- AFO e Orçamento Público > Despesa pública (classificação e estágios)
- AFO e Orçamento Público > Créditos adicionais
- AFO e Orçamento Público > Restos a pagar e despesas de exercícios anteriores
- AFO e Orçamento Público > Lei de Responsabilidade Fiscal
- AFO e Orçamento Público > Lei 4.320/1964
- AFO e Orçamento Público > Execução orçamentária e financeira
- AFO e Orçamento Público > Orçamento na Constituição
- Direito Constitucional > Princípios fundamentais
- Direito Constitucional > Direitos e garantias fundamentais
- Direito Constitucional > Remédios constitucionais
- Direito Constitucional > Organização do Estado
- Direito Constitucional > Organização dos Poderes
- Direito Constitucional > Processo legislativo
- Direito Constitucional > Controle de constitucionalidade
- Direito Constitucional > Administração pública na Constituição
- Direito Constitucional > Ordem econômica e financeira
- Direito Constitucional > Tributação e orçamento na Constituição
- Direito Constitucional > Fiscalização e tribunais de contas
- Direito Administrativo > Conceito, fontes e regime jurídico-administrativo
- Direito Administrativo > Princípios da administração pública
- Direito Administrativo > Organização administrativa (direta e indireta)
- Direito Administrativo > Atos administrativos
- Direito Administrativo > Poderes administrativos
- Direito Administrativo > Agentes públicos e Lei 8.112/1990
- Direito Administrativo > Licitações e contratos (Lei 14.133/2021)
- Direito Administrativo > Serviços públicos, concessões e PPPs
- Direito Administrativo > Responsabilidade civil do Estado
- Direito Administrativo > Improbidade administrativa
- Direito Administrativo > Processo administrativo (Lei 9.784/1999)
- Direito Administrativo > Controle da administração
- Direito Administrativo > Bens públicos e intervenção na propriedade
- Direito Administrativo > Agências reguladoras
- Direito Financeiro e Tributário > Sistema tributário nacional
- Direito Financeiro e Tributário > Competência tributária e imunidades
- Direito Financeiro e Tributário > Tributos em espécie
- Direito Financeiro e Tributário > Obrigação e crédito tributário
- Direito Financeiro e Tributário > Reforma tributária (IBS/CBS)
- Direito Financeiro e Tributário > Direito financeiro
- Direito Civil e Empresarial > Parte geral do Direito Civil
- Direito Civil e Empresarial > Obrigações e contratos
- Direito Civil e Empresarial > Direito empresarial e sociedades
- Direito Civil e Empresarial > Falência e recuperação
- Direito Civil e Empresarial > Direito do consumidor
- Direito Civil e Empresarial > LINDB
- Direito Civil e Empresarial > Direito Processual Civil
- Direito Penal e Processual > Direito penal
- Direito Penal e Processual > Processo penal
- Direito Penal e Processual > Crimes contra a administração pública
- Direito Penal e Processual > Legislação penal especial
- Direito Penal e Processual > Criminalística e perícia
- Auditoria e Controle > Normas de auditoria
- Auditoria e Controle > Planejamento e riscos de auditoria
- Auditoria e Controle > Evidências, testes e amostragem
- Auditoria e Controle > Relatórios e opinião
- Auditoria e Controle > Auditoria governamental e controle externo
- Auditoria e Controle > Controle interno e gestão de riscos (COSO)
- Auditoria e Controle > Tribunal de Contas da União
- Administração Pública e Gestão > Modelos de administração pública
- Administração Pública e Gestão > Planejamento estratégico
- Administração Pública e Gestão > Gestão de processos e projetos
- Administração Pública e Gestão > Gestão de pessoas
- Administração Pública e Gestão > Gestão de recursos materiais e patrimoniais
- Administração Pública e Gestão > Governança pública
- Administração Pública e Gestão > Gestão por resultados e indicadores
- Administração Pública e Gestão > Inovação e governo digital
- Administração Pública e Gestão > Comportamento organizacional
- Políticas Públicas > Ciclo de políticas públicas
- Políticas Públicas > Formação de agenda e atores
- Políticas Públicas > Implementação
- Políticas Públicas > Avaliação e monitoramento
- Políticas Públicas > Análise de impacto regulatório
- Ciência Política > Estado, poder e democracia
- Ciência Política > Sistemas de governo e eleitorais
- Ciência Política > Partidos e representação
- Ciência Política > Federalismo e relações intergovernamentais
- Ciência Política > Sociologia (classes, estratificação, métodos de pesquisa social)
- Ética e Legislação > Ética no serviço público
- Ética e Legislação > Código de ética e conduta
- Ética e Legislação > Legislação específica do órgão
- Ética e Legislação > Acesso à informação e LGPD
- Ética e Legislação > Diversidade, inclusão e direitos humanos
- Ética e Legislação > Integridade e anticorrupção
- Tecnologia da Informação > Informática básica e pacote Office
- Tecnologia da Informação > Banco de dados e SQL
- Tecnologia da Informação > Análise de dados e BI
- Tecnologia da Informação > Programação e Python
- Tecnologia da Informação > Engenharia de software e DevOps (UML, versionamento, CI/CD)
- Tecnologia da Informação > Ciência de dados e aprendizado de máquina
- Tecnologia da Informação > Redes e internet
- Tecnologia da Informação > Segurança da informação
- Tecnologia da Informação > Governança de TI
- História e Geografia > História do Brasil
- História e Geografia > História mundial
- História e Geografia > Geografia do Brasil
- História e Geografia > Geografia mundial e regional
- Política Internacional > Política externa brasileira
- Política Internacional > Relações internacionais contemporâneas
- Política Internacional > Organizações internacionais
- Política Internacional > Direito internacional público
- Meio Ambiente e Sustentabilidade > Legislação ambiental
- Meio Ambiente e Sustentabilidade > Mudanças climáticas e energia
- Meio Ambiente e Sustentabilidade > Desenvolvimento sustentável e ESG
- Meio Ambiente e Sustentabilidade > Economia ambiental e valoração
- Atualidades e Realidade Brasileira > Realidade socioeconômica brasileira
- Atualidades e Realidade Brasileira > Realidade regional/estadual
- Atualidades e Realidade Brasileira > Temas contemporâneos
