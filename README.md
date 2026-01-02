# Voice RAG

Talk to your documents. A voice-first, knowledge-graph RAG system modelled on
[LightRAG](https://github.com/HKUDS/LightRAG): ask a question out loud, get a
spoken answer grounded in your PDFs, docs, and recordings.

See [PLAN.md](PLAN.md) for features, architecture, folder responsibilities, and the roadmap.

## Quickstart (once implemented)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[api,llm,parsers,voice]"
cp env.example .env   # add your API keys
uvicorn voicerag.api.server:app --port 9621
```

## Layout

- `voicerag/`: core package (orchestrator, operations, storage, LLM, voice, API)
- `webui/`: React front-end (mic, transcript, citations, graph viewer)
- `examples/`: runnable demos
- `tests/`: mirrors the package layout
- `data/`: input documents and local storage (git-ignored)
