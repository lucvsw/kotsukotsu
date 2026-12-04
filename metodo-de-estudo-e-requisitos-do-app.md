# Método de estudo para concursos e requisitos do app

Base de projeto do app de questões de concursos de nível superior em Economia.
Versão 1, 22/11/2026.

---

## Parte A: o que a literatura diz

### A.1 Grau de confiança da evidência

| Técnica | Evidência | Fonte principal |
|---|---|---|
| Testar-se (retrieval practice / testing effect) | **Forte.** Centenas de experimentos; em sala de aula, g ≈ 0,50 (222 estudos, 48 mil alunos) | Dunlosky et al. (2013); Yang et al. (2021) |
| Espaçamento (distributed practice) | **Forte.** Classificada como "alta utilidade" | Dunlosky et al. (2013); Cepeda et al. (2008) |
| Espaçamento + testagem combinados | **Forte.** É a combinação que mais protege contra o esquecimento | Carpenter, Pan & Butler (2022) |
| Feedback após o erro, com atenção aos erros cometidos com alta confiança | **Boa.** Efeito de hipercorreção | Butterfield & Metcalfe (2001); Metcalfe (2017) |
| Intercalar assuntos (interleaving) | **Moderada.** g ≈ 0,42 no geral, 0,34 em matemática; funciona melhor para distinguir categorias parecidas | Brunmair & Richter (2019) |
| Exemplos resolvidos para iniciantes em conteúdo quantitativo | **Boa** para iniciantes; a vantagem cai quando a pessoa já domina o assunto (expertise reversal) | Teoria da carga cognitiva (Sweller, Kalyuga) |
| Treinar no formato da prova (transfer-appropriate processing) | **Boa.** É um dos moderadores do efeito de testagem | Yang et al. (2021) |
| Reler, grifar, resumir | **Baixa utilidade** | Dunlosky et al. (2013) |
| Práticas específicas de concurseiro (ciclo de estudos, edital verticalizado, "resolver 20 mil questões") | **Fraca, só relatos.** Não achei estudo revisado por pares; há só material de cursinho e enquetes sem metodologia | Blogs de cursinhos (Estratégia, Gran) |

### A.2 Conclusões principais

1. **A unidade de estudo é a tentativa de lembrar, não a leitura.** Resolver questões já é testagem, e é por isso que o método "teoria mínima + muita questão" dos concurseiros funciona: ele bate com a evidência mais sólida que existe. O problema da maioria dos sites é que tratam a questão como um evento único (resolveu, viu o gabarito, nunca mais volta). O ganho vem de **voltar a ela no momento certo**.

2. **O espaçamento ideal depende da data da prova.** Cepeda et al. (2008): o intervalo ótimo entre revisões é de cerca de 20–40% do tempo até a prova quando ela está a uma semana, e cai para 5–10% quando está a um ano. Na prática, revisar quando você já esqueceu um pouco, mas não tudo. Um agendador moderno (FSRS) estima a probabilidade de você lembrar de cada item e agenda a revisão quando ela cai para um alvo (por exemplo, 85–90%). No benchmark público com cerca de 10 mil coleções do Anki, ele supera o SM-2, o algoritmo clássico do Anki, em cerca de 97% dos casos.

3. **Errar com certeza vale ouro.** Erros cometidos com alta confiança são corrigidos com mais facilidade depois do feedback (hipercorreção), mas tendem a voltar se não forem revisados. Por isso o app deve **pedir seu grau de confiança antes de mostrar o gabarito** e dar prioridade de revisão a esses erros.

4. **Confiança calibrada vira nota no Cebraspe.** No formato certo/errado com "uma errada anula uma certa", responder só compensa se a sua chance de acertar for maior que 50%. Quem sabe estimar a própria certeza (calibração) decide melhor quando deixar em branco. Isso dá para treinar e medir: o app mostra a curva "quando digo 70% de certeza, acerto quanto?".

5. **Intercalar na revisão, agrupar no primeiro contato.** Ao aprender um assunto novo, faça questões agrupadas daquele assunto. Na revisão, misture assuntos parecidos, porque a prova exige reconhecer qual ferramenta usar (multiplicador keynesiano ou monetário? excedente do consumidor ou do produtor? ato vinculado ou discricionário?).

6. **Conteúdo quantitativo pede outro tratamento.** Para micro e macro com conta, matemática financeira e estatística, o iniciante aprende mais com exemplos resolvidos passo a passo, tirando os passos aos poucos, do que resolvendo do zero. Para quem já domina o assunto (provavelmente o seu caso em economia), o certo é ir direto às questões.

7. **Sensação de domínio engana.** Releitura e estudo em bloco *parecem* mais eficazes do que são, e testagem e intercalação parecem piores do que são (Kornell & Bjork 2008; Soderstrom & Bjork 2015). Por isso o app deve mostrar **retenção real** (acerto em revisões depois de dias) em vez de volume ("você resolveu 300 questões hoje!").

8. **Simulados treinam o que as questões soltas não treinam:** gestão de tempo, resistência mental e estratégia de chute. Também há evidência de que a testagem frequente reduz a ansiedade de prova (Agarwal et al., 2014).

### A.3 O que vem da prática dos concursos, sem evidência formal, mas coerente com ela

- **Edital verticalizado:** listar cada tópico do edital e acompanhar o domínio de cada um.
- **Incidência por assunto:** poucos assuntos concentram a maior parte das questões de cada banca (Pareto). Estudar pelo que mais cai.
- **Ciclo de estudos:** em vez de uma grade semanal fixa, uma fila de matérias que vai rodando. Isso já produz espaçamento e intercalação entre matérias.
- **Constância acima de horas brutas:** a evidência de espaçamento dá base para isso.
- **Discursivas:** vários concursos de economista (BCB, Senado, TCU) têm prova discursiva, que se treina escrevendo e recebendo correção por critérios.

### A.4 A lógica de alocação (um economista vai gostar)

O objetivo é maximizar a nota esperada sujeito ao tempo disponível. A prioridade de cada tópico é aproximadamente:

```
prioridade = peso do tópico na prova (incidência × pontos)
           × espaço para melhorar (1 − domínio atual)
           × facilidade de ganho (tópicos novos sobem rápido; tópicos quase dominados sobem pouco)
```

O app estima isso com seus próprios dados e sugere onde a próxima hora rende mais pontos. Para um doutor em economia, o retorno marginal provavelmente está em Direito Administrativo e Constitucional, AFO, Contabilidade e Português, e não em Macro.

---

## Parte B: requisitos do app derivados da Parte A

### B.1 Modos de estudo

| Modo | O que faz | Base |
|---|---|---|
| **Aprender** | Tópico novo: resumo curto da teoria, exemplos resolvidos (no conteúdo quantitativo) e um bloco de questões daquele tópico | Exemplos resolvidos; agrupar no primeiro contato |
| **Revisar** (modo principal) | Fila diária agendada pelo FSRS, com assuntos misturados e prioridade para erros feitos com confiança | Espaçamento + testagem + intercalação + hipercorreção |
| **Simulado** | Prova completa no formato da banca, com tempo e regra de pontuação reais (inclusive "uma errada anula uma certa") | Prática no formato da prova; gestão de tempo |
| **Caderno de erros** | Montado automaticamente; cada erro vira item de revisão, com explicação | Feedback |
| **Discursiva** (fase 2) | Tema de prova anterior, cronômetro, correção por critérios feita pelo Claude | Prática no formato da prova |

### B.2 Fluxo de cada questão

1. Mostra o enunciado. Opcional: responder de memória antes de ver as alternativas (lembrar sem dica é mais forte).
2. Você marca a resposta **e a confiança** (por exemplo: chute / acho que sim / tenho certeza).
3. Feedback imediato: gabarito, explicação curta e o trecho do edital a que a questão pertence.
4. O agendador registra acerto, confiança e tempo e marca a próxima revisão.

### B.3 Painel (métricas que importam)

- Domínio por tópico do edital verticalizado (mapa de calor)
- Retenção real: acerto em revisões depois de 7 ou mais dias
- Curva de calibração (confiança × acerto) e a regra de chute recomendada para você no Cebraspe
- Ranking de prioridade (seção A.4): "próxima hora: AFO, receita pública"
- Projeção de nota por simulado ao longo do tempo
- Volume (questões por dia) aparece por último, nunca como meta principal

### B.4 Banco de questões

- Campos: banca, ano, órgão, cargo, matéria, tópico do edital, formato (C/E ou múltipla escolha), enunciado, alternativas, gabarito definitivo, status (válida/anulada), fonte (PDF e página), explicação.
- Só gabarito **definitivo** (pós-recurso); questões anuladas ficam fora ou marcadas.
- Questões geradas por IA, se houver, ficam marcadas e separadas.

### B.5 Técnica

- PWA (computador e celular), funciona offline, banco local (SQLite/IndexedDB).
- Sincronização opcional entre aparelhos (Supabase, plano gratuito).
- Agendador: FSRS (implementações abertas disponíveis em JS/TS).
- Extração: PDFs oficiais → texto → Claude estrutura em JSON → conferência por amostragem.

---

## Referências

- Agarwal, P. K., D'Antonio, L., Roediger, H. L., McDermott, K. B., & McDaniel, M. A. (2014). Classroom-based programs of retrieval practice reduce middle school and high school students' test anxiety. *Journal of Applied Research in Memory and Cognition*, 3(3).
- Brunmair, M., & Richter, T. (2019). Similarity matters: A meta-analysis of interleaved learning and its moderators. *Psychological Bulletin*, 145(11), 1029–1052.
- Butterfield, B., & Metcalfe, J. (2001). Errors committed with high confidence are hypercorrected. *JEP: Learning, Memory, and Cognition*, 27(6).
- Carpenter, S. K., Pan, S. C., & Butler, A. C. (2022). The science of effective learning with spacing and retrieval practice. *Nature Reviews Psychology*, 1, 496–511.
- Cepeda, N. J., Vul, E., Rohrer, D., Wixted, J. T., & Pashler, H. (2008). Spacing effects in learning: A temporal ridgeline of optimal retention. *Psychological Science*, 19(11).
- Dunlosky, J., Rawson, K. A., Marsh, E. J., Nathan, M. J., & Willingham, D. T. (2013). Improving students' learning with effective learning techniques. *Psychological Science in the Public Interest*, 14(1), 4–58.
- Kornell, N., & Bjork, R. A. (2008). Learning concepts and categories: Is spacing the "enemy of induction"? *Psychological Science*, 19(6).
- Metcalfe, J. (2017). Learning from errors. *Annual Review of Psychology*, 68.
- Soderstrom, N. C., & Bjork, R. A. (2015). Learning versus performance: An integrative review. *Perspectives on Psychological Science*, 10(2).
- Yang, C., Luo, L., Vadillo, M. A., Yu, R., & Shanks, D. R. (2021). Testing (quizzing) boosts classroom learning: A systematic and meta-analytic review. *Psychological Bulletin*, 147(4).
- Open Spaced Repetition: benchmark de algoritmos de repetição espaçada (FSRS vs. SM-2). https://expertium.github.io/Benchmark.html
