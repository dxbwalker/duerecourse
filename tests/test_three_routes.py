"""Demo-path tests. One per scenario. If these pass, the demo works.

Run: `pytest -q`
"""

from __future__ import annotations

import pytest

# These tests require live partners (MongoDB/Voyage/Anthropic/Bedrock/Fireworks).
# Skip gracefully when env is not configured.
pytest.importorskip("pymongo")


def _run(scenario: str) -> dict:
    from src.graph import graph

    return graph().invoke(
        {"scenario": scenario, "case_id": f"test-{abs(hash(scenario)) % 10**8}"},
        config={"configurable": {"thread_id": f"test-{abs(hash(scenario)) % 10**8}"}},
    )


def test_visa_chargeback_route() -> None:
    state = _run("I paid £80 for headphones at a shop. They never arrived.")
    assert state["classification"]["route"] == "VISA_CB"
    assert state["retrieval_params"]["route"] == "visa"
    assert state["retrieval_params"]["k"] == 8
    assert state["retrieval_params"]["rerank"] is True
    assert state["retrieved"], "expected at least one retrieved chunk"
    assert state["letter"], "expected a drafted letter"


def test_psr_mrs_route() -> None:
    state = _run(
        "I sent £450 by bank transfer to a builder I found online. "
        "He took the money and disappeared."
    )
    assert state["classification"]["route"] == "PSR_MRS"
    assert state["retrieval_params"]["route"] == "mrs"
    assert state["retrieval_params"]["k"] == 6
    assert state["retrieved"]
    assert state["letter"]


def test_section_75_route() -> None:
    state = _run(
        "I bought a £2,000 holiday on my credit card. "
        "The travel company collapsed last week."
    )
    assert state["classification"]["route"] == "SECTION_75"
    assert state["retrieval_params"]["route"] == "s75"
    assert state["retrieval_params"]["k"] == 4
    assert state["retrieval_params"]["rerank"] is False
    assert state["retrieved"]
    assert state["letter"]
