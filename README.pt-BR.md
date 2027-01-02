# MachadoAI

[English](README.md) | **Português (Brasil)**

Chat experimental para explorar as obras de Machado de Assis com busca textual
e semântica, trechos de referência e respostas com citações.

## Por que Machado de Assis?

Machado de Assis (1839–1908) é uma figura central da literatura brasileira e
um dos seus autores mais influentes. Fundador e primeiro presidente da
Academia Brasileira de Letras, deixou uma obra reconhecida pela ironia, pela
observação psicológica e por narradores que desafiam a interpretação do leitor.
Romances como *Memórias Póstumas de Brás Cubas*, *Dom Casmurro* e *Quincas
Borba* continuam provocando perguntas sobre memória, poder, classe, desejo e
as convenções sociais de seu tempo.

## Motivação e importância do projeto

MachadoAI nasceu da vontade de tornar essas obras mais fáceis de percorrer e
investigar: em vez de procurar manualmente por personagens, episódios ou
temas, o leitor pode fazer uma pergunta e conferir os trechos e capítulos
recuperados. A combinação de busca textual e semântica também permite estudar
como diferentes estratégias encontram passagens relevantes em textos
literários.

O projeto aproxima literatura, ferramentas digitais e processamento de
linguagem natural. Ele busca apoiar a leitura e a exploração do corpus, não
substituir a leitura integral, a pesquisa acadêmica ou uma edição crítica.
Respostas dependem do texto e da edição ingeridos, dos resultados de busca e
do modelo de linguagem escolhido.

## Funcionalidades

- Busca textual (BM25), vetorial e híbrida; a variante **L** combina radicais,
  frases exatas e embeddings e é a opção padrão atual.
- Chat com modo mono-obra (uma obra selecionada) ou multi-obra (duas ou mais
  obras selecionadas).
- Citações vinculadas às passagens recuperadas; a API rejeita IDs de citação
  que não estejam entre as fontes retornadas.
- Provedor de linguagem configurável: `stub` para teste, `openai` ou `ollama`.
- Ingestão de PDF, com suporte a extratores específicos por obra.
- Avaliação das variantes com Hit@5, Hit@10, MRR e Recall@10.

## Fontes e licenças

- `data/abl_catalog.json` registra títulos e anos da bibliografia da Academia
  Brasileira de Letras; é um catálogo, não uma lista de URLs de download.
  Entradas podem incluir `corpus_status` e `notes` para acompanhar ingestão,
  fontes incompletas e outros bloqueios sem remover a referência bibliográfica.
- Coloque os arquivos de origem em `data/raw/<work-id>/`, separados por obra.
- Os PDFs de origem versionados usam Git LFS; instale o Git LFS para baixar os
  arquivos ao clonar o repositório.
- Verifique a licença ou autorização da edição digital antes de redistribuí-la.
  O fato de uma obra estar em domínio público não garante que qualquer edição
  digital possa ser redistribuída.
- O texto processado e os índices em `data/processed/` são derivados e não são
  versionados.

### Obras atualmente no corpus

O corpus local inclui *Dom Casmurro*, *Quincas Borba*, *Memórias Póstumas de
Brás Cubas* e *Esaú e Jacó*. O PDF selecionado de *Esaú e Jacó* produziu 121
capítulos e 1.494 parágrafos. As quatro obras somam atualmente 5.951
parágrafos e 2.289 passagens indexadas. Esses arquivos processados são dados
derivados locais e precisam ser reconstruídos após um clone.

### Obras ainda fora do corpus

O catálogo da ABL mantém referências bibliográficas mesmo quando não há uma
fonte adequada para ingestão. No momento, estas obras estão marcadas como
`blocked` em `data/abl_catalog.json`:

- *Crítica* (1910), *Outras relíquias* (1910) e *Crônicas* (1937): as únicas
  cópias localizadas no Wikisource estão incompletas.
- *Crítica literária* (1937): ainda não foi confirmada uma cópia digital
  completa e aberta; a edição da W. M. Jackson parece estar disponível
  principalmente em acervos físicos e sebos.

Elas permanecem no catálogo, mas fora do corpus até encontrarmos fontes
completas adequadas. Consulte o campo `notes` para o estado mais recente.

## Iniciar localmente

Requisitos: Python, Node.js/npm e uma fonte literária que você possa usar. Os
comandos abaixo são para PowerShell no Windows e partem da raiz do repositório.

### 1. Instalar dependências

```powershell
python -m venv .venv
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt

Set-Location .\web
npm install
Set-Location ..
```

### 2. Preparar o corpus

Se o banco e o índice vetorial já estiverem preparados, pule esta etapa. Caso
contrário, coloque um PDF autorizado em `data/raw/` e ingira-o. Por
exemplo, para o PDF atual de *Quincas Borba*:

```powershell
& ".venv\Scripts\python.exe" src/ingest_local.py `
  "data/raw/QB/Quincas Borba.pdf" --work-id QB --title "Quincas Borba" `
  --rebuild-embeddings
```

`--rebuild-embeddings` também recria o banco SQLite. Na primeira criação do
índice, o modelo de embeddings padrão pode ser baixado.

### 3. Iniciar o backend e o frontend

Em um terminal PowerShell, na raiz do projeto, inicie o backend:

```powershell
$env:MACHADO_LLM_PROVIDER = "stub"
& ".venv\Scripts\python.exe" src/server.py
```

O provedor `stub` não exige chave de API e retorna respostas de teste. Deixe o
terminal aberto. Em **outro** terminal, também na raiz, inicie o frontend:

```powershell
Set-Location .\web
npm run dev
```

Abra <http://localhost:5173>. O Vite encaminha chamadas `/api` ao backend em
`http://127.0.0.1:8000`. Para encerrar, pressione `Ctrl+C` nos dois terminais.

Para configurar um provedor real, copie `.env.example` para `.env` e preencha
as opções do provedor. Não versione chaves de API.

## Adicionar uma obra

Use um identificador curto e exclusivo para cada obra. O pipeline tenta primeiro
um extrator específico em `src/works/<work-id-em-minúsculas>.py` e, se não
houver um, usa o extrator genérico de PDF. Edições com outra estrutura podem
exigir um extrator específico. A edição em PDF de *Memórias Póstumas de Brás
Cubas* usa capítulos numerados e é tratada pelo extrator `MPBC`.

Extratores específicos podem definir `extract_pdf`, receber
`source_path`, `work_id` e `work_title`, e retornar `(parágrafos, relatório)`.
O contrato tipado está em `src/schemas.py`; cada parágrafo contém `id`, `work`,
`chapter`, `chapter_title`, `position` e `text`. A auditoria da contagem de
capítulos é usada somente quando a edição tem um índice conhecido. A edição
atual de *Esaú e Jacó* usa `src/works/ej.py` para remover a barra separadora
dos títulos e exigir os 121 capítulos em sequência.

## Avaliação e testes

```powershell
& ".venv\Scripts\python.exe" src/check_labels.py
& ".venv\Scripts\python.exe" src/evaluate.py --work "Dom Casmurro"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Quincas Borba"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Memórias Póstumas de Brás Cubas"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Esaú e Jacó"
& ".venv\Scripts\python.exe" -m pytest
```

As perguntas de avaliação têm capítulos relevantes conferidos no texto. As
métricas comparam obra e capítulo; perguntas sem gabarito são ignoradas.

## API local

- `GET /health`: estado do backend e variante padrão.
- `GET /works`: obras disponíveis no banco.
- `GET /variants`: variantes de busca disponíveis.
- `POST /chat`: pergunta, variante, limite de resultados, modo de síntese e
  filtro opcional por obra.

O backend escuta em `127.0.0.1:8000` e limita CORS às origens locais do Vite.
