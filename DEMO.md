# DueRecourse — 60-second demo

## Setup (offscreen, before recording)

```bash
uv sync
cp .env.example .env       # all keys filled
uv run python scripts/apply_index.py
uv run python scripts/seed_corpus.py
uv run python -m src.cli diag     # all green
```

## On screen

### [0:00 — 0:05] Title

> "DueRecourse. The chargeback rules that protect consumers exist. We just made them findable.
> Theme: Adaptive Retrieval."

### [0:05 — 0:20] Scenario 1 — Visa chargeback (goods not received)

```bash
$ uv run python -m src.cli ask "I paid £80 for headphones at a shop. They never arrived."
# Optional: same command with `--export` (S3 presigned URL) or `--voice` (ElevenLabs).
```

What the judges see:

- **Route panel:** `VISA_CB · k=8 · rerank=on`
- **Citations panel:** Visa reason code 13.1 (Merchandise/Services Not Received), 120-day deadline, evidence list
- **Letter panel:** drafted bank dispute letter naming the reason code, deadline, and ask

### [0:20 — 0:35] Scenario 2 — APP fraud (PSR Mandatory Reimbursement)

```bash
$ python -m src.cli ask "I sent £450 by bank transfer to a builder I found online. He took the money and disappeared."
```

What changes:

- **Route panel:** `PSR_MRS · k=6 · rerank=on` *(notice — different route, different k)*
- **Citations panel:** PSR Specific Direction 20, sending-bank reimbursement, 5-day rule, FOS escalation
- **Letter panel:** drafted MRS claim to the sending bank, plus FOS Stage 2 footnote

### [0:35 — 0:50] Scenario 3 — Section 75 (credit-card-protected purchase)

```bash
$ python -m src.cli ask "I bought a £2,000 holiday on my credit card. The travel company collapsed last week."
```

What changes again:

- **Route panel:** `SECTION_75 · k=4 · rerank=off` *(notice — third route, no reranking, smaller k)*
- **Citations panel:** Section 75 Consumer Credit Act 1974, joint-and-several liability, £100–£30k
- **Letter panel:** drafted s75 claim to the card issuer

### [0:50 — 0:60] Close

> "Three claims. Three corpora. One agent.
> Free. Public. MongoDB Atlas + AWS Bedrock + Voyage AI + Fireworks + LangGraph + LangSmith.
> The retrieval adapted — and so did the recourse."

## Recording notes

- Record at 1920×1080. Terminal font ≥ 18pt.
- Have all three commands queued in shell history (`Ctrl+R` ready) so transitions are crisp.
- The route panel must be visually distinct between scenarios. If it looks the same, the theme is invisible. **Cut anything else before cutting this.**
- Don't read the letter — let it render; the judges will read the panel themselves.

## Backup plan (if something flakes live)

If a scenario fails on stage:

1. Show the cached output from MongoDB: `python -m src.cli show <case-id>`
2. Explain: "Every case is persisted; here's the trace from a clean run".
3. Move to the next scenario.

The trace in MongoDB is the safety net.
