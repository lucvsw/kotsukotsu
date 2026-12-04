# Regras de trabalho do projeto こつこつ

Versão pública de `PREFERENCIAS.md`, que fica só no computador do dono do projeto (junto com `memorias/`, fora do git). Quem trabalha sem esses arquivos (por exemplo, numa sessão na nuvem) segue estas regras. Ao mudar uma regra, atualize as duas versões.

## Objetivo
- Nome do app: こつこつ (kotsukotsu, "pouco a pouco, com constância"), escolhido em 02/12/2026.
- App pessoal de estudo para concursos de cargos de economista, com a prova INTEIRA (Português, Direito, RLM, AFO, Contabilidade, TI, Micro, Macro...), não só economia.
- Norte do app: "muita prática, espaçada, variada dentro de cada padrão, com correção na hora". A revisão traz outra questão do mesmo molde (padrão de cobrança), não a mesma questão.
- Método baseado em evidência: prática de recuperação, espaçamento (FSRS), confiança antes da resposta, intercalação na revisão, simulados no formato da banca, prioridade pelo ganho marginal de pontos.

## Fontes
- Só fontes oficiais e gabaritos definitivos (Cebraspe/Cespe e FGV). Agregadores como o PCI Concursos servem só de referência: o robots.txt deles proíbe baixar PDFs.

## Análise das questões
- Sem API: a análise é feita pelo Claude na sessão, em lotes de cerca de 25 questões, por subagentes.
- Um agente por vez, 3 lotes por rodada. Qualidade acima de velocidade, sem sobrecarregar a máquina.
- Ordem: as matérias gerais de maior peso primeiro (Direito Administrativo, AFO, Raciocínio Lógico, Contabilidade, Direito Constitucional, Economia do Setor Público...). Micro e Macro por último.
- Ao fim de cada rodada: conferir uma amostra e os problemas de extração relatados. Se a extração estiver errada, corrigir o extrator e comparar o banco antes e depois (contagem por caderno e conteúdo).
- Depois que todas as matérias estiverem analisadas: (i) explicação por tema, guiada pela forma como o tema é cobrado; (ii) design.

## Questões desatualizadas
- Quando a resposta dependia de norma revogada ou alterada: nota "Desatualizada:" na observação e versão atualizada (campo `atualizada`: enunciado, alternativas, gabarito, explicação e fonte), mantendo o mesmo padrão de cobrança.
- Crédito à original: "Adaptada da questão N do concurso X (ano), atualizada pela Lei Y".
- O app mostra a versão atualizada, corrige pelo gabarito dela e deixa a original acessível.
- Duas questões novas a partir de cada desatualizada (pedido de 27/11/2026): a versão atualizada, que cobra a regra vigente, e uma segunda que cobra exatamente que a regra antiga não vale mais (campo `regra_antiga`). Saber o que deixou de valer importa tanto quanto saber o que vale.

## Limites de uso
- Regra padrão: não passar de 50% da janela de 5 horas. Conferir o uso antes de cada passo pesado e parar perto do limite.
- Cuidar também do limite semanal. Conversas longas, com contexto quase cheio, consomem mais.
- Exceções valem só quando o dono do projeto autoriza, e só para a rodada em questão (ex.: 27/11/2026, "podemos ir além de 50% nesse round").

## Comunicação
- Em português. Relatório curto a cada rodada.

## Git
- O repositório é público. Nunca versionar dados pessoais, chaves ou tokens; `memorias/` e `PREFERENCIAS.md` ficam fora (`.gitignore`).
- Ao terminar uma etapa: commit só dos arquivos que você mudou e `git push` (várias sessões usam a mesma pasta).

## Explicações no app (pedido de 27/11/2026)
- Em toda questão analisada: um botão que explica a matéria necessária para responder (campo `conteudo`, antes da resposta) e a explicação do gabarito depois da resposta (campo `explicacao`). As duas no nível que a questão cobra, sem complicar.

## Interface do app (pedido de 02/12/2026)
- UI direta e intuitiva, sem meta-explicações (nada de frases como "Muita prática, espaçada, variada dentro de cada padrão, com correção na hora").
- Home: um único ponto de entrada para fazer questões variadas, com os temas mais cobrados e de maior peso aparecendo com mais frequência.
- Navegação: só três destinos, Início, Praticar e Mais (Erros, Painel, Mapa, Ajustes). No celular, barra embaixo com símbolos em vez de texto. O Praticar abre com duas opções: "Por matéria" (lista de áreas) e "Simulado". Ícone do Praticar é um alvo (o lápis parecia "editar"). Sem nome/ícone do app no topo, nem no desktop nem no celular.
- Início: sem repetir palavras (nada de título "Questões" + botão "Fazer questões" + "20 questões"). Botões "Questões" (sub "20 · N revisões") e "Estudo rápido" (flashcards); se houver sessão interrompida, "Continuar" (retoma onde parou) e "Novas questões" ao lado; embaixo, só "N hoje · N dias seguidos". Nada de estatística no Início (fica no Painel). As escolhas do Início têm o mesmo peso visual: cartões no mesmo tom de papel, sem bloco de cor forte; a principal só com o título em índigo (pedido de 02/12). No celular, os botões do Início ficam no meio da tela, empilhados e largos, para usar com uma mão só. No desktop, o espaço é usado em duas colunas: as ações à esquerda (com o que vem dentro: "Economia, Direito e mais 3") e uma coluna lateral calma com no máximo três blocos de relance que levam a uma ação (a semana, um tópico para focar, os erros para refazer).
- Visual: clean e leve, inspirado em livros e jornais: papel claro, serifa para leitura e títulos, fio fino no lugar de caixas, uma cor de destaque (azul de caneta), coluna estreita. Tema sempre claro: não segue o modo escuro do sistema nem do claude.ai. Paleta (decisão de 02/12, depois de testar a dele e 15 pesquisadas): cores tradicionais japonesas. Papel washi cru (kinari #f6f1e5), branco gofun #fdfbf6, tinta sumi #26221e, cinza nezumi #67625c, índigo ai #1e5271 como única tinta forte, kamenozoki #d7ecf5 para selecionado; acerto tokiwa #216a49, erro shu #ae4024, aviso odo #8a5f18. Princípios: ma (espaço), shibui (discrição), uma só cor forte.
- Design japonês (pedido de 02/12, "aplique esses princípios no design em si"): kanso (tirar fios e caixas; o tom do papel separa), ma (espaço generoso entre as partes), fukinsei (assimetria no desktop), shibui (cantos quase retos, nada chamativo), seijaku (animação calma, só opacidade). Tipos: Zen Old Mincho nos títulos, IBM Plex Sans na interface e nos números (algarismos tabulares; trocada em 02/12 no lugar da Zen Kaku Gothic New e da JetBrains Mono) e Newsreader na leitura longa, com entrelinha ~1,75. Os dias da semana são pequenos selos quadrados (hanko). Ícones em traço fino e motivos japoneses (telhado, mato do kyūdō, pedras); vazios preenchidos com elementos leves (seigaiha no pé da tela, montanhas distantes no Início), nunca sob texto de leitura (pedido de 02/12).
- Cores: pesquisar e entender a harmonia antes de aplicar; não basta trocar uma cor pela outra. Uso por papéis (60-30-10): 60% fundo linen; 30% superfícies (porcelain/white por cima, powder petal para selecionado, almond silk para bordas e trilhos); 10% destaque marrom no matiz do almond silk. Texto, cinza e acerto/erro/aviso derivados no mesmo matiz e conferidos no contraste WCAG (script banco/scripts/cores.py).
- Praticar: lista das grandes áreas (uma linha só para Direito, uma para Matemática juntando RL, financeira e estatística, uma para Línguas com inglês como padrão etc.), cada uma com um botão [Praticar]. Ao clicar, uma janela com duas opções: "Prática rápida" (questões variadas da área; em Línguas, só inglês) e "Personalizar" (escolher a matéria e depois o tópico).
- Questões em ordem aleatória, sem priorizar nenhuma banca.
- Nenhuma questão mostra recorte da prova original; equações e tabelas formatadas no próprio texto.
