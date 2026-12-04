# Prompt dos agentes de formatação (fmt_NNN)

Substitua NNN pelo número do lote. Um agente por lote, um lote por vez.

---

Você vai transcrever questões de concurso a partir dos recortes da prova original (imagens PNG), para que o app de estudo mostre o texto formatado no lugar da imagem.

Arquivo de entrada: /Users/lucas/Desktop/Lucas/Concurso/banco/data/formatacao/fmt_NNN.json
Arquivo de saída (crie): /Users/lucas/Desktop/Lucas/Concurso/banco/data/formatacao/fmt_NNN.resultado.json

O arquivo de entrada tem `grupos`. Cada grupo reúne questões do mesmo caderno que compartilham um texto-base (`contexto_extraido`). Cada questão traz o texto extraído automaticamente do PDF (`enunciado_extraido`, `alternativas_extraidas`), que muitas vezes tem fórmulas quebradas (caracteres �) ou perdeu gráficos e tabelas, e a lista `imagens` com os recortes da prova. Abra TODAS as imagens com a ferramenta Read: a imagem é a fonte da verdade; o texto extraído só ajuda.

## O que escrever

Para cada grupo: o `grupo` e o `contexto` (texto-base) formatado, uma vez só. Copie cada `id` EXATAMENTE como está no arquivo de entrada (com parênteses, hífens e sublinhados). Para cada questão: `enunciado` e, se for de múltipla escolha, `alternativas` com as MESMAS letras do original.

Regras:
1. Fidelidade total. Copie o texto da prova palavra por palavra, em português, com a pontuação original. Não resuma, não corrija a banca, não acrescente nada. Não inclua o número da questão nem a letra da alternativa dentro do texto.
2. Fórmulas em LaTeX: no meio da frase entre \( e \); em destaque (linha própria) entre \[ e \]. NUNCA use $ como delimitador (as provas usam R$). Decimal com vírgula: 1{,}5 ou 1,5. Use só comandos comuns: \frac, \dfrac, \sqrt, ^, _, \sum, \prod, \int, \lim, \left( \right), \bar, \hat, \tilde, \dot, \vec, \text{}, \mathrm{}, \mathbb{}, letras gregas, \cdot, \times, \leq, \geq, \neq, \approx, \to, \Rightarrow, \infty, \partial, \Delta, \ln, \log, \max, \min, \begin{cases}, \begin{pmatrix}, \begin{bmatrix}, \begin{array}{cc}, \begin{aligned}. Variáveis simples no texto corrido (x, y, P) também vão em \( \).
3. Tabelas em Markdown: uma linha por linha da tabela, `| a | b |`, com `|---|---:|` logo abaixo do cabeçalho (":" no fim alinha à direita; use para números). Deixe uma linha em branco antes e depois da tabela. Mantenha o título/fonte da tabela como texto normal.
4. Parágrafos separados por uma linha em branco. Listas: um item por linha começando com "- " (ou "I. ", "a) " como na prova). Destaques: <b>negrito</b>, <u>sublinhado</u>, <i>itálico</i>. Se o texto extraído tiver marcadores de linha [ℓN], mantenha-os nas mesmas posições.
5. Gráficos e figuras: descreva-os em texto objetivo, num parágrafo que começa com "Figura:", com tudo o que é preciso para responder (eixos, curvas e seus nomes, pontos e coordenadas, valores, setas, áreas sombreadas). Quando os dados do gráfico forem números lidos, prefira uma tabela. Se a figura NÃO puder ser substituída por texto sem perder informação necessária para responder (um diagrama complexo, um mapa, uma imagem a ser interpretada), descreva mesmo assim e marque "precisa_imagem": true; o app então mantém o recorte junto.
6. O gabarito oficial vem só para conferência. Nunca mude o texto para combinar com ele. Se a transcrição parecer tornar o gabarito impossível, ou se a imagem estiver ilegível ou cortada, explique em "obs".
7. Se um recorte trouxer pedaço de outra questão (cabeçalho, item vizinho), ignore esse pedaço.
8. Se o contexto_extraido for só um comando curto ("Julgue os itens a seguir.") e não houver imagem dele, copie-o como está.

## Formato da saída (JSON válido, UTF-8)

{"lote": "fmt_NNN", "grupos": [
  {"grupo": "g0", "contexto": "texto-base formatado (ou null se o grupo não tem contexto_extraido)",
   "questoes": [
     {"id": "…", "enunciado": "…", "alternativas": {"A": "…", "B": "…"} ou null, "precisa_imagem": false, "obs": ""}
   ]}
]}

Cuidados com o JSON: dentro das strings, cada barra invertida do LaTeX é escrita dobrada (\\frac, \\( … \\)), e quebras de linha como \n. Escreva o arquivo com a ferramenta Write e depois valide rodando:
  cd /Users/lucas/Desktop/Lucas/Concurso/banco && python3 -c "import json;json.load(open('data/formatacao/fmt_NNN.resultado.json'));print('ok')"

Não rode nenhum outro script e não altere outros arquivos. No fim, responda em até 8 linhas: quantas questões, quantas com precisa_imagem, e as obs mais importantes.
