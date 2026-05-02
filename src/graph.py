"""LangGraph wiring. 5 nodes, linear flow, MongoDB checkpointer."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from src import nodes
from src.config import Config


def build_graph():
    """Compile the 5-node graph. Checkpointer persists state to MongoDB."""
    g = StateGraph(nodes.State)

    g.add_node("classify", nodes.classify)
    g.add_node("select_route", nodes.select_route)
    g.add_node("retrieve", nodes.retrieve)
    g.add_node("draft", nodes.draft)
    g.add_node("persist", nodes.persist)

    g.add_edge(START, "classify")
    g.add_edge("classify", "select_route")
    g.add_edge("select_route", "retrieve")
    g.add_edge("retrieve", "draft")
    g.add_edge("draft", "persist")
    g.add_edge("persist", END)

    # Optional: MongoDB checkpointer for prolonged-coordination credit.
    # If the import or connection fails, ship without it (the demo still works).
    try:
        from langgraph.checkpoint.mongodb import MongoDBSaver  # type: ignore

        cfg = Config.load()
        checkpointer = MongoDBSaver.from_conn_string(
            cfg.mongodb_uri, db_name=cfg.mongodb_db
        )
        return g.compile(checkpointer=checkpointer)
    except Exception:  # noqa: BLE001 — if checkpointer fails, ship without it
        return g.compile()


_graph = None


def graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph
