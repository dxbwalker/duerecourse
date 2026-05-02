# Cursor Context — DueRecourse

This file is the canonical brief. Treat it as the source of truth for scope, theme, stack, and time budget. If anything in `.cursor/rules/*.mdc` conflicts with this file, this file wins.

---

## Hackathon

- **Event:** MongoDB Agentic Evolution Hackathon, London
- **Date:** 2026-05-02
- **Submission deadline:** 17:00 (we have 4 hours from kick-off of this build)
- **Repo:** must be public on GitHub by 17:00
- **Theme:** Adaptive Retrieval (one of three required themes; must be obvious in first 15s of demo)

## Project — DueRecourse

A free, public-interest dispute navigator. Plain-English complaint in → drafted claim letter out, with the right scheme rule, reason code, deadline, and escalation path.

### Required themes (judges' brief)

> *Adaptive Retrieval — Create an agentic retrieval system that actively fetches from various resources (databases, search indices, multimodal sources, websites, etc.): modifying query approaches, altering chunking, reordering results based on input.*

We satisfy this by routing each query to a **different corpus slice** with **different retrieval parameters** based on classification.

## Hard constraints

- All code is NEW today. No prior work copied in.
- MongoDB Atlas + AWS both used **meaningfully** (not as superficial cloud window-dressing).
- Public repo. **DO NOT** ingest any PDFs from `/Users/ddadmin/Downloads/Projects/docs` — those are proprietary. Only public-domain sources go in `corpus_chunks`.
- This is **not legal advice**. Every output ends with the disclaimer.
- Banned categories from the hackathon brief do not apply (this is fintech infra/consumer rights, not advisor/screener).

## The 5-node graph

```
INPUT (free-text scenario)
   ↓
[1] classify        → Fireworks AI (Llama 3.1 8B). Returns route + structured fields.
   ↓
[2] select_route    → Maps classification to retrieval params:
                        VISA_CB    → route="visa", k=8, rerank=on
                        MC_CB      → route="mc",   k=8, rerank=on
                        SECTION_75 → route="s75",  k=4, rerank=off
                        PSR_MRS    → route="mrs",  k=6, rerank=on
                        UNCLEAR    → fan out to all routes
   ↓
[3] retrieve        → Voyage embed + Atlas $vectorSearch with route filter.
                      If rerank: Anthropic Claude scores 0-10, keep top 5.
   ↓
[4] draft           → AWS Bedrock (Claude on Bedrock) drafts the letter
                      with retrieved rules cited verbatim.
   ↓
[5] persist         → Write case to MongoDB. Print case URL.
   ↓
OUTPUT (route panel + citations panel + letter panel + disclaimer)
```

## Time budget — 4 hours, hard

The scaffold (CLI, nodes, graph, prompts, brand kit, starter corpus) is already written. Time is spent verifying, expanding the corpus, and shipping.

| Window | Goal |
|---|---|
| H+0 → H+0:30 | `uv sync`. Verify `.env`. Run `apply_index.py` and `seed_corpus.py` (starter ~12 chunks). `dr diag` — every partner row green (or yellow for LangSmith if tracing disabled). |
| H+0:30 → H+1:30 | End-to-end smoke: run all three demo scenarios from DEMO.md via `dr ask`. Verify pipeline animation, route badge colour, citations, drafted letter, disclaimer. Fix any node-level failures at root cause. |
| H+1:30 → H+2:30 | Corpus expansion from ~12 → 25–40 chunks across visa, mc, s75, mrs, fos, common. Use only the public-domain sources in `CORPUS_PUBLIC_SOURCES.md`. Re-run smoke after every ~5 chunks. |
| H+2:30 → H+3:15 | `pytest -q` green for `test_three_routes.py`. Polish: README current, screenshots captured, every output ends with the disclaimer footer. |
| H+3:15 → H+4 | Stretch (only if margin): ElevenLabs voice, AWS S3 export, Replit. Record the 60-second Loom. `git init` + push to a NEW public GitHub repo. Submit. |

### Cutpoints

- **At H+1:30**, if smoke fails because reranking is too slow or Bedrock is fighting you: drop reranking and Bedrock; use Anthropic for everything. Mention Bedrock as configured in README.
- **At H+3:00**, if `draft` isn't producing usable letters: hardcode a templated letter using the top retrieved chunk verbatim. Theme survives.
- **At H+3:30**, no stretch features. Stop. Polish + record + submit.

## Stack — DO NOT DEVIATE

- Python 3.12, **uv**
- **LangGraph** for the 5-node graph
- **MongoDB Atlas** with **Atlas Vector Search**, filter on `route`
- **Voyage AI** embeddings (voyage-3, 1024d, cosine)
- **Anthropic** Claude (direct API)
- **AWS Bedrock** for the drafting call (this is the meaningful AWS usage)
- **Fireworks AI** for the classifier (Llama 3.1 8B Instruct, JSON mode)
- **LangSmith** for tracing
- `rich` for CLI output
- **NO** frontend, **NO** FastAPI, **NO** Docker

## Repo layout

```
/
├── README.md
├── CONTEXT.md                   # ← this file
├── DEMO.md                      # 60-second walkthrough verbatim
├── DISCLAIMER.md                # not legal advice
├── PARTNERS.md                  # partner-by-partner integration map
├── CORPUS_PUBLIC_SOURCES.md     # provenance for every public-domain chunk
├── pyproject.toml
├── .env.example
├── .gitignore
├── .cursor/rules/
│   ├── hackathon.mdc
│   ├── stack.mdc
│   ├── partners.mdc
│   └── ui.mdc                   # UI is a protected concern — see this file
├── infra/
│   └── atlas_vector_index.json  # vector index def with route filter
├── scripts/
│   ├── seed_corpus.py           # 25-40 hand-curated chunks
│   └── apply_index.py
├── src/
│   ├── config.py                # env loading
│   ├── db.py                    # MongoDB client
│   ├── llm.py                   # Anthropic + Bedrock + Fireworks providers
│   ├── embeddings.py            # Voyage wrapper
│   ├── prompts.py               # classify + draft templates
│   ├── nodes.py                 # the 5 node functions
│   ├── graph.py                 # LangGraph wiring
│   └── cli.py                   # `dr ask` and `dr diag`
├── tests/
│   └── test_three_routes.py     # one per demo scenario
└── private_corpus/              # gitignored; for local-only proprietary docs
    └── README.md
```

## Working agreement with Cursor

- Commit at every milestone with conventional commits (`feat:`, `fix:`, `chore:`).
- After every milestone, run `python -m src.cli diag` and the test suite. If red, stop and fix.
- Do NOT add features the brief doesn't ask for. No "while I'm here" cleanup.
- Do NOT add abstractions for hypothetical future needs.
- If a library would take >10 minutes to wire up, propose a 30-line hand-rolled alternative.
- Errors on the demo path: fix root cause. Errors off the demo path: log and move on.
- Every CLI output ends with the disclaimer footer.

## Start here

The scaffold (CLI, nodes, graph, prompts, brand kit) is already written. Verification is the first task, not implementation.

1. `uv sync` — install dependencies.
2. Verify a `.env` file exists with all required keys (copy from `.env.example` if needed; do **not** invent values).
3. `python scripts/apply_index.py` — wait for the index to reach `READY`/`STEADY`.
4. `python scripts/seed_corpus.py` — embed and insert the starter corpus (~12 chunks).
5. `python -m src.cli diag` — every row green (or yellow for LangSmith if `LANGSMITH_TRACING=false`).
6. `python -m src.cli ask "I paid £80 for headphones at a shop. They never arrived."` — first true end-to-end pipeline check. Pipeline animation should run; route badge should be `VISA_CB` (blue); citations panel should show ≥3 chunks; letter panel should render.
7. Stop and show me the output before expanding the corpus.
