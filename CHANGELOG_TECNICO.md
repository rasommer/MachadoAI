# MachadoAI — Changelog Técnico

Registro técnico de alterações para contexto de desenvolvimento. Foco em
estruturas de dados, pipeline de busca, arquitetura e como reproduzir.

---

## Atualização verificada — 02/01/2027 (após ingestão de Helena)

- O corpus foi atualizado a partir dos PDFs de `Dom Casmurro`, `Quincas Borba`
  e `Memórias póstumas de Brás Cubas`, além de `Esaú e Jacó` e `Helena`:
  1.423, 1.826, 1.208, 1.494 e 625 parágrafos, respectivamente. Total: 6.576
  parágrafos, 2.616 passagens e 2.616 vetores (MiniLM multilíngue, 384 dims).
- A atualização substituiu os dados processados anteriores; eles tinham apenas
  236 parágrafos de *Memórias póstumas*. Os artefatos em `data/processed/` são
  derivados, ignorados pelo Git e precisam ser reconstruídos localmente.
- O PDF de *Esaú e Jacó* tem 121 capítulos sequenciais e 1.494 parágrafos.
  `src/works/ej.py` remove a barra separadora do título e rejeita uma sequência
  incompleta. O próprio PDF identifica a origem BibVirt/NUPILL e exige uso
  educacional e preservação do arquivo/créditos para redistribuição; a nota foi
  registrada em `data/abl_catalog.json`. A inspeção encontrou no capítulo
  XXXVII uma linha isolada `carta.` no PDF; ela não foi corrigida por suposição.
- O PDF de *Helena* identifica a Universidade da Amazônia/NEAD e
  `www.nead.unama.br`; os metadados registram criação em 2001 a partir de
  Microsoft Word/Acrobat PDFWriter, sem licença explícita de redistribuição. A
  nota foi registrada no catálogo. `src/works/hel.py` filtra números de página
  antes de agrupar linhas, não infere títulos ausentes a partir do começo do
  texto e exige os 28 capítulos com texto; a extração produziu 625 parágrafos.
  Erros aparentes da transcrição, como `comtemplou` e `melancolimaente` na
  última página, foram preservados para não alterar a fonte sem colação.
- A ingestão aceita somente PDF; o parser EPUB foi removido. O gabarito tem 134
  perguntas rotuladas: 35 de *Dom Casmurro*, 29 de *Quincas Borba*, 20 de
  *Memórias póstumas*, 30 de *Esaú e Jacó* e 20 de *Helena*.
  `src/check_labels.py` não apontou capítulos suspeitos; a suíte completa
  passou com 95 testes.
- A palavra-chave da pergunta sobre quem percebe a troca de olhares foi
  corrigida para “Dona Tonica”, forma presente nos capítulos 36 e 37 de
  *Quincas Borba*.
- `src/evaluate.py` passa a obra da pergunta para `search`; `--work` restringe
  tanto o conjunto de perguntas quanto os resultados recuperados. As métricas
  abaixo foram recalculadas com essa filtragem.

## 1. Arquivos modificados e criados

| Arquivo | Status | Alteração técnica |
|---|---|---|
| `src/search.py` | Modificado | Variantes H (vetor), I (híbrida RRF), J (híbrida score), K (ampla/relaxada) e L (radicais/frases + vetor). L combina busca lexical com stemming e frases exatas com embeddings; passou a padrão após melhorar métricas nas duas obras. |
| `src/embeddings.py` | Modificado | Índice vetorial com `sqlite-vec` + `fastembed`; inclui o nome da obra no texto vetorizado para distinguir livros no corpus conjunto. |
| `src/llm.py` | Novo | Provedor de LLM configurável por env. `LLMConfig.from_env` (vars `MACHADO_LLM_*`), `load_dotenv` (não sobrescreve env), `LLMProvider` base, `StubProvider`, `OpenAICompatibleProvider`, `OllamaProvider`, registry `PROVIDERS`, `get_llm`. Apenas stdlib (`urllib`). |
| `src/rag.py` | Modificado | `SUMMARY_SYSTEM_PROMPT`, `build_messages(question, rows, system_prompt=)`, `answer(..., summarize=False)`: modo amplo busca `limit >= 10` e usa prompt de síntese. |
| `src/chat.py` | Modificado | Flag `--summarize`; detecção automática de perguntas amplas via `is_broad_question`; repl mostra modo de resumo. |
| `src/summarize.py` | Novo | `is_broad_question(question)`: marcadores (`ao longo`, `de que maneira`, `qual é a relação`, etc.) e tamanho > 80 chars. |
| `src/ingest_local.py` | Modificado | Ingestão somente de PDF por obra. Exige código/título, substitui os parágrafos daquela obra e pode recriar banco e embeddings. |
| `src/works/ej.py` | Novo | Extrator específico para *Esaú e Jacó*: reaproveita o extrator genérico, limpa a barra inicial dos títulos e exige capítulos 1–121 completos e em ordem. |
| `src/works/hel.py` | Novo | Extrator específico para *Helena*: filtra números de página antes de agrupar linhas, não trata o início do texto como título e exige capítulos 1–28 completos com texto. |
| `src/extract_epub.py` | Removido | O parser EPUB foi retirado; a ingestão atual é PDF-only. |
| `src/textnorm.py` | Inalterado | Reutilizado: `normalize`, `build_match_query` (OR entre termos), `build_stem_query`, `stem_text`. |
| `src/db.py` | Modificado | Monta passagens sem cruzar fronteiras de obra e indexa o nome da obra junto ao título do capítulo no FTS5. |
| `src/evaluate.py` | Modificado | Avalia pares obra/capítulo, passa a obra da pergunta para a busca, permite filtrar `--work` e usa saída compatível com console Windows em `--detail`. |
| `src/check_labels.py` | Modificado | Confere gabaritos por obra para evitar colisões de número de capítulo no corpus conjunto. |
| `eval/questions.json` | Modificado | 134 perguntas rotuladas: 35 de Dom Casmurro, 29 de Quincas Borba, 20 de Memórias póstumas, 30 de Esaú e Jacó e 20 de Helena; palavras-chave e capítulos conferidos no texto. |
| `data/abl_catalog.json` | Modificado | Catálogo bibliográfico da ABL com 32 obras; quatro entradas `blocked` e cinco obras do corpus marcadas como `ingested`, com caminhos, proveniência disponível, observações de redistribuição e contagens. |
| `README.md` | Modificado | Documenta o corpus de cinco obras, os totais atuais, o extrator de Helena e o comando de avaliação por obra. |
| `requirements.txt` | Modificado | Convertido UTF-16 LE → UTF-8; adicionado `sqlite-vec==0.1.9`, `fastembed==0.10.0`. |
| `.env.example` | Novo | Variáveis `MACHADO_LLM_PROVIDER=stub`, exemplos comentados openai/ollama. |
| `test/test_llm.py` | Novo | 6 testes: config env, provedor inválido, stub citações, `build_messages`, `cited_ids`, pipeline com stub. |
| `test/test_hybrid.py` | Modificado | Também cobre o limite por capítulo quando duas obras têm o mesmo número de capítulo. |
| `test/test_ingest_local.py` | Modificado | Testa ingestão PDF, preservação de outras obras na reingestão e rejeição de EPUB. |
| `test/test_helena_extractor.py` | Novo | Confere preservação do início do corpo, remoção de números de página e rejeição de sequência incompleta. |
| `test/test_evaluate.py` | Modificado | Valida filtro de busca por obra (incluindo a padrão), rótulos obra/capítulo e que `--detail J` funciona com codificação CP1252. |
| `test/test_work_extractors.py` | Modificado | Também cobre o registro dos extratores de EJ e Helena, a limpeza da barra nos títulos e a rejeição de sequência incompleta. |
| `test/test_chapters.py` | Modificado | A asserção dos 148 capítulos filtra Dom Casmurro no corpus com múltiplas obras. |
| `test/test_summarize.py` | Novo | Testes de `is_broad_question` e `answer(summarize=True)` com stub. |
| `CHANGELOG.md` | Novo | Changelog funcional (usuário final). |
| `CHANGELOG_TECNICO.md` | Novo | Este arquivo (contexto técnico). |
| `data/abl_manifest.json` | Removido | O manifesto continha URLs fictícias; a aquisição dos PDFs é manual. |

---

## 2. Estruturas de dados

### Banco SQLite único (`data/processed/machado.db`)

Tabelas:
- `paragraphs(id TEXT PK, work, chapter, chapter_title, position, original_text, normalized_text)`
- `paragraphs_fts(id UNINDEXED, normalized_text)` FTS5 `unicode61 remove_diacritics 2`
- `passages(id TEXT PK, work, chapter, chapter_title, first_position, last_position, paragraph_ids JSON, text)`
- `passages_fts(id UNINDEXED, title, body)` FTS5
- `passages_stem_fts(id UNINDEXED, title, body)` FTS5 (radicais)
- `passages_vec(id TEXT PK, embedding FLOAT[dim] distance_metric=cosine)` sqlite-vec
- `embeddings_meta(id INTEGER PK CHECK(id=1), model, dim, count)`

Formato de ID de passagem: `{work-id}-{capítulo}-p{posição}` ou `{work-id}-{capítulo}-p{início}..p{fim}`.

### Índice vetorial
- Modelo padrão: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dims)
- Cache: `data/processed/embed_cache`
- Texto embarcado: `work + "\n" + chapter_title + "\n" + text`
- Métrica: cosseno (`distance` = distância de cosseno; `score = 1 - distance`)

---

## 3. Pipeline de busca

### Variantes
| Código | Tipo | Descrição |
|---|---|---|
| A | Lexical | Parágrafos (baseline, `paragraphs_fts`) |
| B | Lexical | Passagens sem título (`title_weight=None`) |
| C | Lexical | Passagens + obra e título do capítulo (`title_weight=3.0`) |
| D | Lexical | + radicais (stemming português) |
| E | Lexical | + frases exatas (2-3 palavras) |
| F | Lexical | C + máx. 2 passagens/capítulo |
| G | Lexical | E + máx. 2 passagens/capítulo |
| H | Vetor | Embeddings apenas (sqlite-vec KNN) |
| I | Híbrida | BM25 + vetor, fusão RRF `k=60` |
| J | Híbrida | BM25 + vetor, fusão por score normalizado (pesos 2:1) |
| K | Ampla | BM25 relaxado (todas as palavras, OR) + vetor, candidatos 50, score 1:1 |
| L | Híbrida | BM25 com stemming/frases exatas + vetor, score normalizado (pesos 2:1) |

### Fusão híbrida
- **RRF (I)**: `score = Σ 1/(k + rank)` sobre as duas listas (BM25 + vetor), `k=60`, candidatos = `max(limit, 10)` por lado.
- **Score normalizado (J/K/L)**: min-max dos scores de cada lista para `[0,1]`, soma ponderada (`w_bm25`, `w_vector`). BM25 usa `-score` (menor é melhor).

### Relaxamento (K)
- `build_relaxed_match_query`: inclui stopwords e palavras curtas (`len > 0`), unidas por OR — maximiza recall/falsos positivos.
- `candidates=50` para não truncar marginais.

---

## 4. Configuração

Variáveis de ambiente (carregadas de `.env` sem sobrescrever):

| Variável | Padrão | Descrição |
|---|---|---|
| `MACHADO_LLM_PROVIDER` | `stub` | `stub` \| `openai` \| `ollama` |
| `MACHADO_LLM_MODEL` | `gpt-4o-mini` / `llama3.2` | Modelo do provedor |
| `MACHADO_LLM_API_KEY` | — | Chave API |
| `MACHADO_LLM_BASE_URL` | `https://api.openai.com/v1` / `http://localhost:11434` | Base URL |
| `MACHADO_LLM_TEMPERATURE` | `0.3` | |
| `MACHADO_LLM_MAX_TOKENS` | `1000` | |
| `MACHADO_LLM_TIMEOUT` | `60` | segundos |
| `MACHADO_EMBED_MODEL` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | |
| `MACHADO_EMBED_CACHE` | `data/processed/embed_cache` | |

Padrão de busca: `DEFAULT_VARIANT="L"` (radicais/frases + vetor); as variantes híbridas exigem o índice vetorial.

---

## 5. Resultados de avaliação por obra

### Dom Casmurro (35 perguntas)

| Variante | Hit@5 | Hit@10 | MRR | Recall@10 |
|---|---|---|---|---|
| A parágrafos (baseline) | 0.69 | 0.80 | 0.48 | 0.44 |
| B passagens (sem título) | 0.74 | 0.83 | 0.58 | 0.47 |
| C + obra/título | 0.74 | 0.74 | 0.61 | 0.37 |
| D + radicais | 0.77 | 0.80 | 0.64 | 0.40 |
| E + frases exatas | 0.80 | 0.83 | 0.69 | 0.44 |
| F C + máx. 2/cap | 0.74 | 0.77 | 0.61 | 0.40 |
| G E + máx. 2/cap | 0.80 | 0.83 | 0.69 | 0.48 |
| H vetor (embeddings) | 0.74 | 0.77 | 0.53 | 0.46 |
| I híbrida (RRF) | 0.83 | 0.94 | 0.58 | 0.55 |
| J híbrida (score) | 0.86 | 0.91 | 0.66 | 0.54 |
| K busca ampla (ruído) | 0.77 | 0.94 | 0.55 | 0.55 |
| L híbrida (radicais + frases + vetor) | 0.91 | 0.94 | 0.71 | 0.58 |

### Quincas Borba (29 perguntas conferidas no texto)

| Variante | Hit@5 | Hit@10 | MRR | Recall@10 |
|---|---|---|---|---|
| A parágrafos (baseline) | 0.45 | 0.55 | 0.29 | 0.47 |
| B passagens (sem título) | 0.48 | 0.59 | 0.37 | 0.52 |
| C + obra/título | 0.48 | 0.59 | 0.36 | 0.52 |
| D + radicais | 0.55 | 0.66 | 0.40 | 0.56 |
| E + frases exatas | 0.55 | 0.66 | 0.44 | 0.56 |
| F C + máx. 2/cap | 0.48 | 0.59 | 0.36 | 0.52 |
| G E + máx. 2/cap | 0.55 | 0.66 | 0.44 | 0.56 |
| H vetor (embeddings) | 0.45 | 0.45 | 0.33 | 0.40 |
| I híbrida (RRF) | 0.55 | 0.62 | 0.36 | 0.56 |
| J híbrida (score) | 0.62 | 0.62 | 0.41 | 0.54 |
| K busca ampla (ruído) | 0.48 | 0.62 | 0.37 | 0.52 |
| L híbrida (radicais + frases + vetor) | 0.59 | 0.62 | 0.51 | 0.57 |

- Os 29 gabaritos de Quincas Borba têm capítulos existentes e todos os capítulos rotulados contêm ao menos uma palavra-chave de conferência.

### Memórias póstumas de Brás Cubas (20 perguntas)

| Variante | Hit@5 | Hit@10 | MRR | Recall@10 |
|---|---|---|---|---|
| A parágrafos (baseline) | 0.30 | 0.60 | 0.17 | 0.60 |
| B passagens (sem título) | 0.55 | 0.65 | 0.27 | 0.65 |
| C + obra/título | 0.80 | 0.85 | 0.61 | 0.82 |
| D + radicais | 0.80 | 0.85 | 0.55 | 0.82 |
| E + frases exatas | 0.70 | 0.85 | 0.53 | 0.82 |
| F C + máx. 2/cap | 0.80 | 0.90 | 0.62 | 0.88 |
| G E + máx. 2/cap | 0.70 | 0.85 | 0.53 | 0.82 |
| H vetor (embeddings) | 0.50 | 0.50 | 0.37 | 0.47 |
| I híbrida (RRF) | 0.80 | 0.90 | 0.63 | 0.88 |
| J híbrida (score) | 0.85 | 0.90 | 0.64 | 0.88 |
| K busca ampla (ruído) | 0.75 | 0.90 | 0.60 | 0.88 |
| L híbrida (radicais + frases + vetor) | 0.75 | 0.85 | 0.56 | 0.82 |

- A amostra de *Memórias póstumas* foi ampliada de 10 para 20 perguntas; as
  métricas continuam sendo uma linha de base inicial, não uma avaliação
  conclusiva.
- A amostra de *Esaú e Jacó* foi ampliada de 17 para 30 perguntas e ainda é
  uma linha de base inicial.

### Esaú e Jacó (30 perguntas)

| Variante | Hit@5 | Hit@10 | MRR | Recall@10 |
|---|---|---|---|---|
| A parágrafos (baseline) | 0.73 | 0.80 | 0.55 | 0.80 |
| B passagens (sem título) | 0.73 | 0.77 | 0.59 | 0.77 |
| C + obra/título | 0.70 | 0.80 | 0.63 | 0.80 |
| D + radicais | 0.73 | 0.80 | 0.66 | 0.80 |
| E + frases exatas | 0.77 | 0.83 | 0.62 | 0.83 |
| F C + máx. 2/cap | 0.70 | 0.80 | 0.63 | 0.80 |
| G E + máx. 2/cap | 0.77 | 0.83 | 0.62 | 0.83 |
| H vetor (embeddings) | 0.53 | 0.67 | 0.44 | 0.67 |
| I híbrida (RRF) | 0.77 | 0.80 | 0.59 | 0.80 |
| J híbrida (score) | 0.73 | 0.80 | 0.62 | 0.80 |
| K busca ampla (ruído) | 0.70 | 0.73 | 0.60 | 0.73 |
| L híbrida (radicais + frases + vetor) | 0.77 | 0.83 | 0.66 | 0.83 |

### Helena (20 perguntas)

| Variante | Hit@5 | Hit@10 | MRR | Recall@10 |
|---|---|---|---|---|
| A parágrafos (baseline) | 0.75 | 0.90 | 0.55 | 0.90 |
| B passagens (sem título) | 0.95 | 1.00 | 0.73 | 1.00 |
| C + título do capítulo | 0.85 | 0.90 | 0.67 | 0.90 |
| D + radicais (stemming) | 0.90 | 0.90 | 0.70 | 0.90 |
| E + frases exatas | 0.95 | 0.95 | 0.62 | 0.95 |
| F C + máx. 2 por capítulo | 0.85 | 0.90 | 0.67 | 0.90 |
| G E + máx. 2 por capítulo | 0.95 | 0.95 | 0.62 | 0.95 |
| H vetor (embeddings) | 0.70 | 0.85 | 0.49 | 0.85 |
| I híbrida (RRF) | 0.80 | 0.95 | 0.65 | 0.95 |
| J híbrida (score) | 0.95 | 0.95 | 0.71 | 0.95 |
| K busca ampla (ruído) | 0.90 | 1.00 | 0.70 | 1.00 |
| L híbrida (radicais + frases + vetor) | 0.85 | 0.95 | 0.72 | 0.95 |

- `src/check_labels.py`: zero capítulos suspeitos; `pytest`: 95 testes passando.

---

## 6. Como reproduzir

```powershell
# 1. (Re)construir banco SQLite
& ".venv\Scripts\python.exe" src/db.py

# 2. Criar índice vetorial (baixa o modelo na primeira vez)
& ".venv\Scripts\python.exe" src/embeddings.py

# 3. Avaliar variantes
& ".venv\Scripts\python.exe" src/evaluate.py
& ".venv\Scripts\python.exe" src/evaluate.py --work "Quincas Borba"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Esaú e Jacó"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Helena"

# 4. Chat com provedor stub
$env:MACHADO_LLM_PROVIDER='stub'
& ".venv\Scripts\python.exe" src/chat.py "pergunta"
& ".venv\Scripts\python.exe" src/chat.py --summarize "pergunta ampla"

# 5. Ingerir somente um PDF local (código único para cada obra)
& ".venv\Scripts\python.exe" src/ingest_local.py "data\raw\QB\Quincas Borba.pdf" --work-id QB --title "Quincas Borba" --rebuild-embeddings
```

## 7. Estado do projeto e próximos passos

### Histórico — 28/12/2026 (antes da ingestão de Memórias póstumas)

- Branch ativa: `main`.
- 67 testes automatizados passam.
- Naquele momento, a implementação estava pronta para Dom Casmurro e Quincas
  Borba, com ingestão de PDF/EPUB, separação por obra, busca textual/vetorial,
  chat, provedores de LLM e validação de citações.
- Foram executadas as avaliações individuais das duas obras:
  - Dom Casmurro: variante L com Hit@10 `0.91`, MRR `0.67` e Recall@10 `0.52`.
  - Quincas Borba: 29 perguntas rotuladas; variante L com Hit@10 `0.66`,
    MRR `0.49` e Recall@10 `0.56`.
- Foram adicionadas 9 perguntas curtas e variadas de Quincas Borba; as 29
  perguntas agora cobrem mais eventos do livro. A métrica caiu em relação ao
  conjunto antigo de 20 porque o conjunto foi ampliado com consultas que as
  variantes atuais ainda não recuperam bem; use estes resultados como nova
  linha de base, não como comparação direta com a avaliação anterior.
- A variante L combina BM25 com stemming/frases exatas e busca vetorial. Em
  comparação com J na avaliação atual, elevou Hit@10 de Dom Casmurro de `0.89`
  para `0.91` e o MRR de Quincas Borba de `0.40` para `0.49`; tornou-se a busca
  padrão no backend e na interface. A máxima de Barbacena foi marcada nos
  capítulos 195, 198 e 199, onde aparece no texto.
- Os 16 capítulos suspeitos encontrados inicialmente no gabarito foram
  revisados. Foram removidos rótulos sem relação direta (DC-119, DC-123 e
  DC-134 em perguntas curtas), ampliadas palavras-chave de contexto e adicionado
  um teste automático de coerência. `src/check_labels.py` terminou com
  0 capítulos suspeitos.

### Diagnóstico — consultas de Quincas Borba — 28/12/2026

- Investigadas as perguntas sobre a saída para a paixão de Rubião (cap. 80), a
  circular aberta por Sofia (105), a internação de Rubião (185) e quem o acolhe
  em Barbacena (199). Os capítulos e passagens correspondentes existem no
  corpus; não foi identificada falha de ingestão.
- Com a formulação original, variante L e filtro de obra, os capítulos-alvo
  aparecem nos rankings completos, mas fora do top 10: posições 89, 16, 32 e
  36, respectivamente. Ampliar a busca de candidatos até 100 não resolveu.
- Consultas reformuladas com vocabulário presente nos trechos recuperaram os
  alvos no top 10: “casar para fugir de Sofia” (80), “circular” (105),
  “recolhido a uma casa de saúde” (185) e “comadre ... agasalhou” (199).
- Diagnóstico: lacuna de correspondência semântica/vocabular entre a pergunta e
  o texto, não rótulos incorretos. Os rótulos foram mantidos. Não foi adotada
  expansão manual baseada nos termos do gabarito, pois isso contaminaria a
  avaliação e não provaria uma melhoria geral.

### Estado atual — 02/01/2027, após ingestão de Helena

- O corpus contém cinco obras, 6.576 parágrafos, 2.616 passagens e 2.616
  vetores. IDs vetoriais e passagens estão em correspondência exata.
- O gabarito tem 134 perguntas: 35 de Dom Casmurro, 29 de Quincas Borba, 20 de
  *Memórias póstumas*, 30 de *Esaú e Jacó* e 20 de *Helena*.
  `src/evaluate.py` restringe a recuperação à obra da pergunta e `--work`
  filtra o grupo avaliado.
- Variante L (Hit@10/MRR): Dom Casmurro `0.94`/`0.71`; Quincas Borba
  `0.66`/`0.51`; *Memórias póstumas* `0.85`/`0.56`; *Esaú e Jacó*
  `0.83`/`0.66`; *Helena* `0.95`/`0.72`. As amostras de *Memórias póstumas*,
  *Esaú e Jacó* e *Helena* ainda são linhas de base, não conclusões comparativas.
- `src/check_labels.py` apontou zero capítulos suspeitos; a suíte completa
  passou com 95 testes.

### Próximas etapas

Concluídos: revisão dos capítulos suspeitos, ampliação do conjunto de avaliação
de Quincas Borba para 29 perguntas, de *Memórias póstumas* de 10 para 20, de
*Esaú e Jacó* de 17 para 30, ingestão dos cinco PDFs, reconstrução dos índices
e isolamento da busca por obra na avaliação; *Helena* tem 20 perguntas iniciais.

1. Projetar e avaliar expansão de consulta usando apenas a pergunta, sem
   alimentar a recuperação com palavras do gabarito.
2. Revisar e ampliar gradualmente os conjuntos de *Memórias póstumas* (20) e
   *Esaú e Jacó* (30), ainda considerados linhas de base.
3. Para novas obras, localizar PDFs completos e utilizáveis e adaptar
   extratores específicos em `src/works/` quando necessário.
4. Reexecutar `pytest`, `src/check_labels.py` e a avaliação após mudanças de
   busca ou expansão do corpus.

## Atualização do fluxo de fontes

A bibliografia da ABL serve como catálogo, não como origem de URLs de download.
Os arquivos de origem ficam separados por código da obra. Confirme a licença
ou autorização da edição antes de adicioná-los ao Git; o domínio público da
obra não garante, por si só, a redistribuição daquela edição digital. A
impressão da bibliografia fica em `data/references/`. A busca e as citações
carregam o título da obra para distinguir fontes com capítulos de mesmo número.

## Filtro por obra no chat

O chat agora carrega as obras disponíveis por `GET /works` e permite filtrar a
recuperação por obra; `POST /chat` recebe o campo opcional `work`. O filtro
também está disponível nas variantes lexicais, vetoriais e híbridas, sem alterar
a busca padrão quando nenhuma obra é selecionada. O servidor local escuta em
`127.0.0.1` e limita o CORS às origens locais do Vite. O RAG valida as citações
contra os IDs recuperados; se o modelo citar um ID ausente, a API rejeita a
resposta e sinaliza o erro, em vez de apresentar a citação como fonte.
