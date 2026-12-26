# MachadoAI

Chat sobre as obras de Machado de Assis com busca textual/vetorial e provedor
de LLM configurável.

## Obras e fontes

- `data/abl_catalog.json` registra os títulos e anos listados na bibliografia
  da Academia Brasileira de Letras, sem URLs por obra.
- Em `data/raw/<work-id>/` ficam somente os PDFs dos livros, separados por obra.
  Fichas bibliográficas e metadados não fazem parte do corpus.
- Os PDFs dos livros nessas pastas são versionados; os dados derivados em
  `data/processed/` não são.
- A impressão da bibliografia da ABL fica em `data/references/` apenas como
  referência do projeto; não é ingerida como texto literário.

## Ingestão de um PDF

Use um código curto e único para cada obra:

```powershell
& ".venv\Scripts\python.exe" src/ingest_local.py `
  data/raw/QB/quincas_borba.pdf --work-id QB --title "Quincas Borba" `
  --rebuild-embeddings
```

O comando atual reconhece títulos de capítulo no formato usado pelo extrator
existente. Se não reconhecer capítulos, interrompe a ingestão sem atualizar o
corpus; algumas obras ou edições podem precisar de um extrator específico.
`--rebuild-embeddings` também recria o banco SQLite a partir dos parágrafos.

Para executar a aplicação e os testes, consulte os scripts em `src/` e rode
`& ".venv\Scripts\python.exe" -m pytest`.
