# MachadoAI

**English** | [Português (Brasil)](README.pt-BR.md)

An experimental chat interface for exploring the works of Machado de Assis
with lexical and semantic search, source passages, and cited answers.

## Why Machado de Assis?

Machado de Assis (1839–1908) is a central figure in Brazilian literature and
one of its most influential authors. A founder and the first president of the
Brazilian Academy of Letters, he left a body of work known for its irony,
psychological insight, and narrators that challenge readers' interpretations.
Novels such as *The Posthumous Memoirs of Brás Cubas*, *Dom Casmurro*, and
*Quincas Borba* continue to raise questions about memory, power, class, desire,
and the social conventions of their time.

## Project motivation and significance

MachadoAI grew out of a wish to make these works easier to navigate and study.
Instead of manually searching for characters, episodes, or themes, readers can
ask a question and inspect the passages and chapters retrieved. Combining
lexical and semantic search also makes it possible to explore how different
retrieval strategies find relevant passages in literary texts.

The project brings literature together with digital tools and natural language
processing. It aims to support reading and corpus exploration—not replace
reading the complete works, academic research, or a critical edition. Answers
depend on the ingested text and edition, retrieval results, and the selected
language model.

## Features

- Lexical (BM25), vector, and hybrid search; variant **L** combines stemming,
  exact phrases, and embeddings, and is the current default.
- Chat with mono-work mode (one selected work) or multi-work mode (two or more
  selected works).
- Citations linked to retrieved passages; the API rejects citation IDs that
  are not among the returned sources.
- Configurable language model provider: `stub` for testing, `openai`, or
  `ollama`.
- PDF ingestion, with support for work-specific extractors.
- Search-variant evaluation using Hit@5, Hit@10, MRR, and Recall@10.

## Sources and licenses

- `data/abl_catalog.json` records titles and years from the bibliography of
  the Brazilian Academy of Letters. It is a catalog, not a list of download
  URLs. Entries may include `corpus_status` and `notes` to track ingestion
  status, incomplete sources, and other blockers without removing the
  bibliographic reference.
- Store source files under `data/raw/<work-id>/`, separated by work.
- Versioned source PDFs use Git LFS; install Git LFS to fetch the files when
  cloning the repository.
- Check the license or authorization for each digital edition before
  redistributing it. A public-domain literary work does not automatically
  make every digital edition redistributable.
- Processed text and indexes under `data/processed/` are derived data and are
  not tracked in version control.

### Works currently in the corpus

The local corpus includes *Dom Casmurro*, *Quincas Borba*, *Memórias
Póstumas de Brás Cubas*, *Esaú e Jacó*, and *Helena*. The selected *Esaú e
Jacó* PDF produced 121 chapters and 1,494 paragraphs; the *Helena* PDF produced
28 chapters and 625 paragraphs. The five works currently total 6,576 paragraphs
and 2,616 indexed passages. These processed files are local derived data and
must be rebuilt after cloning.

### Works not yet included in the corpus

The ABL catalog keeps bibliographic references even when no suitable source is
available for ingestion. These works are currently marked `blocked` in
`data/abl_catalog.json`:

- *Crítica* (1910), *Outras relíquias* (1910), and *Crônicas* (1937): the only
  copies located on Wikisource are incomplete.
- *Crítica literária* (1937): no complete, openly available digital copy has
  been confirmed; the W. M. Jackson edition appears to be available mainly
  through physical collections and used-book stores.

They remain in the catalog but are excluded from the corpus until suitable
complete sources are found. See each entry's `notes` field for its latest
status.

## Run locally

Requirements: Python, Node.js/npm, and a literary source you are authorized to
use. The commands below use Windows PowerShell from the repository root.

### 1. Install dependencies

```powershell
python -m venv .venv
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt

Set-Location .\web
npm install
Set-Location ..
```

### 2. Prepare the corpus

Skip this step if the database and vector index are already prepared.
Otherwise, place an authorized PDF under `data/raw/` and ingest it.
For example, for the current *Quincas Borba* PDF:

```powershell
& ".venv\Scripts\python.exe" src/ingest_local.py `
  "data/raw/QB/Quincas Borba.pdf" --work-id QB --title "Quincas Borba" `
  --rebuild-embeddings
```

`--rebuild-embeddings` also rebuilds the SQLite database. The default embedding
model may be downloaded the first time the vector index is created.

### 3. Start the backend and frontend

In a PowerShell terminal at the repository root, start the backend:

```powershell
$env:MACHADO_LLM_PROVIDER = "stub"
& ".venv\Scripts\python.exe" src/server.py
```

The `stub` provider requires no API key and returns test responses. Keep this
terminal running. In a **second** terminal, also from the repository root,
start the frontend:

```powershell
Set-Location .\web
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` requests to the backend at
`http://127.0.0.1:8000`. Press `Ctrl+C` in both terminals to stop the services.

To use a real provider, copy `.env.example` to `.env` and configure the
provider settings. Do not commit API keys.

## Add a work

Use a short, unique identifier for each work. The ingestion pipeline first
tries a work-specific extractor at
`src/works/<lowercase-work-id>.py`; if none is available, it uses the generic
PDF extractor. Editions with a different structure may need a custom extractor.

A custom extractor can define `extract_pdf`, accept
`source_path`, `work_id`, and `work_title`, and return `(paragraphs, report)`.
All extractors produce a common paragraph format so search remains independent
of source format and work. The current *Esaú e Jacó* edition uses
`src/works/ej.py` to remove the PDF's slash separator from chapter titles and
require all 121 chapters in order. The *Helena* edition uses `src/works/hel.py`
to filter footer page numbers and preserve the first body text instead of
mistaking it for a chapter title; it requires all 28 chapters in order.

## Evaluation and tests

```powershell
& ".venv\Scripts\python.exe" src/check_labels.py
& ".venv\Scripts\python.exe" src/evaluate.py --work "Dom Casmurro"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Quincas Borba"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Memórias Póstumas de Brás Cubas"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Esaú e Jacó"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Helena"
& ".venv\Scripts\python.exe" -m pytest
```

Evaluation questions have relevant chapters checked against the text. Metrics
compare work-and-chapter pairs; questions without answer labels are skipped.

## Local API

- `GET /health`: backend status and default search variant.
- `GET /works`: works available in the database.
- `GET /variants`: available search variants.
- `POST /chat`: question, variant, result limit, summary mode, and optional
  work filter.

The backend listens on `127.0.0.1:8000` and restricts CORS to local Vite
origins.
