# MachadoAI — Changelog

Todas as mudanças desta sessão (Fase 1 concluída + Fase 3 parcial).

## Atualização — 02/01/2027: Helena

- Ingerida a edição de *Helena* identificada na capa como Universidade da
  Amazônia/NEAD: 28 capítulos e 625 parágrafos. O extrator específico preserva
  o começo do texto dos capítulos e remove números de página do rodapé.
- O corpus local foi reconstruído com cinco obras: 6.576 parágrafos, 2.616
  passagens e 2.616 vetores.
- Foram adicionadas 20 perguntas avaliativas; o gabarito agora tem 134 rótulos.
  Na amostra inicial de *Helena*, a variante L alcançou Hit@10 de 0,95 e MRR
  de 0,72. A licença da edição não está explícita no PDF; confirmar antes de
  redistribuir.
- A validação encontrou zero capítulos suspeitos e os 95 testes passaram.

## Atualização — 02/01/2027: Esaú e Jacó

- Adicionada *Esaú e Jacó* ao corpus com extrator específico que limpa os
  títulos dos capítulos e valida a sequência completa de 121 capítulos.
- O corpus local foi reconstruído: 5.951 parágrafos, 2.289 passagens e vetores.
- Foram acrescentadas 13 perguntas para *Esaú e Jacó*, que agora tem 30, e dez
  para *Memórias Póstumas*, que agora tem 20. A variante L alcançou Hit@10/MRR
  de 0,83/0,66 em EJ e 0,85/0,56 em MPBC.
- O gabarito completo tem 114 perguntas rotuladas; a validação encontrou zero
  capítulos suspeitos e os 92 testes automatizados passaram.

## Fase 1 — Busca vetorial + híbrida + provedor LLM configurável

### Novos arquivos
- `src/llm.py` — Provedor de LLM aberto por configuração. `LLMConfig.from_env` lê `MACHADO_LLM_*` (provider, model, api_key, base_url, temperature, max_tokens, timeout); `load_dotenv` simples que não sobrescreve env existente; `LLMProvider` base; `StubProvider` (ecoava IDs `[DC-...]` do contexto); `OpenAICompatibleProvider` (defaults `https://api.openai.com/v1`, `gpt-4o-mini`, POST `/chat/completions`); `OllamaProvider` (defaults `http://localhost:11434/api/chat`, `llama3.2`); registry `PROVIDERS`; `get_llm(provider=None, config=None)`. Só stdlib (`urllib`).
- `src/embeddings.py` — Índice vetorial com `sqlite-vec` + `fastembed`. Modelo padrão `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dims), cache em `data/processed/embed_cache`. `build_index` recria `passages_vec USING vec0(id TEXT PRIMARY KEY, embedding FLOAT[dim] distance_metric=cosine)`, grava `embeddings_meta(id, model, dim, count)`. `vector_search` retorna `{id, chapter, chapter_title, text, distance, score=1-distance}`. CLI: `python src/embeddings.py [--model NOME] [--db PATH]`.
- `src/summarize.py` — Detecção de perguntas amplas/temáticas (`is_broad_question`) por marcadores (`ao longo`, `de que maneira`, `qual é a relação`, etc.) e tamanho > 80 chars.
- `src/ingest_local.py` — Ingestão de um PDF local por obra; extrai capítulos/parágrafos, atualiza `paragraphs.json` sem duplicar a mesma obra e pode recriar banco e embeddings.
- `data/abl_catalog.json` — Catálogo com 32 obras da bibliografia da ABL (título, ano e endereço da própria bibliografia, não dos textos integrais).
- `.env.example` — Exemplo de configuração com `MACHADO_LLM_PROVIDER=stub`.
- `test/test_llm.py` — 6 testes (config env, provedor inválido, stub citações, `build_messages`, `cited_ids`, pipeline com stub).
- `test/test_hybrid.py` — Testes unitários de `rrf_fuse`, `score_fuse`, `VariantUnavailable` sem índice, e integração H/I/J com índice presente.
- `test/test_summarize.py` — Testes de `is_broad_question` e `answer(summarize=True)` com stub.

### Arquivos modificados
- `src/search.py` — Variantes A–G preservadas. Adicionadas:
  - `H` (vetor/embeddings apenas)
  - `I` (híbrida BM25 + vetor, fusão RRF, `k=60`)
  - `J` (híbrida BM25 + vetor, fusão por score normalizado, pesos 2:1)
  - `K` (busca ampla/relaxada: todas as palavras com OR, candidatos 50, fusão score 1:1 — mais falsos positivos/ruído)
  - `build_relaxed_match_query` (inclui stopwords/palavras curtas)
  - `score_fuse` (min-max normalização dos scores de cada lado antes de somar com pesos)
  - Candidatos de hybrid = `max(limit, 10)` para não penalizar `limit < 10`
- `src/rag.py` — `SUMMARY_SYSTEM_PROMPT`; `build_messages(question, rows, system_prompt=…)`; `answer(..., summarize=False)`: quando `summarize=True` usa `limit >= 10` e prompt de síntese.
- `src/chat.py` — Novo flag `--summarize`; detecção automática de perguntas amplas via `is_broad_question`; repl mostra modo de resumo.
- `src/textnorm.py` — inalterado (reutilizado).
- `eval/questions.json` — Gabarito corrigido: Q1 (+capítulos 33, 50, 118 com "ressaca"), Q18 (+capítulo 111 "nasceu Ezequiel"). Acrescentadas 15 perguntas curtas do usuário (total 35).
- `requirements.txt` — Convertido UTF-16 → UTF-8; adicionado `sqlite-vec==0.1.9`, `fastembed==0.10.0`.

### Dados gerados (não versionados por `.gitignore`)
- `data/processed/machado.db` (rebuild: 1425 parágrafos, 529 passagens)
- `data/processed/embed_cache/` (modelo fastembed baixado)
- `data/processed/machado.db` contém tabela `passages_vec` + `embeddings_meta`

### Avaliação (35 perguntas)

| variante | Hit@5 | Hit@10 | MRR | Recall@10 |
|---|---|---|---|---|
| A parágrafos (baseline) | 0.63 | 0.71 | 0.51 | 0.42 |
| B passagens (sem título) | 0.74 | 0.80 | 0.56 | 0.45 |
| C + título (padrão) | 0.80 | 0.83 | 0.66 | 0.44 |
| D + radicais | 0.86 | 0.89 | 0.67 | 0.45 |
| E + frases exatas | 0.86 | 0.89 | 0.72 | 0.47 |
| F C + máx. 2/cap | 0.80 | 0.83 | 0.66 | 0.46 |
| G E + máx. 2/cap | 0.86 | 0.89 | 0.72 | 0.51 |
| H vetor (embeddings) | 0.74 | 0.86 | 0.59 | 0.50 |
| I híbrida (BM25 + vetor, RRF) | 0.83 | 0.97 | 0.64 | 0.55 |
| J híbrida (BM25 + vetor, score) | 0.86 | 0.97 | 0.72 | 0.57 |
| K busca ampla (relaxada/ruído) | 0.77 | 0.94 | 0.59 | 0.56 |

- `pytest` 29/29 passando.

## Decisões de arquitetura mantidas
- Banco único SQLite (`data/processed/machado.db`), FTS5 + sqlite-vec (sem banco vetorial dedicado).
- Modelo de embeddings fixo por índice; trocar exige reindexar (`python src/embeddings.py`).
- Pipeline fixa: busca → contexto → LLM, sem tool calling.
- Provedor de chat totalmente aberto por env/`.env` (stub/openai/ollama).
- Dependências novas: apenas `sqlite-vec` e `fastembed` (stdlib para LLM).

## Fase 3 completa
- Gabarito corrigido e 15 perguntas curtas do usuário adicionadas (`eval/questions.json`, 35 totais).
- Resumos para perguntas amplas (`src/summarize.py`, `rag.answer(summarize=…)`, `chat.py --summarize` + auto-detecção).
- Ingestão local de PDFs individuais em `data/raw/<work-id>/`; a lista bibliográfica não contém URLs de download. Os PDFs podem ser versionados no GitHub, enquanto os arquivos derivados continuam ignorados.

## Mudança no fluxo de aquisição

A bibliografia da ABL é usada apenas como lista de obras. Os livros são baixados
manualmente como PDFs individuais e adicionados a `data/raw/<work-id>/`; não há manifesto
de URLs de texto completo.
