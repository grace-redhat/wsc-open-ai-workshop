# From Laptop to Production: Open Source AI on Kubernetes

Workshop materials for **Web Summer Camp 2026**, Opatija, Croatia.

## What This Is

A full-day hands-on workshop taking you from a local Ollama setup to a
production-grade AI system on Kubernetes — using only open source technology.

We follow **Jadran Air**, a fictional Croatian airline, as it adds AI to its
Python customer service platform — handling flight changes, delay notifications,
baggage claims, and policy questions.

**Stack:** vLLM · GuideLLM · Milvus · LangChain · LangGraph · FastAPI · MCP · Promptfoo · Tekton · OpenShift

## Workshop Documentation

The full lab guide lives in `documentation/` and is built with Antora.

Read it online: **https://your-org.github.io/wsc-open-ai-workshop**

Or build locally:

```bash
npm install -g @antora/cli @antora/site-generator
antora antora-playbook.yml
open build/site/index.html
```

## Repo Structure

```
wsc-open-ai-workshop/
├── app/                            # Python FastAPI application
│   ├── jadran/
│   │   ├── prompts.py              # System prompt
│   │   ├── rag.py                  # LangChain RAG chain
│   │   └── agent.py                # LangGraph ReAct agent (Module 5)
│   ├── main.py                     # FastAPI entry point
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── tests/
│   └── promptfooconfig.yaml        # Promptfoo test suite (Module 6)
├── documentation/                  # Antora workshop site
│   └── modules/ROOT/pages/         # One .adoc file per module page
├── manifests/                      # Kubernetes / OpenShift YAML
│   ├── 01-vllm-deployment.yaml     # vLLM inference server
│   ├── 02-guidellm-job.yaml        # GuideLLM benchmark job
│   ├── 03-milvus-and-ingest.yaml   # Milvus + embedding server + ingest job
│   ├── 03-app-deployment.yaml      # FastAPI app (Module 4)
│   ├── 04-mcp-server.yaml          # MCP server + mock APIs (Module 5)
│   └── 07-tekton-pipeline.yaml     # Tekton CI/CD pipeline (Module 7)
└── README.md
```

## Workshop Branches

| Branch | Contents |
|--------|----------|
| `main` | Starting point — app skeleton, no AI wired up |
| `step-03-prompting` | Module 3 complete — prompts and playground exercises |
| `step-04-rag` | Module 4 complete — RAG with Milvus + LangChain |
| `step-05-agent` | Module 5 complete — MCP agent with LangGraph |
| `solutions` | All modules complete with comments |

## Running Locally (No Cluster Required)

### Prerequisites

- Docker or Podman
- Python 3.12+
- Ollama installed and running

### Pull the models

```bash
ollama pull granite3.1:8b
ollama pull nomic-embed-text
```

### Start Milvus

```bash
docker run -d --name milvus \
  -p 19530:19530 -p 9091:9091 \
  milvusdb/milvus:v2.4.9 milvus run standalone
```

### Ingest sample data

```bash
pip install -r scripts/requirements.txt
python scripts/ingest.py \
  --milvus-host localhost \
  --embed-url http://localhost:11434 \
  --data-path data/
```

### Run the app

```bash
cd app/
cp .env.example .env        # defaults point at Ollama
pip install -r requirements.txt
python main.py
```

App available at http://localhost:8080/docs

```bash
# Test RAG
curl -X POST http://localhost:8080/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Am I entitled to EU261 compensation for a 3-hour delay?", "collection": "jadranair_policies"}'

# Test agent (requires MCP server running)
curl -X POST http://localhost:8080/api/agent \
  -H "Content-Type: application/json" \
  -d '{"question": "Flight JD-318 is delayed 3 hours. Draft a notification for affected connecting passengers."}'
```

### Run Promptfoo tests

```bash
npm install -g promptfoo
cd tests/
export VLLM_URL=http://localhost:11434
export EMBED_URL=http://localhost:11434
export OPENAI_BASE_URL=http://localhost:11434/v1
export OPENAI_API_KEY=unused
promptfoo eval --config promptfooconfig.yaml
promptfoo view
```

## License

Apache 2.0 — see [LICENSE](LICENSE).
