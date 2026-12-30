# MachadoAI — Changelog Técnico

Registro técnico de alterações para contexto de desenvolvimento. Foco em
estruturas de dados, pipeline de busca, arquitetura e como reproduzir.

---

## 1. Arquivos modificados e criados

| Arquivo | Status | Alteração técnica |
|---|---|---|
| `src/search.py` | Modificado | Variantes H (vetor), I (híbrida RRF), J (híbrida score), K (ampla/relaxada) e L (radicais/frases + vetor). L combina busca lexical com stemming e frases exatas com embeddings; passou a padrão após melhorar métricas nas duas obras. |
| `src/embeddings.py` | Modificado | Índice vetorial com `sqlite-vec` + `fastembed`; inclui o nome da obra no texto vetorizado para distinguir livros no corpus conjunto. |
| `src/llm.py` | Novo | Provedor de LLM configurável por env. `LLMConfig.from_env` (vars `MACHADO_LLM_*`), `load_dotenv` (não sobrescreve env), `LLMProvider` base, `StubProvider`, `OpenAICompatibleProvider`, `OllamaProvider`, registry `PROVIDERS`, `get_llm`. Apenas stdlib (`urllib`). |
| `src/rag.py` | Modificado | `SUMMARY_SYSTEM_PROMPT`, `build_messages(question, rows, system_prompt=)`, `answer(..., summarize=False)`: modo amplo busca `limit >= 10` e usa prompt de síntese. |
| `src/chat.py` | Modificado | Flag `--summarize`; detecção automática de perguntas amplas via `is_broad_question`; repl mostra modo de resumo. |
| `src/summarize.py` | Novo | `is_broad_question(question)`: marcadores (`ao longo`, `de que maneira`, `qual é a relação`, etc.) e tamanho > 80 chars. |
| `src/ingest_local.py` | Modificado | Ingestão de PDF e EPUB por obra. Seleciona o extrator pelo formato, exige código/título, substitui os parágrafos daquela obra e pode recriar banco e embeddings. |
| `src/extract_epub.py` | Novo | Lê XHTML na ordem do spine do EPUB, reconhece cabeçalhos `CAPÍTULO ...` e reaproveita a montagem de parágrafos existente. |
| `src/textnorm.py` | Inalterado | Reutilizado: `normalize`, `build_match_query` (OR entre termos), `build_stem_query`, `stem_text`. |
| `src/db.py` | Modificado | Monta passagens sem cruzar fronteiras de obra e indexa o nome da obra junto ao título do capítulo no FTS5. |
| `src/evaluate.py` | Modificado | Avalia pares obra/capítulo (campo `work`, padrão Dom Casmurro), permite filtrar `--work` e usa saída compatível com console Windows em `--detail`. |
| `src/check_labels.py` | Modificado | Confere gabaritos por obra para evitar colisões de número de capítulo no corpus conjunto. |
| `eval/questions.json` | Modificado | Gabarito de Dom Casmurro revisado; 29 perguntas sobre Quincas Borba, com obra e capítulos conferidos no texto, incluindo 9 consultas curtas adicionadas na atualização de 28/12/2026. |
| `data/abl_catalog.json` | Novo | Catálogo bibliográfico da ABL com 32 obras (título e ano), sem URLs de download. |
| `requirements.txt` | Modificado | Convertido UTF-16 LE → UTF-8; adicionado `sqlite-vec==0.1.9`, `fastembed==0.10.0`. |
| `.env.example` | Novo | Variáveis `MACHADO_LLM_PROVIDER=stub`, exemplos comentados openai/ollama. |
| `test/test_llm.py` | Novo | 6 testes: config env, provedor inválido, stub citações, `build_messages`, `cited_ids`, pipeline com stub. |
| `test/test_hybrid.py` | Modificado | Também cobre o limite por capítulo quando duas obras têm o mesmo número de capítulo. |
| `test/test_ingest_local.py` | Modificado | Testa extração EPUB, preservação de outras obras na reingestão e separação de passagens por obra. |
| `test/test_evaluate.py` | Modificado | Valida filtro por obra, rótulos obra/capítulo e que `--detail J` funciona com codificação CP1252. |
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
| A parágrafos (baseline) | 0.63 | 0.74 | 0.47 | 0.42 |
| B passagens (sem título) | 0.71 | 0.77 | 0.54 | 0.44 |
| C + obra/título | 0.71 | 0.77 | 0.61 | 0.37 |
| D + radicais | 0.77 | 0.80 | 0.64 | 0.38 |
| E + frases exatas | 0.80 | 0.83 | 0.66 | 0.43 |
| F C + máx. 2/cap | 0.71 | 0.77 | 0.61 | 0.39 |
| G E + máx. 2/cap | 0.80 | 0.83 | 0.66 | 0.46 |
| H vetor (embeddings) | 0.49 | 0.63 | 0.37 | 0.38 |
| I híbrida (RRF) | 0.77 | 0.89 | 0.62 | 0.49 |
| J híbrida (score) | 0.80 | 0.89 | 0.65 | 0.49 |
| K busca ampla (ruído) | 0.69 | 0.83 | 0.57 | 0.46 |
| L híbrida (radicais + frases + vetor) | 0.83 | 0.91 | 0.67 | 0.52 |

- Avaliação executada com ambas as obras no índice; as métricas abaixo filtram por obra e comparam pares obra + capítulo.

### Quincas Borba (29 perguntas conferidas no texto)

| Variante | Hit@5 | Hit@10 | MRR | Recall@10 |
|---|---|---|---|---|
| A parágrafos (baseline) | 0.38 | 0.52 | 0.29 | 0.45 |
| B passagens (sem título) | 0.48 | 0.52 | 0.37 | 0.44 |
| C + obra/título | 0.48 | 0.52 | 0.37 | 0.44 |
| D + radicais | 0.55 | 0.62 | 0.40 | 0.55 |
| E + frases exatas | 0.52 | 0.62 | 0.45 | 0.53 |
| F C + máx. 2/cap | 0.48 | 0.52 | 0.37 | 0.44 |
| G E + máx. 2/cap | 0.52 | 0.62 | 0.45 | 0.53 |
| H vetor (embeddings) | 0.52 | 0.52 | 0.37 | 0.47 |
| I híbrida (RRF) | 0.52 | 0.66 | 0.38 | 0.55 |
| J híbrida (score) | 0.59 | 0.66 | 0.40 | 0.55 |
| K busca ampla (ruído) | 0.59 | 0.62 | 0.45 | 0.53 |
| L híbrida (radicais + frases + vetor) | 0.59 | 0.66 | 0.49 | 0.56 |

- Os 29 gabaritos de Quincas Borba têm capítulos existentes e todos os capítulos rotulados contêm ao menos uma palavra-chave de conferência.
- `pytest` 67/67 passando.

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

# 4. Chat com provedor stub
$env:MACHADO_LLM_PROVIDER='stub'
& ".venv\Scripts\python.exe" src/chat.py "pergunta"
& ".venv\Scripts\python.exe" src/chat.py --summarize "pergunta ampla"

# 5. Ingerir um PDF ou EPUB local (código único para cada obra)
& ".venv\Scripts\python.exe" src/ingest_local.py data/raw/QB/Quincas_Borba.epub --work-id QB --title "Quincas Borba" --rebuild-embeddings
```

---

## 7. Próximos passos pendentes

### Estado atual — 28/12/2026

- Branch ativa: `main`.
- 67 testes automatizados passam.
- A implementação atual está pronta para Dom Casmurro e Quincas Borba, com
  ingestão de PDF/EPUB, separação por obra, busca textual/vetorial, chat,
  provedores de LLM e validação de citações.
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

### Próximas etapas

Concluído: revisão dos capítulos suspeitos, ampliação do conjunto de avaliação
de Quincas Borba de 20 para 29 perguntas curtas e investigação dos quatro casos
que não chegavam ao top 10 da variante L.

1. Projetar e avaliar uma estratégia geral de reformulação/expansão de consulta
   usando apenas a pergunta do usuário; comparar com a busca original em ambas
   as obras, sem alimentar a recuperação com palavras do gabarito.
2. Baixar ou obter PDFs/EPUBs redistribuíveis das obras selecionadas na
   bibliografia e adicioná-los a `data/raw/<work-id>/` somente quando a licença
   permitir redistribuição.
3. Adaptar ou criar extratores específicos em `src/works/` quando uma nova
   edição não tiver títulos de capítulo reconhecíveis pelo parser atual.
4. Reexecutar `pytest`, `src/check_labels.py` e a avaliação por obra após cada
   mudança de busca ou expansão do corpus.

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
