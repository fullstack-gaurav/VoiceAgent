# Voice RAG — Project Plan

A voice-first Retrieval-Augmented Generation system modelled on
[HKUDS/LightRAG](https://github.com/HKUDS/LightRAG). The user speaks a question,
the system retrieves from a **knowledge graph + vector index** built from their
documents (and audio/video recordings), and answers back in **streamed speech**.

LightRAG gives us the retrieval brain (graph-based, dual-level retrieval). This
project adds the ears and mouth (speech-to-text, text-to-speech, turn-taking)
and tunes retrieval and prompts for spoken, low-latency conversation.

---

## 1. Goals

| Goal | Target for MVP |
|---|---|
| Ask questions by voice and hear an answer | Working end-to-end over WebSocket |
| Time from end of speech to first audio | under 1.5 s (p50) |
| Index text documents (PDF, DOCX, MD, TXT) | Yes |
| Index audio/video (meetings, lectures, podcasts) | Yes, transcribed with timestamps |
| Graph-aware retrieval (local / global / hybrid / mix) | Yes, same modes as LightRAG |
| Multi-turn conversation with follow-ups | Yes, conversation history passed to retrieval |
| Swappable providers (LLM, embeddings, STT, TTS, storage) | Yes, via registries/factories |
| Runs fully local (Ollama + Whisper + Piper + file storage) | Yes |

Out of scope for MVP: telephony (SIP/Twilio), multi-tenant auth, multimodal
(image) retrieval, production DB backends beyond one (Postgres) option.

---

## 2. What we take from LightRAG

LightRAG's key ideas, which this project keeps:

1. **Graph-based indexing.** Documents are chunked, then an LLM extracts
   *entities* and *relationships* from each chunk. Duplicate entities are
   merged and their descriptions summarized. The result is stored in three
   places: a graph store (nodes/edges), vector stores (entities, relations,
   chunks), and KV stores (full docs, chunks, LLM cache).
2. **Dual-level retrieval.** For each query, the LLM extracts
   *low-level keywords* (specific entities) and *high-level keywords*
   (themes). Low-level keywords hit the entity vectors (**local** mode),
   high-level keywords hit the relation vectors (**global** mode).
3. **Query modes** (`QueryParam.mode`):
   - `naive` – plain vector search over chunks.
   - `local` – entity-centric, good for "who/what is X".
   - `global` – relationship/theme-centric, good for "how does X relate to Y" or "summarize".
   - `hybrid` – local + global.
   - `mix` – graph retrieval + chunk vector retrieval (LightRAG default, our default too).
   - `bypass` – skip retrieval, talk directly to the LLM (small talk).
4. **Incremental updates.** New documents are merged into the existing graph
   without rebuilding it. A doc-status store tracks each document
   (`PENDING → PROCESSING → PROCESSED / FAILED`).
5. **Pluggable storage** behind four abstract interfaces:
   `BaseKVStorage`, `BaseVectorStorage`, `BaseGraphStorage`, `DocStatusStorage`.
6. **Pluggable LLM/embedding bindings** (OpenAI, Ollama, Anthropic, Gemini, …).
7. **A FastAPI server** with document, query, and graph routes plus a web UI
   for graph visualization.

What we **add or change** for voice:

- A `voice/` package: STT, TTS, VAD (voice activity detection), and a session
  manager that handles turn-taking and barge-in (user interrupts the answer).
- **Streaming everywhere**: LLM tokens are split into sentences, and each
  sentence is sent to TTS as soon as it's complete.
- **Spoken-answer prompts**: short, no markdown/tables/URLs, numbers and
  abbreviations written the way they're said, citations spoken naturally
  ("according to the Q3 report…").
- **Audio as a source**: audio/video files are transcribed with timestamps and
  indexed; answers can cite "minute 12 of the March all-hands".
- **Latency-oriented retrieval defaults**: smaller `top_k`, tighter token
  budgets, keyword-extraction cache, optional fast model for keyword extraction.
- **Query router**: picks `bypass` for small talk, `local` for factual lookups,
  `global` for summaries, `mix` otherwise.

---

## 3. Feature list

### 3.1 Ingestion (offline / background)
- **F1. Document upload** – REST endpoint and folder scan (`data/inputs/`).
- **F2. Parsing** – TXT, MD, PDF, DOCX to clean text with section headings
  (mirrors `lightrag/parser/`).
- **F3. Audio/video parsing** – MP3, WAV, M4A, MP4 transcribed by the STT
  provider; segments keep `start`/`end` timestamps and speaker labels
  (diarization optional).
- **F4. Chunking** – token-size chunking with overlap (default 1200/100 like
  LightRAG); transcript-aware chunking that never splits mid-utterance.
- **F5. Entity & relation extraction** – LLM extraction with gleaning
  (a second "did you miss anything?" pass), as in `operate.extract_entities`.
- **F6. Merge & summarize** – merge duplicate entities/edges and summarize
  long descriptions (`merge_nodes_and_edges`).
- **F7. Doc status tracking** – per-document status, retries, delete-by-doc
  (removes the doc's chunks, entities, and edges that no other doc supports).
- **F8. LLM cache** – cache extraction and keyword calls to save cost on re-index.

### 3.2 Retrieval & generation
- **F9. Query modes** – `naive | local | global | hybrid | mix | bypass`.
- **F10. Keyword extraction** – high/low-level keywords per query (cached).
- **F11. Context building** – entities + relations + chunks under a token
  budget (`max_entity_tokens`, `max_relation_tokens`, `max_total_tokens`).
- **F12. Reranking** – optional reranker (Jina/Cohere/local) on retrieved chunks.
- **F13. Conversation memory** – last N turns passed as `conversation_history`;
  follow-ups like "and what about last year?" are rewritten into standalone
  queries before retrieval.
- **F14. Query router** – classifies intent and picks the mode (rules first,
  small LLM as fallback).
- **F15. Spoken-answer generation** – voice-specific prompt, streamed tokens.
- **F16. Citations** – document name / page / timestamp kept in the response
  metadata (shown in UI, optionally spoken).

### 3.3 Voice
- **F17. Streaming STT** – partial and final transcripts (Deepgram, OpenAI,
  or local faster-whisper).
- **F18. VAD & endpointing** – detect when the user stops speaking
  (Silero VAD / WebRTC VAD) so we can start retrieval quickly.
- **F19. Streaming TTS** – sentence-by-sentence synthesis (OpenAI TTS,
  ElevenLabs, or local Piper).
- **F20. Barge-in** – if the user speaks during playback, stop TTS, cancel the
  LLM stream, and start a new turn.
- **F21. Filler / acknowledgement** – optional short "Let me check…" clip
  while retrieval runs, to hide latency.
- **F22. Text normalization for TTS** – expand numbers, dates, units,
  acronyms; strip markdown.

### 3.4 API, UI, operations
- **F23. REST API** – documents, query (text in / text out), graph endpoints.
- **F24. WebSocket voice API** – full-duplex audio session.
- **F25. Web UI** – push-to-talk / hands-free mic, live transcript, answer
  with citations, document manager, knowledge-graph viewer.
- **F26. Auth** – API key / JWT (simple, like LightRAG's `api/auth.py`).
- **F27. Evaluation** – RAG quality (RAGAS-style) and voice metrics
  (STT word error rate, time-to-first-audio, end-to-end latency).
- **F28. Maintenance tools** – clear storage, rebuild vector DB, clean cache.

---

## 4. Architecture

```mermaid
flowchart LR
    subgraph Client["Web UI / Client"]
        MIC[Microphone] --> WS
        WS[WebSocket] --> SPK[Speaker]
    end

    subgraph Voice["voicerag/voice"]
        VAD[VAD + endpointing]
        STT[STT provider]
        SES[Session manager<br/>turn-taking, barge-in]
        SPLIT[Sentence splitter +<br/>text normalizer]
        TTS[TTS provider]
    end

    subgraph Core["voicerag core (LightRAG-style)"]
        ROUTER[Query router]
        RAG[VoiceRAG.aquery_stream]
        OP[operate.py<br/>keywords, retrieval, context]
        LLM[llm/ bindings]
    end

    subgraph Storage["voicerag/kg"]
        KV[(KV store)]
        VDB[(Vector store)]
        GRAPH[(Graph store)]
        DS[(Doc status)]
    end

    WS --> VAD --> STT --> SES --> ROUTER --> RAG --> OP
    OP --> KV & VDB & GRAPH
    OP --> LLM
    RAG -- token stream --> SPLIT --> TTS --> WS
    SES -. cancel on barge-in .-> RAG
    SES -. cancel on barge-in .-> TTS
```

### 4.1 Voice query flow (one turn)

1. Client streams 16 kHz PCM frames over `/ws/voice`.
2. VAD marks speech start/end; STT emits partials (shown in UI) and a final transcript.
3. Session manager appends the turn to history and rewrites follow-ups into standalone queries.
4. Router picks a query mode.
5. `VoiceRAG.aquery_stream()` runs keyword extraction (cached), then graph and vector
   retrieval, builds context, and streams LLM tokens.
6. Sentence splitter gathers tokens into sentences, the normalizer cleans them, and TTS
   synthesizes each sentence; audio chunks go back over the socket.
7. If the user starts speaking during playback, VAD fires, the session cancels the LLM
   and TTS tasks, and a new turn begins.

### 4.2 Ingestion flow

```mermaid
flowchart LR
    F[File / URL / audio] --> P[parser/] --> C[chunker/] --> E[operate.extract_entities]
    E --> M[merge_nodes_and_edges] --> G[(Graph)]
    M --> V[(Entity / relation vectors)]
    C --> CV[(Chunk vectors)]
    C --> KV[(Text chunks KV)]
    P --> DS[(Doc status)]
```

### 4.3 Latency budget (target, cloud providers)

| Step | Budget |
|---|---|
| Endpointing (silence detection) | 300 ms |
| Final STT transcript | 150 ms |
| Keyword extraction (cached / fast model) | 0–250 ms |
| Retrieval (vector + graph) | 150 ms |
| LLM time to first sentence | 400 ms |
| TTS time to first audio chunk | 200 ms |
| **Total to first audio** | **about 1.2–1.5 s** |

---

## 5. Folder structure and responsibilities

```
Voice RAG/
├── PLAN.md                  ← this file
├── README.md                ← quickstart
├── pyproject.toml           ← package + dependencies
├── env.example              ← all config keys (copy to .env)
├── voicerag/                ← the Python package (like lightrag/)
│   ├── voicerag.py          ← main orchestrator class (like lightrag.py)
│   ├── base.py              ← QueryParam, storage ABCs, DocStatus
│   ├── operate.py           ← extraction, merging, retrieval, context building
│   ├── pipeline.py          ← ingestion pipeline / job queue
│   ├── prompt.py            ← text RAG prompts (extraction, keywords, answers)
│   ├── prompt_voice.py      ← voice-specific prompts
│   ├── router.py            ← query-mode router
│   ├── rerank.py            ← reranker bindings
│   ├── constants.py         ← defaults (chunk size, top_k, token budgets)
│   ├── exceptions.py        ← custom errors
│   ├── types.py             ← shared typed dicts / dataclasses
│   ├── utils.py             ← hashing, token counting, caching, logging
│   ├── chunker/             ← text splitting strategies
│   ├── parser/              ← file → text (incl. audio transcription)
│   ├── kg/                  ← storage implementations + factory
│   ├── llm/                 ← LLM + embedding provider bindings
│   ├── voice/               ← STT, TTS, VAD, session, streaming (NEW)
│   ├── api/                 ← FastAPI server, REST + WebSocket routes
│   ├── evaluation/          ← RAG + voice evaluation
│   └── tools/               ← maintenance CLIs
├── webui/                   ← React + Vite front-end
├── examples/                ← runnable scripts
├── tests/                   ← mirrors voicerag/ layout
├── docs/                    ← extra design docs
└── data/                    ← inputs/ and rag_storage/ (git-ignored)
```

### 5.1 Root modules in `voicerag/`

| File | LightRAG equivalent | Responsibility |
|---|---|---|
| `voicerag.py` | `lightrag.py` | `VoiceRAG` dataclass: holds config, builds storages through `kg/factory.py`, exposes `ainsert()`, `adelete_by_doc_id()`, `aquery()`, `aquery_stream()`, `initialize_storages()`, `finalize_storages()`. The single entry point used by the API and examples. |
| `base.py` | `base.py` | `QueryParam` (mode, top_k, chunk_top_k, token budgets, `conversation_history`, `stream`, plus voice fields like `response_style="spoken"` and `max_spoken_sentences`). Abstract classes `BaseKVStorage`, `BaseVectorStorage`, `BaseGraphStorage`, `DocStatusStorage`, plus the `DocStatus` enum. |
| `operate.py` | `operate.py` | `chunking_by_token_size`, `extract_entities`, `merge_nodes_and_edges`, `get_keywords_from_query`, `kg_query`, `naive_query`, context building and token truncation. Pure functions that take storages + config. |
| `pipeline.py` | `pipeline.py` | Ingestion job queue: enqueue docs, run parse → chunk → extract → merge with concurrency limits, update doc status, retry failures. |
| `prompt.py` | `prompt.py` | `PROMPTS` dict: entity extraction, gleaning, description summary, keyword extraction, `rag_response`, `naive_rag_response`, `fail_response`. |
| `prompt_voice.py` | (new) | Spoken versions of answer prompts, follow-up query rewrite prompt, router classification prompt, spoken "no answer found" responses. |
| `router.py` | (new) | `route_query(text, history) -> mode`. Rules first (greetings → `bypass`, "summarize/overview" → `global`), then a small LLM fallback. |
| `rerank.py` | `rerank.py` | Optional rerank of chunks (Jina, Cohere, local cross-encoder). |
| `constants.py` | `constants.py` | Default values in one place; voice defaults are tighter than LightRAG's (for example `top_k=20`, `max_total_tokens=12000`). |
| `exceptions.py` | `exceptions.py` | `StorageNotInitializedError`, `ProviderError`, `STTError`, `TTSError`, `PipelineCancelledError`. |
| `types.py` | `types.py` | `TranscriptSegment`, `Citation`, `KnowledgeGraph` (nodes/edges for UI). |
| `utils.py` | `utils.py` | `compute_mdhash_id`, tokenizer wrapper, `limit_async_func_call`, LLM cache helpers, `EmbeddingFunc`, logger setup. |

### 5.2 `voicerag/chunker/` — splitting text
| File | Responsibility |
|---|---|
| `registry.py` | Maps chunker name to implementation; selected through config. |
| `token_size.py` | LightRAG's default: fixed token windows with overlap. |
| `recursive_character.py` | Split on paragraphs → sentences → words until under the size limit. |
| `transcript.py` | **New.** Groups transcript segments into chunks without splitting an utterance; keeps `start`/`end`/`speaker` metadata on each chunk for citations. |

### 5.3 `voicerag/parser/` — turning files into text
| File | Responsibility |
|---|---|
| `base.py` | `BaseParser` interface: `parse(path) -> ParsedDocument(text, sections, metadata)`. |
| `registry.py` | Picks a parser by file extension / MIME type. |
| `text.py` | TXT and Markdown (keeps headings as section context, like LightRAG's markdown parser). |
| `pdf.py` | PDF via `pypdf` (Docling/MinerU can be added later like `parser/external/`). |
| `docx.py` | DOCX with heading hierarchy. |
| `audio.py` | **New.** Audio/video → `ffmpeg` → 16 kHz WAV → batch STT → `TranscriptSegment` list → text with timestamp markers. |

### 5.4 `voicerag/kg/` — storage backends
All implement the ABCs in `base.py`, so the core never imports a specific DB.

| File | Type | Notes |
|---|---|---|
| `factory.py` | — | `create_storage(kind, name, config)`; maps names like `"NetworkXStorage"` to classes (lazy import). |
| `shared_storage.py` | — | Async locks and shared state so multiple workers don't corrupt file stores. |
| `json_kv_impl.py` | KV | Default: JSON files on disk (full docs, chunks, LLM cache). |
| `json_doc_status_impl.py` | Doc status | Default: JSON file of document statuses. |
| `nano_vector_db_impl.py` | Vector | Default: NanoVectorDB (local, zero setup). |
| `networkx_impl.py` | Graph | Default: NetworkX graph saved as GraphML. |
| `faiss_impl.py` | Vector | Faster local vector search for bigger corpora. |
| `postgres_impl.py` | KV + Vector + Graph + Status | Production option: Postgres with pgvector (+ Apache AGE for graph). |
| `neo4j_impl.py` | Graph | Optional graph DB for large graphs. |

### 5.5 `voicerag/llm/` — LLM and embedding providers
Each module exposes `<provider>_complete(prompt, system_prompt, history, stream, **kw)`
and `<provider>_embed(texts)`, the same shape as LightRAG's `llm/*.py`.

| File | Responsibility |
|---|---|
| `openai.py` | OpenAI and any OpenAI-compatible endpoint (Groq, Together, vLLM, LM Studio). |
| `ollama.py` | Local models (fully offline mode). |
| `anthropic.py` | Claude models. |
| `gemini.py` | Google Gemini. |
| `roles.py` | Assigns different models to roles: `extract` (strong), `keywords` (fast), `answer` (fast and streaming), `router` (tiny). Mirrors LightRAG's `llm_roles.py`. |

### 5.6 `voicerag/voice/` — the voice layer (new)
| Path | Responsibility |
|---|---|
| `stt/base.py` | `BaseSTT` with `transcribe(audio) -> list[TranscriptSegment]` (batch) and `stream(frames) -> AsyncIterator[TranscriptEvent]` (partial/final). |
| `stt/faster_whisper.py` | Local Whisper (offline). |
| `stt/openai_stt.py` | OpenAI transcription API. |
| `stt/deepgram.py` | Low-latency streaming STT. |
| `tts/base.py` | `BaseTTS` with `synthesize(text) -> bytes` and `stream(text) -> AsyncIterator[bytes]`. |
| `tts/openai_tts.py` | OpenAI TTS. |
| `tts/elevenlabs.py` | ElevenLabs streaming TTS. |
| `tts/piper.py` | Local Piper TTS (offline). |
| `vad.py` | Silero/WebRTC VAD wrapper: speech start/end events and endpointing silence threshold. |
| `session.py` | `VoiceSession` state machine: `LISTENING → THINKING → SPEAKING`, conversation history, follow-up rewrite, barge-in cancellation of LLM/TTS tasks. |
| `streaming.py` | `SentenceSplitter` turns the LLM token stream into speakable sentences; backpressure between LLM and TTS. |
| `text_normalizer.py` | Strips markdown, expands numbers/dates/units/acronyms, removes URLs before TTS. |
| `audio_utils.py` | PCM/WAV/Opus encode/decode, resampling, `ffmpeg` helpers. |
| `registry.py` | Picks STT/TTS/VAD implementations from config. |

### 5.7 `voicerag/api/` — server
| Path | Responsibility |
|---|---|
| `server.py` | Builds the FastAPI app, creates one `VoiceRAG` instance on startup (lifespan), mounts routers and the web UI static build. Like `lightrag_server.py`. |
| `config.py` | Reads `.env` / CLI args into a typed settings object. |
| `auth.py` | API key header and optional JWT login. |
| `dependencies.py` | FastAPI dependencies (get rag instance, current user). |
| `routers/document_routes.py` | `POST /documents/upload`, `POST /documents/text`, `POST /documents/scan`, `GET /documents`, `DELETE /documents/{id}`, `GET /documents/pipeline_status`. |
| `routers/query_routes.py` | `POST /query`, `POST /query/stream`, `POST /query/data` (context only, no LLM). |
| `routers/graph_routes.py` | `GET /graph/labels`, `GET /graphs?label=…` for the visualizer, entity/relation edit endpoints. |
| `routers/voice_routes.py` | **New.** `WS /ws/voice` full-duplex session; `POST /voice/transcribe`; `POST /voice/speak`. |

WebSocket message protocol (JSON control + binary audio):

```
client → server   binary: PCM16 16 kHz mono frames
client → server   {"type":"config","mode":"auto","voice":"alloy"}
client → server   {"type":"interrupt"}
server → client   {"type":"transcript","final":false,"text":"what is the…"}
server → client   {"type":"transcript","final":true,"text":"what is the refund policy"}
server → client   {"type":"answer_text","delta":"Refunds are…"}
server → client   {"type":"citations","items":[{"doc":"policy.pdf","page":3}]}
server → client   binary: TTS audio chunk
server → client   {"type":"turn_end"}
```

### 5.8 `voicerag/evaluation/`
| File | Responsibility |
|---|---|
| `eval_rag_quality.py` | RAGAS-style metrics (faithfulness, answer relevance, context precision) on a Q&A dataset, as in LightRAG. |
| `eval_voice.py` | STT word error rate, time-to-first-audio, end-to-end latency per step, barge-in reaction time. |
| `sample_dataset.json` | Starter questions + reference answers. |

### 5.9 `voicerag/tools/`
| File | Responsibility |
|---|---|
| `clear_storage.py` | Wipe all stores for a workspace. |
| `rebuild_vdb.py` | Re-embed everything after changing the embedding model. |
| `clean_llm_cache.py` | Remove stale cache entries. |

### 5.10 Other top-level folders
| Folder | Responsibility |
|---|---|
| `webui/` | React + Vite + Tailwind app: mic button with live waveform, transcript, streamed answer with citations, document upload/status page, graph viewer (Sigma.js, as in `lightrag_webui`). |
| `examples/` | `insert_and_query.py` (text-only, proves the RAG core), `voice_cli.py` (talk from the terminal), `ingest_audio.py`. |
| `tests/` | Mirrors the package: unit tests for chunkers, parsers, storages (contract tests run against every backend), router, sentence splitter, normalizer; integration test for the WebSocket flow with recorded audio fixtures. |
| `docs/` | Deeper design notes (protocol, prompt design, provider comparison). |
| `data/inputs/` | Drop folder for documents to scan. |
| `data/rag_storage/` | Default working directory for file-based stores. |

---

## 6. Configuration (`env.example`)

Grouped like LightRAG's `env.example`:

- **Server:** `HOST`, `PORT`, `WORKERS`, `API_KEY`, `CORS_ORIGINS`
- **Storage:** `WORKING_DIR`, `WORKSPACE`, `KV_STORAGE`, `VECTOR_STORAGE`, `GRAPH_STORAGE`, `DOC_STATUS_STORAGE`
- **LLM:** `LLM_BINDING`, `LLM_MODEL`, `LLM_BINDING_HOST`, `LLM_BINDING_API_KEY`, per-role overrides (`KEYWORDS_LLM_MODEL`, `ANSWER_LLM_MODEL`, …)
- **Embeddings:** `EMBEDDING_BINDING`, `EMBEDDING_MODEL`, `EMBEDDING_DIM`
- **Retrieval:** `DEFAULT_QUERY_MODE`, `TOP_K`, `CHUNK_TOP_K`, `MAX_TOTAL_TOKENS`, `ENABLE_RERANK`
- **Ingestion:** `CHUNK_SIZE`, `CHUNK_OVERLAP_SIZE`, `MAX_GLEANING`, `MAX_PARALLEL_INSERT`
- **Voice:** `STT_PROVIDER`, `STT_MODEL`, `TTS_PROVIDER`, `TTS_VOICE`, `VAD_PROVIDER`, `ENDPOINT_SILENCE_MS`, `ENABLE_BARGE_IN`, `ENABLE_FILLER_AUDIO`

---

## 7. Build roadmap

| Phase | Deliverable | Key folders |
|---|---|---|
| **0. Setup** | Package skeleton, config, logging, `pyproject.toml` | root, `utils.py`, `constants.py` |
| **1. Text RAG core** | Insert text, extract graph, query in all 6 modes with file storages + OpenAI/Ollama | `base.py`, `operate.py`, `voicerag.py`, `kg/` defaults, `llm/`, `chunker/token_size.py`, `prompt.py` |
| **2. Parsers + pipeline** | PDF/DOCX/MD ingestion, doc status, delete-by-doc, LLM cache | `parser/`, `pipeline.py` |
| **3. API** | REST document/query/graph routes, streaming query | `api/` |
| **4. Voice, batch** | `/voice/transcribe` and `/voice/speak`; audio file ingestion with timestamps | `voice/stt`, `voice/tts`, `parser/audio.py`, `chunker/transcript.py` |
| **5. Voice, real-time** | WebSocket session, VAD, sentence streaming, barge-in, spoken prompts, router | `voice/session.py`, `voice/streaming.py`, `voice/vad.py`, `router.py`, `prompt_voice.py` |
| **6. Web UI** | Mic UI, transcript, citations, document manager, graph viewer | `webui/` |
| **7. Quality** | Evaluation scripts, latency dashboard, reranker, tuning | `evaluation/`, `rerank.py` |
| **8. Production** | Postgres backend, Docker, auth hardening | `kg/postgres_impl.py`, `Dockerfile` |

---

## 8. Risks and open questions

- **Latency of graph retrieval + keyword extraction.** Mitigate with a keyword cache,
  a fast keyword model, and skipping keyword extraction for `naive`/`bypass`.
- **Indexing cost.** Entity extraction calls the LLM for every chunk. Use a cheaper
  extraction model and the LLM cache; benchmark cost per 100 pages.
- **STT errors on domain terms.** Feed entity names from the graph as a custom
  vocabulary / prompt hint to the STT provider.
- **Spoken answers vs. accuracy.** Short answers may drop detail; offer "want more
  detail?" follow-ups and show full text + citations in the UI.
- **Open:** which providers to use by default (cloud for latency vs. local for
  privacy)? Do we need speaker diarization in v1?
