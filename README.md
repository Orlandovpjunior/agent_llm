# Copiloto de Conformidade em Acessibilidade Educacional

PoC com RAG + reranqueamento + agentes (LangGraph) + automacao + MCP local.

## 1) Requisitos

- Python 3.10+ (recomendado 3.11)
- Ollama instalado no host
- Docker (opcional, para execucao containerizada)

## 2) Setup inicial

No diretorio raiz do projeto:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Edite o `.env`:

```env
COHERE_API_KEY="sua_api_key_aqui"   # opcional, melhora rerank
MCP_ENABLED="true"
LLM_MODEL="qwen2.5:7b"
```

## 3) Subir Ollama

Em um terminal separado:

```bash
ollama serve
```

Baixe o modelo:

```bash
ollama pull qwen2.5:7b
```

Se der erro de permissao em `~/.ollama`:

```bash
mkdir -p .ollama_models
OLLAMA_MODELS=$(pwd)/.ollama_models ollama serve
```

## 4) Ingestao de documentos

### Opcao A (recomendada): baixar corpus da web

```bash
python ingest/download_corpus.py
```

### Opcao B: corpus manual

Coloque PDFs em `backend/rag/data/`.

## 5) Indexacao vetorial

```bash
PYTHONPATH=src python ingest/build_index.py
```

Verificacao:

```bash
ls backend/rag/chroma_db
```

## 6) Rodar o app

```bash
PYTHONPATH=src streamlit run app/streamlit_app.py
```

Perguntas exemplo:

- Q&A: `Quais sao os principais objetivos do eMAG para acessibilidade digital?`
- Automacao: `Gere um checklist priorizado para adequar um AVA a acessibilidade.`
- Fora de escopo: `Qual foi a ultima nota oficial do MEC esta semana?`

## 7) Avaliacoes basicas

```bash
PYTHONPATH=src python eval/run_rag_eval.py
PYTHONPATH=src python eval/run_automation_eval.py
```

Relatorios:

- `eval/rag_eval_report.json`
- `eval/automation_eval_report.json`

## 8) Avaliacoes avancadas (nota maxima)

```bash
PYTHONPATH=src python eval/run_ragas_eval.py
PYTHONPATH=src python eval/run_giskard_eval.py
```

Relatorios:

- `eval/ragas_report.json`
- `eval/giskard_report.json`

Observacao: se alguma biblioteca nao executar no ambiente, o script salva `skipped=true` com motivo.

## 9) Teste smoke de integracao

```bash
PYTHONPATH=src RUN_E2E_SMOKE=true pytest -q tests/test_e2e_smoke.py
```

## 10) Docker (replicacao em outra maquina)

Build:

```bash
docker build -t copiloto-acessibilidade .
```

Run:

```bash
docker run --rm -p 8501:8501 --env-file .env copiloto-acessibilidade
```

Importante:

- O container nao sobe Ollama internamente.
- O Ollama precisa estar ativo no host.

## 11) MCP local e seguranca

- Servidor MCP: `mcp_servers/checklist_server.py`
- Tool exposta: `generate_accessibility_checklist`
- Logs: `logs/mcp/*.jsonl`
- Allowlist de tool no `Settings.mcp_tool_allowlist`
- MCP sem leitura/escrita de arquivos e sem rede

## 12) Troubleshooting rapido

- `ollama serve` retorna "address already in use":
  - ja existe servidor Ollama rodando, nao suba outro.
- Erro de dependencia Python:
  - rode `pip install -r requirements.txt` novamente.
- Respostas fracas/sem fontes:
  - confirme corpus em `backend/rag/data/`
  - rode indexacao de novo (`ingest/build_index.py`).
