# Banco de questões: concursos para economista (nível superior)

Questões reais de provas objetivas de concursos com cargos de economia (economista, analista/auditor de economia, consultor legislativo de economia etc.). Cada caderno entra **inteiro**: conhecimentos gerais e específicos (Português, Raciocínio Lógico, Direito, AFO, Contabilidade, TI, Inglês, Micro, Macro...).

## Arquivos

| Arquivo | O que é |
|---|---|
| `data/questoes.db` | Banco SQLite (tabela `questoes`) |
| `data/questoes.json` | Mesmo conteúdo em JSON, para o app |
| `data/build_log.txt` | Cadernos descartados e por quê |
| `data/pareamento_fgv.txt` | Qual tabela de gabarito foi usada para cada caderno da FGV (auditoria) |
| `data/img/` | Recortes PNG das questões com fórmula ou figura (tirados do PDF original) |
| `raw/pdf/` | PDFs oficiais baixados (provas + gabaritos definitivos) |
| `scripts/` | Pipeline completo (ver "Como regenerar") |

## Números (24/11/2026)

- **11.627 questões** (11.245 válidas e 382 anuladas, mantidas e marcadas)
- **101 concursos**, 164 cadernos, de 2009 a 2026
- Cebraspe/Cespe: 6.687 certo/errado + 1.076 múltipla escolha · FGV: 3.864 múltipla escolha
- 788 questões com recorte de imagem (fórmula, figura, tabela, tirinha)
- Somente **gabaritos definitivos** (pós-recurso). Quando há gabarito preliminar e definitivo, vale o definitivo.
- **Análise fina concluída para Língua Portuguesa:** 1.710 questões analisadas (1.418 de Português; as demais eram de outras matérias nos mesmos lotes e foram classificadas na matéria certa), 347 moldes no catálogo. Mapa de incidência em `data/incidencia_lingua_portuguesa.md`.

## Campos da tabela `questoes`

`id`, `banca`, `orgao`, `concurso`, `ano`, `cargo`, `formato` (CE ou ME), `numero`, `contexto` (texto-base ou comando compartilhado), `enunciado`, `alternativas` (JSON A–E), `gabarito` (C/E ou A–E; vazio se anulada), `anulada`, `materia`, `topico`, `conf_classificacao` (alta/media/baixa), `secao_caderno`, `flags`, `justificativa_banca`, `fonte_pdf`, `fonte_url`, `pagina`, `regioes` (posição da questão no PDF), `imagens` (PNGs recortados).

Depois da passada de IA (ver abaixo), entram também: `molde` (como o tema foi cobrado), `tipo_cobranca`, `conceito_chave`, `explicacao`, `gabarito_confere` (sim/nao/incerto), `transcricao` (texto com fórmulas em LaTeX, para questões com imagem) e `classificado_por`. As respostas brutas ficam na tabela `ia_resultados`, que sobrevive à reconstrução do banco.

## Fontes

- **Cebraspe:** API pública do site (`apis.cebraspe.org.br`) para listar concursos e arquivos; PDFs do CDN oficial.
- **Cespe (arquivo antigo, 2003–2017):** `cespe.unb.br/concursos`. Como os nomes dos arquivos antigos raramente dizem a especialidade, os cadernos de economia são identificados pelo conteúdo (número de conceitos distintos de economia no caderno).
- **FGV:** páginas de concursos em `conhecimento.fgv.br`.
- Agregadores como o PCI Concursos foram usados só como referência; o `robots.txt` deles proíbe baixar PDFs.

## Conferências feitas

- Cobertura: todo caderno tem pelo menos 90% dos números de questão esperados.
- Alinhamento questão × gabarito: amostras de economia conferidas pelo conteúdo; as anuladas caem nas posições "*" do gabarito; nas 111 questões com justificativa oficial da banca, CERTO/ERRADO bate 100% com o gabarito.
- Pareamento caderno × tabela de gabarito (FGV): exige palavra distintiva em comum (isso evita, por exemplo, Economia × Biblioteconomia) e só aceita gabarito do tipo 1.

## Limitações conhecidas

- **Classificação das matérias ainda não analisadas:** por regras (cabeçalho, palavras-chave, vizinhança); 535 questões estão sem matéria. A análise fina por lotes resolve isso matéria a matéria.
- **Símbolos sem mapeamento no PDF** (fórmulas, teclas, ícones) aparecem como `�`; essas questões têm o recorte da imagem.
- **Destaques:** nas provas da FGV, sublinhado e negrito viram `<u>...</u>` e `<b>...</b>`. No Cebraspe os termos vêm entre aspas, sem marcação.
- **Gabaritos com problema na própria prova:** ficam com `gabarito_confere` = "nao" ou "incerto" e uma observação; o app deve avisar.
- **Fora:** Cesgranrio e Vunesp (os sites bloqueiam acesso automatizado), FCC (o robots.txt proíbe robôs nas provas) e PCI Concursos (o robots.txt proíbe baixar PDFs).

## Análise por lotes (sem API)

A análise fina é feita nesta sessão do Claude, em lotes de ~25 questões agrupadas por texto-base:

```bash
python3 -I scripts/lotes.py exportar --materia "Língua Portuguesa" --prefixo pt   # gera data/lotes/pt_NNN.json + INSTRUCOES.md
# (a análise grava data/lotes/pt_NNN.resultado.json)
python3 -I scripts/lotes.py importar        # valida contra a taxonomia, grava em ia_resultados e regenera MOLDES.md
python3 -I scripts/lotes.py status
python3 -I scripts/invalidar_mudados.py [--aplicar]   # depois de reconstruir o banco: análises cujo conteúdo mudou voltam à fila
python3 -I scripts/incidencia.py "Língua Portuguesa"  # mapa de incidência da matéria
```

## App (こつこつ, antes Caderno do Economista)

O app fica em `../app/` (`index.html` + `data/`) e está publicado como página privada no claude.ai, que abre no computador e no celular. O progresso fica no banco da própria página, numa área que só o dono lê, sincronizado entre aparelhos, com cópia local. Para atualizar as questões depois de novas análises:

```bash
python3 -I scripts/app_data.py      # regenera app/data (índice, conteúdo por matéria, imagens WebP)
# depois republicar app/index.html com os arquivos de app/data
```

## Passada de IA (classificação fina, padrão de cobrança, explicações, transcrição)

`scripts/ia_classificar.py` usa a API do Claude (SDK oficial, em `.venv`). Para cada questão devolve matéria > tópico fino (taxonomia em `scripts/taxonomia.json`, 251 tópicos), o molde de cobrança, o tipo de cobrança, o conceito-chave, uma explicação do gabarito e uma checagem de consistência do gabarito. Nas questões com imagem, transcreve o texto completo com as fórmulas.

```bash
export ANTHROPIC_API_KEY=...                                  # no seu terminal; nunca no código
.venv/bin/python scripts/ia_classificar.py teste --n 6         # 6 questões na hora + custo projetado
.venv/bin/python scripts/ia_classificar.py enviar              # tudo via Batches API (50% mais barato)
.venv/bin/python scripts/ia_classificar.py status
.venv/bin/python scripts/ia_classificar.py coletar
.venv/bin/python scripts/ia_classificar.py aplicar
```

Modelo padrão: `claude-opus-5-5`. Use `--modelo claude-sonnet-5-5` ou `--modelo claude-haiku-5-5` para baratear. O modo `teste` mostra a projeção de custo de cada um.

## Como regenerar

```bash
python3 -I scripts/cebraspe_select.py      # escolhe provas de economia no índice do Cebraspe
python3 -I scripts/fgv_select.py           # idem para a FGV
python3 -I scripts/download.py raw/cebraspe_downloads.json
python3 -I scripts/download.py raw/fgv_downloads.json
python3 -I scripts/cespe_antigo_index.py   # indexa o arquivo antigo do Cespe
python3 -I scripts/cespe_antigo_select.py  # baixa e escolhe os cadernos de economia pelo conteúdo
python3 -I scripts/build_db.py             # extrai, pareia com gabarito, classifica
python3 -I scripts/refine_classification.py
python3 -I scripts/render_imagens.py       # recorta as imagens das questões com fórmula/figura
.venv/bin/python scripts/ia_classificar.py aplicar   # reaplica resultados de IA já coletados
python3 -I scripts/export_json.py
```
