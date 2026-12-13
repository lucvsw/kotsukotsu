# Guia para escrever um material de estudo (aba Estudar do app こつこつ)

Modelo aprovado pelo Lucas em 03/12/2026: `lingua-portuguesa/adverbio-locucao-adverbial.md`. Leia-o inteiro antes de escrever: ele é o padrão de tom, profundidade, tamanho e formato. Cada material novo segue a mesma estrutura.

## Para quem e para quê

Candidato a concurso de economista (Cebraspe e FGV), estudando sozinho pelo app. O material é **completo**: traz tudo o que é preciso para dominar o tema e acertar as questões da banca, e não um resumo ou cartinha. O que decide o recorte é **como a banca cobra o tema**: leia as questões do banco antes de escrever (ver "Pesquisa" abaixo) e organize a explicação em torno desses eixos de cobrança.

## Estrutura (nesta ordem; os títulos ## levam o kanji antes do " · ")

1. Cabeçalho entre linhas `---` (ver "Formato").
2. `> ` Quadro de abertura: o que é o tema em uma frase, quantas questões do banco passam por ele (o número que `questoes_regex` liga, com a divisão por banca) e **quais são os eixos de cobrança**, que o material vai seguir.
3. `## 問い · A pergunta de abertura`: uma frase pedindo para tentar antes de ler, depois 3 itens reais do banco (?? com => e resposta explicada). Escolha itens que tocam eixos diferentes. Tentar antes de estudar melhora a retenção (efeito do pré-teste).
4. `## 練り上げ · Compare três raciocínios`: tabela com três raciocínios para um dos itens de abertura (A: erro típico; B: acerta por intuição sem saber justificar; C: o raciocínio completo, em passos numerados no texto **(1)**, **(2)**, **(3)**), cada um com comentário. Fechar com uma frase dizendo que o caminho C é o que se treina a seguir.
5. `## 一歩 1 · …` até `## 一歩 N · …` (em geral 5 a 8 passos curtos): cada passo é uma ideia. Dentro de cada passo: regra → exemplo concreto → contraexemplo → **por quê**. Use tabelas para classificações, casos reais do banco citados como “(Cebraspe 2022)” e uma pergunta ?? ao fim do passo. Pelo menos um passo tem `### 変式 · Mude uma coisa só e veja o que muda`: séries de frases quase iguais em que muda um único elemento e muda a resposta (ensino com variação). Use `### ` para subtítulos sem kanji.
6. `## 手本 · Um item resolvido passo a passo`: um item real do banco (diferente dos da abertura), resolvido em **Passo 1.**, **Passo 2.**, **Passo 3.** (parágrafos em negrito, não lista numerada), e o último passo como pergunta para o aluno: `?? **Passo 4 (sua vez).** …` com a resposta em `=>`.
7. `## 誤解 · Mito e fato`: tabela `| Mito | Fato |` com 5 a 7 confusões comuns do tema, cada uma desfeita com a regra e um exemplo.
8. `## 守破離 · Pratique em três níveis`: três blocos com rótulos em negrito, sem japonês: `**Reconhecer** (a forma básica)`, `**Aplicar no contexto** (a mesma ideia em situações novas)`, `**Julgar como a banca** (itens no formato da prova)`, cada um com 3 perguntas ?? e respostas =>. No terceiro, itens no formato Cebraspe (certo/errado) e FGV (múltipla escolha), marcados “(Formato Cebraspe)” / “(Formato FGV)” quando escritos por você.
9. `## まとめ · O quadro inteiro`: tabela `| Pergunta | Como responder |` com o tema inteiro numa tela só.
10. `## Fontes`: gramáticas e normas consultadas e “Questões do banco (Cebraspe e FGV, anos) citadas ao longo do texto.”

Se o tema tiver uma ponte natural com outro verbete (ex.: advérbio → orações adverbiais), diga em uma frase no último 一歩 que aquele tema tem material próprio. Os títulos dos outros verbetes estão em `lingua-portuguesa.verbetes.json`.

## Formato (o app lê um markdown simples)

- Cabeçalho:
  ```
  ---
  slug: <slug do catálogo>
  materia: Língua Portuguesa
  topico: <tópico do catálogo>
  titulo: <título do catálogo>
  resumo: <uma frase com o que o material cobre>
  tempo: <N> min, em <N> passos
  questoes_regex: <regex Python, sem maiúsculas/minúsculas, que liga as questões do tema>
  ---
  ```
- Blocos separados por linha em branco. `## ` e `### ` títulos; `> ` quadro de destaque; tabelas markdown; listas com `- `; **negrito**, *itálico* (nunca um dentro do outro: o app não lê *itálico* dentro de **negrito**).
- Pergunta com resposta escondida: uma linha `?? pergunta` e, **na linha seguinte, sem linha em branco**, `=> resposta`.
- Japonês só nos títulos ## e ### no formato `kanji · Título`, e só os kanjis da estrutura acima (問い, 練り上げ, 一歩, 変式, 手本, 誤解, 守破離, まとめ). Nenhuma palavra japonesa no corpo nem nas perguntas.
- Não use listas numeradas (`1.`), nem `$`, nem travessão (—) como pausa no meio da frase (prefira vírgula, dois-pontos ou parênteses). Aspas curvas “ ” nos exemplos.
- Tamanho: entre 15 e 25 mil caracteres, como o de advérbio. Tema grande demais: priorize o que a banca cobra e diga o que fica para outro verbete.

## Pesquisa (obrigatória antes de escrever)

- Veja como o banco cobra o tema:
  `cd banco && python3 -I scripts/estudo_busca.py '<regex>' --max 80` (mostra contagem por banca, enunciado, gabarito e explicação; `--texto` traz o trecho do texto-base).
- Ajuste o regex até ele pegar as questões do tema sem trazer muitas de outros temas (leia uma amostra). Esse regex vai para `questoes_regex` e é ele que liga o botão “Praticar as questões do tema”. O número do quadro de abertura é a contagem que ele dá.
- O texto-base não aparece no material: todo item citado precisa se bastar. Traga o trecho de que ele depende (“Em “…”, a substituição…”, ou “Texto: …” com o resumo e as frases que importam) e tire as referências de lugar (“linha 17”, “no segundo parágrafo”, “no início do texto”, “no texto 1”). Isso vale também para o 手本 e para as respostas: se a resposta usa uma frase do texto, a frase precisa estar no item. Pegue os trechos com `--texto` no `estudo_busca`.
- Citações reais: só cite “(Cebraspe 2022)” ou “(FGV 2024)” quando o item existir no banco, com o sentido e o gabarito que o banco mostra. Itens inventados levam “(Formato Cebraspe)” ou “(Formato FGV)”.
- Gramática: siga Bechara (*Moderna Gramática Portuguesa*), Cunha e Cintra (*Nova Gramática do Português Contemporâneo*) e a NGB (1959); em redação oficial, o *Manual de Redação da Presidência da República* (3ª ed., 2018); em ortografia, o Acordo Ortográfico de 1990 e o VOLP. Quando gramáticos divergem, diga em uma frase e mostre o que a banca tem aceitado.
- Exatidão acima de tudo: confira cada regra e cada exemplo. Na dúvida sobre um ponto, deixe-o de fora em vez de arriscar.

## Escrita

Português do Brasil, frases curtas, tom de um bom professor falando com um aluno adulto. Conte cada caso real **em frases completas**, como um professor contaria: o que o texto dizia, o que o item afirmava, qual foi o gabarito e **por quê**, ligados por verbos e conectivos. Nada de ficha telegráfica com rótulos (“Texto: … Item: … **Certo.**”), setas (“X” → “Y”: **prejudica.**) ou citação remendada com parênteses (“foram utilizadas para várias finalidades” (colonização, guerra, comércio)). Exemplo bom: “Numa prova de 2024, o Cebraspe partiu de um texto segundo o qual as primeiras carretas “foram utilizadas para várias finalidades”, como a colonização, a guerra e o comércio. O item dizia que havia uma “multiplicidade de funções” associada a elas, e estava certo: é a mesma informação com outras palavras.” Tabelas podem ser concisas; o corpo do texto, não. Explique o **porquê** das regras. Exemplos curtos e concretos, de preferência tirados das questões do banco. Nada de frases de efeito, de abertura genérica (“Neste material você vai…”), de repetição do título nem de resumo no fim de cada seção.

## Conferência

`cd banco && python3 -I scripts/estudo_checar.py data/estudo/lingua-portuguesa/<slug>.md` precisa dar “ok” (avisos de travessão devem ser resolvidos). Depois `python3 -I scripts/estudo.py` mostra quantas questões o material liga.

## Direito (a partir de 13/12/2026)

Vale tudo o que está acima, com estas diferenças:

- Arquivo em `data/estudo/<pasta da matéria>/<slug>.md` (ex.: `direito-administrativo/`), com `materia:` igual à do catálogo (`direito-administrativo.verbetes.json`). A busca leva `--materia "Direito Administrativo"`.
- Fontes, nesta ordem: Constituição e leis no texto **vigente** (com as alterações até hoje), súmulas vinculantes, súmulas e teses de repercussão geral ou repetitivos do STF e do STJ; a doutrina (Di Pietro, Carvalho Filho, Celso Antônio Bandeira de Mello, Hely Lopes Meirelles) só para conceitos e quando os autores divergem, dizendo em uma frase o que a banca aceita.
- Norma que mudou: ensine a regra de hoje. Se um item do banco foi feito com a norma antiga (Lei 8.666/1993, Lei 8.429/1992 antes da Lei 14.230/2021, Lei 8.112 antes de uma alteração), diga em uma frase o que valia, qual lei mudou e o que vale agora; nunca apresente a regra revogada como atual. A explicação do banco marca esses casos com "Desatualizada".
- Cite artigo, inciso, súmula ou tema só quando tiver certeza do número; na dúvida, descreva a regra sem o número. Julgado incerto fica de fora.
- Lei seca: a banca troca uma palavra (pode/deve, sempre/em regra, somente, vedado, prazo, quórum, competência). Mostre a palavra que decide e use tabelas para prazos, espécies, requisitos e comparações (ex.: dispensa × inexigibilidade).
- O 変式 funciona bem com casos hipotéticos: o mesmo caso em que muda um elemento só (o valor, o prazo, o dolo, o tipo de entidade) e muda a resposta.
- Gabarito discutível ou jurisprudência dividida: diga a outra leitura em uma frase, sem endossar.
