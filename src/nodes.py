"""The 5 LangGraph nodes. All implemented.

Each node receives the graph state (a TypedDict) and returns a partial state update.
The graph runs them sequentially: classify → select_route → retrieve → draft → persist.

State shape (declared as a TypedDict below):
    scenario          str           — the user's plain-English description
    case_id           str           — UUID assigned at entry
    classification    dict          — Fireworks classifier output
    route             str           — corpus filter ("visa", "mc", "s75", "mrs", "*")
    retrieval_params  dict          — {route, k, rerank}
    retrieved         list[dict]    — top-K corpus chunks after retrieval (and rerank)
    letter            str           — the drafted claim letter

Edit with care — every node is on the demo path.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, TypedDict

from src import db, embeddings, llm, prompts


class State(TypedDict, total=False):
    scenario: str
    case_id: str
    classification: dict[str, Any]
    route: str
    retrieval_params: dict[str, Any]
    retrieved: list[dict[str, Any]]
    letter: str


# ─────────────────────────────────────────────────────────────────────────
# 1. classify — Fireworks AI
# ─────────────────────────────────────────────────────────────────────────


def classify(state: State) -> State:
    """Classify the scenario into a route. Uses Fireworks (Llama 3.1 8B Instruct).

    Returns: {"classification": {...}}
    """
    scenario = state["scenario"]
    result = llm.fireworks_classify(
        prompt=prompts.CLASSIFY_USER_TEMPLATE.format(scenario=scenario),
        system=prompts.CLASSIFY_SYSTEM,
    )
    return {"classification": result}


# ─────────────────────────────────────────────────────────────────────────
# 2. select_route — Pure mapping. No LLM.
# ─────────────────────────────────────────────────────────────────────────

ROUTE_MAP: dict[str, dict[str, Any]] = {
    "VISA_CB":    {"route": "visa", "k": 8, "rerank": True},
    "MC_CB":      {"route": "mc",   "k": 8, "rerank": True},
    "SECTION_75": {"route": "s75",  "k": 4, "rerank": False},
    "PSR_MRS":    {"route": "mrs",  "k": 6, "rerank": True},
    "UNCLEAR":    {"route": "*",    "k": 12, "rerank": True},  # fan out, then top-K
}


def select_route(state: State) -> State:
    """Map the classifier output to retrieval parameters.

    Returns: {"route": str, "retrieval_params": dict}
    """
    classification = state["classification"]
    route_label = classification["route"]
    params = ROUTE_MAP.get(route_label, ROUTE_MAP["UNCLEAR"])
    return {"route": params["route"], "retrieval_params": params}


# ─────────────────────────────────────────────────────────────────────────
# 3. retrieve — MongoDB Atlas Vector Search + optional rerank
# ─────────────────────────────────────────────────────────────────────────


def retrieve(state: State) -> State:
    """Vector-search the corpus using the route filter, then optionally rerank.

    Returns: {"retrieved": list[dict]}
    """
    scenario = state["scenario"]
    params = state["retrieval_params"]
    route = params["route"]
    k = params["k"]
    rerank = params["rerank"]

    query_vec = embeddings.embed(scenario)

    pipeline: list[dict[str, Any]] = [
        {
            "$vectorSearch": {
                "index": "corpus_chunks_vector",
                "path": "embedding",
                "queryVector": query_vec,
                "numCandidates": max(50, k * 5),
                "limit": k,
            }
        },
        {
            "$project": {
                "_id": 0,
                "route": 1,
                "title": 1,
                "section_ref": 1,
                "url": 1,
                "text": 1,
                "tags": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]

    # Add the route filter unless we're fanning out
    if route != "*":
        pipeline[0]["$vectorSearch"]["filter"] = {"route": {"$eq": route}}

    chunks = list(db.corpus_chunks().aggregate(pipeline))

    if rerank and chunks:
        scored = []
        for ch in chunks:
            score_str = llm.claude_anthropic(
                prompts.RERANK_USER_TEMPLATE.format(
                    scenario=scenario,
                    title=ch["title"],
                    section_ref=ch["section_ref"],
                    text=ch["text"],
                ),
                system=prompts.RERANK_SYSTEM,
                max_tokens=10,
            )
            try:
                rerank_score = int(score_str.strip().split()[0])
            except (ValueError, IndexError):
                rerank_score = 0
            scored.append((rerank_score, ch))
        scored.sort(key=lambda x: x[0], reverse=True)
        chunks = [c for _, c in scored[:5]]

    return {"retrieved": chunks}


# ─────────────────────────────────────────────────────────────────────────
# 4. draft — AWS Bedrock (Claude on Bedrock)
# ─────────────────────────────────────────────────────────────────────────


def draft(state: State) -> State:
    """Draft the claim letter on AWS Bedrock, citing the retrieved rules.

    Returns: {"letter": str}
    """
    scenario = state["scenario"]
    classification = state["classification"]
    chunks = state["retrieved"]

    chunks_block = prompts.chunks_to_block(chunks)
    user_prompt = prompts.DRAFT_USER_TEMPLATE.format(
        scenario=scenario,
        route=classification["route"],
        reasoning=classification.get("reasoning", ""),
        fields_json=json.dumps(classification.get("fields", {}), indent=2),
        chunks_block=chunks_block,
    )

    letter = llm.claude_bedrock(
        prompt=user_prompt,
        system=prompts.DRAFT_SYSTEM,
        max_tokens=2048,
        temperature=0.2,
    )

    return {"letter": letter}


# ─────────────────────────────────────────────────────────────────────────
# 5. persist — write the case to MongoDB
# ─────────────────────────────────────────────────────────────────────────


def persist(state: State) -> State:
    """Persist the case. Returns the case_id."""
    case_id = state.get("case_id") or str(uuid.uuid4())
    doc = {
        "case_id": case_id,
        "scenario": state["scenario"],
        "classification": state.get("classification"),
        "route": state.get("route"),
        "retrieval_params": state.get("retrieval_params"),
        "retrieved": state.get("retrieved"),
        "letter": state.get("letter"),
    }
    db.cases().insert_one(doc)
    return {"case_id": case_id}
