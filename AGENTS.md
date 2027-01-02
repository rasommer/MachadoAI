# MachadoAI — guia para agentes

## Objetivo do projeto

MachadoAI é um projeto experimental para explorar obras de Machado de Assis
por busca lexical, vetorial e híbrida, com respostas apoiadas em passagens e
citações verificáveis. O objetivo é apoiar leitura e exploração do corpus, não
substituir a leitura integral, pesquisa acadêmica ou edição crítica.

As respostas dependem da edição ingerida, da recuperação e do provedor de
linguagem. Preserve a rastreabilidade entre cada trecho e sua obra, capítulo e
ID de origem.

## Antes de trabalhar

1. Leia este arquivo e os READMEs relevantes para a tarefa.
2. Confira `git status --short` e o diff antes de editar. O worktree pode conter
   mudanças de outra sessão ou de outra ferramenta; não as reverta nem as
   sobrescreva sem autorização.
3. Consulte `CHANGELOG_TECNICO.md` para contexto histórico, não como descrição
   garantida do estado presente. Confirme no código qualquer detalhe técnico
   que afete a tarefa.
4. Use pesquisa e testes direcionados. Não ingira novamente uma obra só para
   testar seu extrator.

## Organização do projeto

- `src/`: backend Python, busca, RAG, API, ingestão e extração.
- `src/works/`: extratores específicos por obra, selecionados pelo código da
  obra em minúsculas (por exemplo, `DC` usa `dc.py`).
- `web/`: frontend React/Vite.
- `data/raw/<work-id>/`: fontes originais, separadas por obra.
- `data/raw/outras_edições/`: edições alternativas ainda não selecionadas.
- `data/processed/`: parágrafos, banco e índices derivados; não versionar.
- `data/abl_catalog.json`: catálogo bibliográfico e notas de disponibilidade.
- `eval/`: perguntas e rótulos obra/capítulo usados na avaliação.
- `test/`: testes automatizados.

Fluxo de corpus: PDF → extrator específico ou genérico → contrato definido em
`src/schemas.py` → `data/processed/paragraphs.json` → `src/db.py` → índice de
embeddings em `src/embeddings.py`. A busca e a API consomem esses artefatos.

## Regras para alterações

- Mantenha a separação por obra; IDs de capítulo não são únicos entre livros.
- Extratores devem retornar `(parágrafos, relatório)` e preservar o contrato
  compartilhado. Reaproveite helpers existentes antes de duplicar lógica.
- Para uma nova edição, examine capítulos ausentes/duplicados, títulos,
  segmentação, cabeçalhos/rodapés e texto extraído. Acrescente testes para os
  casos específicos descobertos.
- Valide o extrator diretamente antes de ingerir. A ingestão substitui os
  parágrafos existentes daquela obra; `--rebuild-db` e
  `--rebuild-embeddings` também alteram artefatos derivados.
- Não trate o domínio público da obra como prova de que uma edição digital pode
  ser redistribuída. Verifique a licença/autorização da edição antes de
  adicioná-la ao repositório.
- Não versione chaves, arquivos `.env`, exportações de conversas, backups,
  `temp_output.txt` ou outros arquivos temporários sem pedido explícito.
- Preserve o histórico em `CHANGELOG_TECNICO.md`; este arquivo contém
  instruções e contexto operacional, não substitui o changelog.

## Comandos de validação

Execute na raiz do repositório, em PowerShell:

```powershell
& ".venv\Scripts\python.exe" -m pytest
& ".venv\Scripts\python.exe" src/check_labels.py
& ".venv\Scripts\python.exe" src/evaluate.py --work "Dom Casmurro"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Quincas Borba"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Memórias Póstumas de Brás Cubas"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Esaú e Jacó"
& ".venv\Scripts\python.exe" src/evaluate.py --work "Helena"
```

Para validar o frontend:

```powershell
Set-Location .\web
npm run build
Set-Location ..
```

Rode o menor conjunto de testes que cubra a mudança e, antes de concluir,
execute a suíte completa se a alteração afetar contratos compartilhados,
ingestão ou busca. Não declare o build do Vite como validação de componentes
que não são importados pelo app em `web/src/`.

## Estado verificado em 2027-01-02

Este retrato descreve o worktree observado nessa data. Reconfira Git, código e
testes antes de tomar decisões com base nele; atualize esta seção quando o
estado do projeto mudar de forma relevante.

- Os PDFs atuais de `Dom Casmurro`, `Quincas Borba`, `Memórias póstumas de
  Brás Cubas`, `Esaú e Jacó` e `Helena` foram testados com extratores
  específicos. Foram reconhecidos, respectivamente, 148, 201, 160, 121 e 28
  capítulos; Helena tem 625 parágrafos extraídos.
- Em 2027-01-02, os cinco PDFs foram ingeridos e `data/processed/` reconstruído:
  6.576 parágrafos, 2.616 passagens e 2.616 vetores no modelo multilíngue
  MiniLM (384 dimensões). JSON, SQLite e IDs vetoriais foram conferidos por
  obra; não há passagens sem vetor nem vetores órfãos.
- Os extratores de `Esaú e Jacó` e `Helena` removem, respectivamente, a barra
  dos títulos e números de página que poderiam se fundir ao texto; ambos exigem
  a sequência completa de capítulos. O título do capítulo VI de *Memórias
  póstumas* foi separado do corpo; o parágrafo longo foi preservado.
- A validação do gabarito encontrou que o texto extraído usa “Dona Tonica” nos
  capítulos 36 e 37 de *Quincas Borba*; `eval/questions.json` usa essa forma
  como palavra-chave. O gabarito tem 134 perguntas: 35 de *Dom Casmurro*, 29
  de *Quincas Borba*, 20 de *Memórias póstumas*, 30 de *Esaú e Jacó* e 20 de
  *Helena*.
  `src/check_labels.py` apontou zero capítulos suspeitos; a suíte completa
  passou com 95 testes. `src/evaluate.py` filtra a busca pela obra da pergunta.
- A ingestão local suporta PDF; `src/extract_epub.py` foi removido. Os READMEs
  descrevem o fluxo PDF-only, e os testes cobrem a rejeição de EPUB.
- A interface ativa está em `web/src/components/Chat.jsx`: Mono-obra seleciona
  exatamente uma obra e Multi-obra exige pelo menos duas. `GET /works` lista
  somente obras presentes no banco, e a API filtra a busca pelas obras
  selecionadas. `npm run build` e uma verificação manual no navegador passaram.
- Os componentes legados em `src/components/` não são importados pelo frontend
  em `web/src/`; `SearchModeSelector.jsx` continua com erro de sintaxe e não
  representa a interface ativa.
- O worktree continha substituições de PDFs e outras edições ainda não
  rastreadas, além de exportações em `sessions-opencode/`, backup e arquivos
  temporários. Não os adicionar em lote ao Git; inspecione escopo e necessidade
  individualmente, evitando versionar históricos de conversa.
