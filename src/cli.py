"""DueRecourse CLI. `dr ask`, `dr diag`, `dr show`. UI lives in ui.py."""

from __future__ import annotations

import logging
import os
import time
import uuid

import click
from rich.console import Console

from src import ui

console = Console()

# LangSmith multipart 403s are noisy during demos while tracing stays on; keep logs usable.
for _logger_name in (
    "langsmith",
    "langsmith.client",
    "langchain_core.tracers.langchain",
):
    logging.getLogger(_logger_name).setLevel(logging.ERROR)


def _setup_langsmith() -> None:
    """If LANGSMITH_TRACING is enabled, set the env vars LangChain expects."""
    from src.config import Config

    cfg = Config.load()
    if cfg.langsmith_tracing:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = cfg.langsmith_project


@click.group()
def main() -> None:
    """DueRecourse — free, public-interest dispute navigator."""


# ─────────────────────────────────────────────────────────────────────────
# diag — verify every partner is alive
# ─────────────────────────────────────────────────────────────────────────


@main.command()
def diag() -> None:
    """Verify every partner integration is alive."""
    from src import db, embeddings, llm

    with ui.render_screen(console):
        table = ui.diag_table()

        checks = [
            ("MongoDB Atlas", "ping",            db.ping),
            ("Voyage AI",     "embed",           embeddings.diag),
            ("Anthropic",     "messages.create", llm.diag_anthropic),
            ("AWS Bedrock",   "invoke_model",    llm.diag_bedrock),
            ("Fireworks AI",  "json_object",     llm.diag_fireworks),
            ("LangSmith",     "client.info",     llm.diag_langsmith),
        ]

        for partner, name, fn in checks:
            try:
                t0 = time.perf_counter()
                result = fn()
                dt_ms = int((time.perf_counter() - t0) * 1000)
                # LangSmith returns "tracing disabled" when opt-in is off — that's
                # not a failure, just not active. Render it yellow.
                if isinstance(result, str) and "disabled" in result.lower():
                    table.add_row(
                        partner,
                        name,
                        f"[{ui.WARN}]∼ {result}[/{ui.WARN}]",
                    )
                else:
                    table.add_row(
                        partner,
                        name,
                        f"[{ui.SUCCESS}]✓ {result} ({dt_ms}ms)[/{ui.SUCCESS}]",
                    )
            except Exception as exc:  # noqa: BLE001
                table.add_row(
                    partner,
                    name,
                    f"[{ui.ACCENT}]✗ {exc}[/{ui.ACCENT}]",
                )

        console.print(table)
        console.print(ui.footer(case_id=None))


# ─────────────────────────────────────────────────────────────────────────
# ask — run the full graph with live pipeline animation
# ─────────────────────────────────────────────────────────────────────────


@main.command()
@click.argument("scenario", nargs=-1, required=True)
@click.option("--voice", is_flag=True, help="Read the letter aloud (ElevenLabs, stretch).")
@click.option(
    "--export",
    "export_letter",
    is_flag=True,
    help="Upload the letter to S3 and print a 24h presigned URL (needs S3_BUCKET in .env).",
)
def ask(scenario: tuple[str, ...], voice: bool, export_letter: bool) -> None:
    """Process a plain-English dispute scenario through the full graph."""
    _setup_langsmith()

    from src.graph import graph

    text = " ".join(scenario).strip()
    if not text:
        console.print(f"[{ui.ACCENT}]Provide a scenario.[/{ui.ACCENT}]")
        return

    case_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": case_id}}
    initial_state = {"scenario": text, "case_id": case_id}

    with ui.render_screen(console):
        # Show the scenario in a quoted block before the pipeline starts
        console.print(f"  [italic {ui.MUTED}]“{text}”[/italic {ui.MUTED}]")
        console.print()

        # Stream node updates and animate the pipeline display
        final_state: dict = dict(initial_state)
        with ui.Pipeline(console) as pipe:
            # Mark the first node running before we get the first update
            pipe.start("classify")
            try:
                for chunk in graph().stream(
                    initial_state, config=config, stream_mode="updates"
                ):
                    # `chunk` is {node_name: state_update}
                    for node_name, update in chunk.items():
                        if isinstance(update, dict):
                            final_state.update(update)
                        summary = _summarise_node(node_name, final_state)
                        pipe.complete(node_name, summary=summary)
                        # Pre-light the next node so the user feels motion
                        next_node = _next_node(node_name)
                        if next_node:
                            pipe.start(next_node)
            except Exception as exc:  # noqa: BLE001
                console.print(f"\n[{ui.ACCENT}]Pipeline failed: {exc}[/{ui.ACCENT}]")
                return

        console.print()

        # Final result panels
        console.print(ui.route_panel(
            final_state.get("classification", {}),
            final_state.get("retrieval_params", {}),
        ))
        console.print()
        console.print(ui.citations_panel(final_state.get("retrieved", [])))
        console.print()
        console.print(ui.letter_panel(final_state.get("letter", "")))
        if export_letter:
            try:
                from src.export import export_letter_to_s3

                cid = str(final_state.get("case_id") or case_id)
                letter = final_state.get("letter") or ""
                url = export_letter_to_s3(cid, letter)
                console.print()
                console.print(ui.s3_export_panel(url))
            except Exception as exc:  # noqa: BLE001
                console.print()
                console.print(f"[{ui.WARN}]S3 export: {exc}[/{ui.WARN}]")
        console.print()
        console.print(ui.footer(case_id=final_state.get("case_id")))

    # Stretch — voice readout
    if voice:
        try:
            from src.voice import speak  # type: ignore

            speak(final_state.get("letter", ""))
        except Exception as exc:  # noqa: BLE001
            console.print(f"[{ui.WARN}]Voice unavailable: {exc}[/{ui.WARN}]")


def _summarise_node(node: str, state: dict) -> str:
    """One-line summary shown next to a completed node."""
    if node == "classify":
        c = state.get("classification") or {}
        return f"→ {c.get('route', '?')} ({c.get('confidence', '?')})"
    if node == "select_route":
        p = state.get("retrieval_params") or {}
        return f"corpus={p.get('route')}  k={p.get('k')}  rerank={p.get('rerank')}"
    if node == "retrieve":
        rs = state.get("retrieved") or []
        return f"{len(rs)} rule chunk(s)"
    if node == "draft":
        letter = state.get("letter") or ""
        return f"{len(letter.split())} words"
    if node == "persist":
        return f"case {str(state.get('case_id', ''))[:8]}…"
    return ""


def _next_node(node: str) -> str | None:
    order = ["classify", "select_route", "retrieve", "draft", "persist"]
    try:
        i = order.index(node)
    except ValueError:
        return None
    return order[i + 1] if i + 1 < len(order) else None


# ─────────────────────────────────────────────────────────────────────────
# show — render a previously-persisted case
# ─────────────────────────────────────────────────────────────────────────


@main.command()
@click.argument("case_id")
def show(case_id: str) -> None:
    """Render a previously-persisted case from MongoDB."""
    from src import db

    doc = db.cases().find_one({"case_id": case_id})

    with ui.render_screen(console):
        if not doc:
            console.print(f"[{ui.ACCENT}]Case not found: {case_id}[/{ui.ACCENT}]")
            return

        console.print(ui.route_panel(
            doc.get("classification", {}),
            doc.get("retrieval_params", {}),
        ))
        console.print()
        console.print(ui.citations_panel(doc.get("retrieved", [])))
        console.print()
        console.print(ui.letter_panel(doc.get("letter", "")))
        console.print(ui.footer(case_id=doc.get("case_id")))


if __name__ == "__main__":
    main()
