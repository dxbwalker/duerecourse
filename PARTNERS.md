# Partner integration map

How every hackathon partner is used in DueRecourse, and where in the codebase. Items marked **(stretch)** ship only if the H+3:15 timecheck has margin.

## Core (in scope for the 4-hour build)

### MongoDB Atlas + Atlas Vector Search

- **Where:** `src/db.py`, `scripts/seed_corpus.py`, `scripts/apply_index.py`, `infra/atlas_vector_index.json`
- **What:** corpus storage, vector retrieval, case persistence, LangGraph checkpoint storage.
- **Theme leverage:** Vector index has a **`route` filter field** so the same query embedding lands in different rule corpora depending on the classifier output. This is the Adaptive Retrieval mechanism.
- **Collections:** `corpus_chunks`, `cases`, `lg_checkpoints`.

### AWS Bedrock

- **Where:** `src/llm.py` → `claude_bedrock()`
- **What:** the **drafting** call — the highest-stakes step in the pipeline. The user's claim letter is generated through Bedrock so it lives in our regulated cloud, not a third-party API.
- **Why it's meaningful:** drafting is where regulated content is produced. Putting it on Bedrock is a real architectural choice, not a tickbox.
- **Model:** `anthropic.claude-3-5-sonnet-20241022-v2:0` (or current Claude on Bedrock).

### Anthropic Claude (direct API)

- **Where:** `src/llm.py` → `claude_anthropic()`
- **What:** reranking call (relevance scoring 0–10) and fallback if Bedrock fails.

### Voyage AI

- **Where:** `src/embeddings.py`
- **What:** all embeddings — corpus chunks at seed time, queries at runtime.
- **Model:** `voyage-3` (1024 dims, cosine similarity).

### LangChain / LangGraph

- **Where:** `src/graph.py`
- **What:** orchestrates the 5-node graph (classify → select_route → retrieve → draft → persist) with `MongoDBSaver` checkpointer.
- **Why LangGraph not LangChain:** graph control flow with named nodes makes the demo legible — judges can see each node fire.

### LangSmith

- **Where:** env vars in `.env.example`; auto-traced via LangChain integration.
- **What:** end-to-end tracing of every run. Adds judging credibility (visible auditability) and helps debugging during the build.
- **Setup:** set `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT=duerecourse`.

### Fireworks AI

- **Where:** `src/llm.py` → `fireworks_classify()`
- **What:** the **classifier** node. A small fast model (Llama 3.1 8B Instruct) returns structured JSON: `{route, amount, channel, ...}` in <500ms. Sub-second routing improves the demo's perceived snappiness vs. one-LLM solutions.
- **Why this is the right partner pick:** classification is short and fast — perfect Fireworks fit. The drafting step needs Claude-quality reasoning, hence Bedrock. Mix of two LLM providers is itself a story we can tell judges.

## Stretch (only if H+3:15 has slack) — partly pre-wired

### ElevenLabs

- **Where:** `src/voice.py` (stub already exists), `src/cli.py` `ask --voice` flag (already wired). To activate: install `elevenlabs` from the `[voice]` extras, set `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` in `.env`, run `dr ask "..." --voice`.
- **What:** reads the drafted letter aloud for accessibility. Vulnerable consumers (target user persona) include people with low literacy, visual impairment, or cognitive load.
- **Why:** unlocks the **separately judged "Best Use of ElevenLabs" bonus prize** — 6 months of Scale tier per team member.
- **Remaining work:** smoke test the audio playback on the demo machine; tune the voice ID and model.
- **Implementation cost:** ~15 minutes given the existing stub.

### AWS S3 + presigned URLs

- **Where:** `src/export.py` (function `export_letter_to_s3()` already exists). Not yet wired into CLI.
- **What:** export the drafted letter as Markdown to S3 with a 24-hour presigned URL. The CLI prints the URL alongside the letter.
- **Why:** second AWS service strengthens "AWS used meaningfully". Real consumers can share the link with helpers.
- **Remaining work:** add an `--export` flag to `cli.py ask`; print the presigned URL in the footer; verify the IAM role has `s3:PutObject` on the bucket.
- **Implementation cost:** ~20 minutes.

### Replit

- **Where:** would need a `.replit` config + a thin runner script.
- **What:** a public Replit URL hosting a CLI playground for judges who try it themselves between rounds.
- **Why:** demo accessibility — judges can try novel inputs without us being there.
- **Implementation cost:** ~25 minutes (mostly env/secret wiring).

## Out of scope (mention in README "future" section)

### LiveKit

- **Why skipped:** voice-and-text-channel intake adds 60+ minutes of webrtc/auth wiring. ElevenLabs covers the accessibility angle on its own.
- **Future:** a phone-in hotline mode where a vulnerable consumer calls a number, describes their issue, and gets the letter posted.

### NVIDIA NemoClaw

- **Why skipped:** the open-source assistant stack is overkill for a 5-node graph and adds dependency surface.
- **Future:** could host a fully-offline edition for citizens-advice deployments without per-call API costs.

### Notion

- **Why skipped:** publishing cases to Notion adds an external write surface that's a privacy concern for sensitive consumer data.
- **Future:** advice-giver-facing dashboard for a CAB caseworker who handles 20+ cases/week.

## What to say in the pitch

> "DueRecourse uses MongoDB Atlas Vector Search as a route-filtered corpus engine, AWS Bedrock for the drafting step that touches regulated content, Voyage AI embeddings, Fireworks AI for sub-second classification, and LangGraph + LangSmith for traceable orchestration. Seven partners in the core pipeline, all earning their place."

## Validation checklist before submission

- [ ] MongoDB Atlas cluster live; vector index built; ≥25 chunks ingested
- [ ] AWS Bedrock IAM role has `bedrock:InvokeModel` on Anthropic Claude
- [ ] Anthropic API key valid
- [ ] Voyage AI key valid; embeddings stored in `corpus_chunks.embedding`
- [ ] Fireworks AI key valid; classifier returns valid JSON in <2s
- [ ] LangSmith project receiving traces
- [ ] All 3 demo scenarios pass `test_three_routes.py`
- [ ] README has theme banner, demo script, partner table
- [ ] DISCLAIMER appears in every CLI output
- [ ] Repo public on GitHub
- [ ] 60s Loom recorded and linked in submission
