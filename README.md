# DueRecourse

> **Free, public-interest dispute navigator. The chargeback rules exist. We make them findable.**

**Hackathon:** MongoDB Agentic Evolution Hackathon, London, 2026-05-02
**Theme:** Adaptive Retrieval

---

## The problem

UK consumers lose recoverable money because the rules that protect them — **Visa & Mastercard chargeback rules**, **Section 75 of the Consumer Credit Act 1974**, the **PSR Mandatory Reimbursement Scheme** for APP fraud — are written for banks and lawyers, not for the people they protect. Victims of fraud, merchant collapse, goods-not-received, and APP scams either give up or file the wrong claim and lose their right of recourse.

## What DueRecourse does

You describe what happened in plain English. The agent:

1. **Classifies** the dispute (Visa CB, Mastercard CB, Section 75, PSR MRS, or unclear).
2. **Picks a retrieval strategy** for that route — different corpus slice, different `k`, different reranking decision. *This is the adaptive retrieval theme.*
3. **Retrieves** the controlling rule, reason code, deadline, and evidence list from MongoDB Atlas Vector Search.
4. **Drafts** a personalised claim letter on AWS Bedrock, citing the rules verbatim.
5. **Persists** the case to MongoDB with the next escalation step if the bank refuses.

## Demo

See [`DEMO.md`](DEMO.md) for the 60-second walkthrough. Three back-to-back scenarios — each takes a different retrieval path and produces a different letter.

**Screenshots (STEP 4):** capture the three commands above and save them as `docs/screenshots/demo-visa.png`, `demo-mrs.png`, and `demo-s75.png` — see [`docs/screenshots/README.md`](docs/screenshots/README.md). Uncomment the image lines in this section once the files exist.

<!-- ![Visa chargeback demo](docs/screenshots/demo-visa.png) -->
<!-- ![PSR MRS demo](docs/screenshots/demo-mrs.png) -->
<!-- ![Section 75 demo](docs/screenshots/demo-s75.png) -->

## How to run

```bash
uv sync
uv sync --extra dev   # optional: pytest + ruff
cp .env.example .env  # fill the keys
uv run python scripts/apply_index.py   # creates corpus_chunks + vector index if needed
uv run python scripts/seed_corpus.py
uv run python -m src.cli diag        # six partner checks (LangSmith row = API reachability)
uv run python -m src.cli ask "I paid £80 for headphones at a shop. They never arrived."
# or: `uv run dr ask "..."` after install
```

**Optional flags**

- **`--export`** — uploads the drafted letter to **S3** (`S3_BUCKET`, `S3_REGION`) and prints a **24h presigned** GET URL (second meaningful AWS integration).
- **`--voice`** — reads the letter via **ElevenLabs** (`uv sync --extra voice`, plus `ELEVENLABS_API_KEY` / `ELEVENLABS_VOICE_ID` in `.env`).

`pytest -q` needs live keys (full graph through Bedrock). If LangSmith run uploads return 403, tracing can be turned off with `LANGSMITH_TRACING=false` in `.env` until org permissions are fixed; the CLI lowers LangSmith log noise either way.

## Architecture in 6 sentences

A user's free-text scenario enters a 5-node LangGraph: classify, select_route, retrieve, draft, persist. Classification runs on Fireworks AI (default in `.env.example`: Llama 3.1 8B Instruct; use any **serverless chat** model your Fireworks account exposes — see `FIREWORKS_MODEL`). Retrieval is MongoDB Atlas Vector Search filtered by `route`, with Voyage AI embeddings; reranking decisions vary by route. Drafting runs on AWS Bedrock (Claude on Bedrock) so the highest-stakes step lives in our regulated cloud. The case, the trace, and the drafted letter persist to MongoDB. LangSmith captures traces when `LANGSMITH_TRACING=true` and the key has upload access.

## Partner stack

See [`PARTNERS.md`](PARTNERS.md) for the explicit partner-by-partner integration map.

| Partner | Where it's used |
|---|---|
| MongoDB Atlas + Vector Search | corpus storage, vector retrieval, case persistence |
| AWS Bedrock | drafting LLM (Claude on Bedrock) |
| Anthropic | direct Claude API for the second LLM hop / fallback |
| Voyage AI | embeddings (voyage-3, 1024d) |
| LangGraph | orchestration of the 5-node graph |
| LangSmith | end-to-end tracing |
| Fireworks AI | sub-second classifier (`FIREWORKS_MODEL`, JSON mode) |
| ElevenLabs *(stretch)* | `dr ask --voice` — letter readout (`uv sync --extra voice`) |
| AWS S3 *(stretch)* | `dr ask --export` — Markdown letter + 24h presigned URL |
| Replit *(stretch)* | public demo URL |

## Disclaimer

DueRecourse provides general information only. It is **not legal advice**. See [`DISCLAIMER.md`](DISCLAIMER.md).

## License

MIT — built for the public interest. Contributions welcome.
