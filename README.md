# MachadoAI

Chat sobre as obras de Machado de Assis com busca textual/vetorial e provedor
de LLM configurável.

## Sobre o projeto

Este projeto é um experimento desenvolvido por vibe coding.

## Obras e fontes

- `data/abl_catalog.json` registra os títulos e anos listados na bibliografia
  da Academia Brasileira de Letras, sem URLs por obra.
- Em `data/raw/<work-id>/` ficam os arquivos PDF ou EPUB dos livros, separados por obra.
  Fichas bibliográficas e metadados não fazem parte do corpus.
- Só versione arquivos de origem quando a licença ou autorização permitir sua
  redistribuição. Os dados derivados em `data/processed/` não são versionados.
- A impressão da bibliografia da ABL fica em `data/references/` apenas como
  referência do projeto; não é ingerida como texto literário.

## Ingestão de um PDF ou EPUB

Use um código curto e único para cada obra:

```powershell
& ".venv\Scripts\python.exe" src/ingest_local.py `
  data/raw/QB/Quincas_Borba.epub --work-id QB --title "Quincas Borba" `
  --rebuild-embeddings
```

O extrator de EPUB lê os documentos XHTML na ordem de leitura do arquivo e
reconhece títulos de capítulo no formato `CAPÍTULO I`, `CAPÍTULO II` etc.
O extrator de PDF reconhece o formato já usado pelo projeto. Se não reconhecer
capítulos, interrompe a ingestão sem atualizar o corpus; algumas obras ou
edições podem precisar de um extrator específico.
`--rebuild-embeddings` também recria o banco SQLite a partir dos parágrafos.

O fluxo compartilhado tenta primeiro um extrator específico da obra em
`src/works/<work-id-em-minúsculas>.py` (por exemplo, `src/works/qb.py`).
Esse módulo pode definir `extract_pdf` e/ou `extract_epub`, com os mesmos
argumentos `source_path`, `work_id` e `work_title`, e deve retornar
`(parágrafos, relatório)`. Se não houver uma implementação específica para
aquele formato, o extrator genérico de PDF ou EPUB é usado. Todos devem produzir
o formato comum de parágrafos para que indexação e busca permaneçam
independentes da obra.

## Avaliação da busca

As perguntas de referência incluem a obra junto aos capítulos relevantes. Para
comparar as variantes sem misturar os resultados entre livros:

```powershell
& ".venv\Scripts\python.exe" src/evaluate.py --work "Dom Casmurro"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Quincas Borba"
```

Para executar a aplicação e os testes, consulte os scripts em `src/` e rode
`& ".venv\Scripts\python.exe" -m pytest`.

## Iniciar backend e frontend

Antes de iniciar, prepare o corpus e o índice vetorial. Se ainda não fez isso,
siga a seção [Ingestão de um PDF ou EPUB](#ingestão-de-um-pdf-ou-epub) com uma
fonte cuja redistribuição seja permitida e use `--rebuild-embeddings`.

Na primeira configuração, instale as dependências:

```powershell
# Na raiz do projeto
python -m venv .venv
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt

Set-Location .\web
npm install
Set-Location ..
```

Inicie o backend em um terminal PowerShell, na raiz do projeto:

```powershell
$env:MACHADO_LLM_PROVIDER = "stub"
& ".venv\Scripts\python.exe" src/server.py
```

O provedor `stub` funciona sem chave de API e retorna respostas de teste.
Mantenha esse terminal aberto.

Em outro terminal, também na raiz, inicie o frontend:

```powershell
Set-Location .\web
npm run dev
```

Abra <http://localhost:5173>. O Vite encaminha as chamadas `/api` ao backend
em `http://127.0.0.1:8000`. Para encerrar, pressione `Ctrl+C` em cada terminal.

## Filtro por obra

O chat permite selecionar uma obra específica ou pesquisar em todas. A API
`GET /works` lista as obras disponíveis no banco. O campo opcional `work` em
`POST /chat` filtra a recuperação; omitido ou `null`, mantém a busca no corpus
inteiro. O backend local escuta em `127.0.0.1:8000` e aceita CORS somente das
origens locais do Vite. Citações do LLM são conferidas contra os IDs
recuperados; se houver um ID fora desse conjunto, a resposta é rejeitada.
