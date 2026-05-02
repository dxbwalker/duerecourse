"""Brand kit and UI rendering — the "sexy" terminal layer.

All visual concerns live here so cli.py stays orchestration-only.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from rich.align import Align
from rich.box import HEAVY, ROUNDED
from rich.console import Console, Group
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule
from rich.spinner import Spinner
from rich.table import Table
from rich.text import Text

# ─────────────────────────────────────────────────────────────────────────
# BRAND
# ─────────────────────────────────────────────────────────────────────────

BRAND = "DUE · RECOURSE"
TAGLINE = "Consumer rights, made findable."

# Theme — high-contrast dark-friendly palette
PRIMARY = "#00D4AA"     # primary brand (cyan-green)
ACCENT = "#FF6B6B"      # accent / error
GOLD = "#FFD93D"        # highlight
MUTED = "#6C7A89"       # secondary text
SUCCESS = "#51CF66"
WARN = "#FFB454"
INK = "#E6E6E6"
BG = "#1A1B26"

# Route → colour mapping (the visual signature of "Adaptive Retrieval")
ROUTE_COLORS = {
    "VISA_CB":    "#1A1F71",   # Visa blue
    "MC_CB":      "#FF5F00",   # Mastercard orange
    "SECTION_75": "#7C4DFF",   # statute purple
    "PSR_MRS":    "#00BFA6",   # regulator teal
    "UNCLEAR":    MUTED,
}

ROUTE_GLYPH = {
    "VISA_CB":    "◆",
    "MC_CB":      "●",
    "SECTION_75": "§",
    "PSR_MRS":    "⚖",
    "UNCLEAR":    "?",
}

DISCLAIMER_LINE = (
    "[#6C7A89]Not legal advice. Always verify cited rules at the linked source. "
    "See DISCLAIMER.md.[/#6C7A89]"
)

# Per-node label shown during the live pipeline display
PIPELINE_STEPS: list[tuple[str, str]] = [
    ("classify",     "Classifying with Fireworks AI"),
    ("select_route", "Routing to corpus"),
    ("retrieve",     "Searching MongoDB Atlas Vector Search"),
    ("draft",        "Drafting letter on AWS Bedrock"),
    ("persist",      "Persisting case to MongoDB"),
]


# ─────────────────────────────────────────────────────────────────────────
# Banner
# ─────────────────────────────────────────────────────────────────────────


def banner() -> Panel:
    title = Text(f" ◆ {BRAND}", style=f"bold {PRIMARY}")
    sub = Text(TAGLINE, style=f"italic {MUTED}")
    inside = Group(title, sub)
    return Panel(
        inside,
        border_style=PRIMARY,
        box=HEAVY,
        padding=(0, 2),
        title=f"[{GOLD}]MongoDB Agentic Evolution Hackathon[/{GOLD}]",
        title_align="right",
        subtitle=f"[{MUTED}]Theme: Adaptive Retrieval[/{MUTED}]",
        subtitle_align="right",
    )


# ─────────────────────────────────────────────────────────────────────────
# Pipeline display — animates through the 5 node steps
# ─────────────────────────────────────────────────────────────────────────


class Pipeline:
    """Animated pipeline display tied to LangGraph's stream of node updates.

    Usage:
        with Pipeline(console) as pipe:
            for chunk in graph.stream(state, config, stream_mode="updates"):
                node = next(iter(chunk))
                pipe.complete(node, summary=...)
    """

    def __init__(self, console: Console) -> None:
        self.console = console
        self._statuses: dict[str, tuple[str, str]] = {
            key: ("pending", "") for key, _ in PIPELINE_STEPS
        }
        self._live: Live | None = None

    def _render(self) -> Panel:
        table = Table.grid(expand=True, padding=(0, 1))
        table.add_column(width=3)
        table.add_column(ratio=2)
        table.add_column(ratio=3, justify="right", style=MUTED)

        for key, label in PIPELINE_STEPS:
            status, summary = self._statuses[key]
            if status == "running":
                glyph = Spinner("dots", style=PRIMARY)
                label_text = Text(label, style=f"bold {PRIMARY}")
            elif status == "done":
                glyph = Text("✓", style=SUCCESS)
                label_text = Text(label, style=INK)
            elif status == "skip":
                glyph = Text("∼", style=MUTED)
                label_text = Text(label, style=MUTED)
            else:  # pending
                glyph = Text("·", style=MUTED)
                label_text = Text(label, style=MUTED)

            table.add_row(glyph, label_text, Text(summary or "", style=MUTED))

        return Panel(
            table,
            title=f"[{PRIMARY}]Pipeline[/{PRIMARY}]",
            border_style=PRIMARY,
            box=ROUNDED,
            padding=(0, 1),
        )

    def __enter__(self) -> "Pipeline":
        self._live = Live(self._render(), console=self.console, refresh_per_second=12)
        self._live.start()
        return self

    def __exit__(self, *exc) -> None:  # noqa: ANN001
        if self._live:
            self._live.update(self._render())
            self._live.stop()

    def start(self, node: str) -> None:
        if node in self._statuses:
            self._statuses[node] = ("running", "")
            if self._live:
                self._live.update(self._render())

    def complete(self, node: str, summary: str = "") -> None:
        if node in self._statuses:
            self._statuses[node] = ("done", summary)
            if self._live:
                self._live.update(self._render())


# ─────────────────────────────────────────────────────────────────────────
# Route badge + result panels
# ─────────────────────────────────────────────────────────────────────────


def route_badge(route_label: str) -> Text:
    color = ROUTE_COLORS.get(route_label, MUTED)
    glyph = ROUTE_GLYPH.get(route_label, "?")
    return Text(f" {glyph} {route_label} ", style=f"bold white on {color}")


def route_panel(classification: dict, params: dict) -> Panel:
    label = classification.get("route", "UNCLEAR")
    badge = route_badge(label)
    confidence = classification.get("confidence")
    reasoning = classification.get("reasoning", "")

    line1 = Text.assemble(
        badge,
        Text("  "),
        Text("corpus=", style=MUTED),
        Text(params.get("route", "?"), style=f"bold {INK}"),
        Text("  k=", style=MUTED),
        Text(str(params.get("k", "?")), style=f"bold {INK}"),
        Text("  rerank=", style=MUTED),
        Text("on" if params.get("rerank") else "off",
             style=f"bold {SUCCESS if params.get('rerank') else WARN}"),
    )
    if confidence is not None:
        line2 = Text(f"Confidence: {confidence}", style=GOLD)
    else:
        line2 = Text("")
    line3 = Text(f"“{reasoning}”", style=f"italic {MUTED}")

    inside = Group(line1, line2, line3)
    return Panel(
        inside,
        title=f"[{PRIMARY}]Route — Adaptive Retrieval[/{PRIMARY}]",
        border_style=ROUTE_COLORS.get(label, PRIMARY),
        box=ROUNDED,
        padding=(0, 1),
    )


def citations_panel(chunks: list[dict]) -> Panel:
    if not chunks:
        body = Text("(no chunks retrieved)", style=MUTED)
    else:
        rows = []
        for i, ch in enumerate(chunks, 1):
            number = Text(f"{i}. ", style=f"bold {GOLD}")
            title = Text(ch.get("title", ""), style=f"bold {INK}")
            section = Text(f"  {ch.get('section_ref', '')}", style=MUTED)
            url = Text(f"  ↗ {ch.get('url', '')}", style=f"underline {MUTED}")
            score = ch.get("score")
            score_text = Text(
                f"  · score={score:.3f}" if isinstance(score, float) else "",
                style=MUTED,
            )
            rows.append(Group(
                Text.assemble(number, title, section, score_text),
                url,
            ))
        body = Group(*rows)
    return Panel(
        body,
        title=f"[{PRIMARY}]Controlling rules[/{PRIMARY}]",
        border_style=ACCENT,
        box=ROUNDED,
        padding=(0, 1),
    )


def letter_panel(letter: str) -> Panel:
    return Panel(
        Markdown(letter or "_(no letter)_"),
        title=f"[{PRIMARY}]Drafted claim letter[/{PRIMARY}]",
        border_style=GOLD,
        box=ROUNDED,
        padding=(1, 2),
    )


def s3_export_panel(presigned_url: str) -> Panel:
    """Presigned GET URL for a letter uploaded as Markdown (stretch: AWS S3)."""
    body = Text(presigned_url, style=f"underline {MUTED}", overflow="fold")
    return Panel(
        body,
        title=f"[{GOLD}]Letter export — S3 (24h presigned URL)[/{GOLD}]",
        border_style=GOLD,
        box=ROUNDED,
        padding=(0, 1),
    )


def footer(case_id: str | None) -> Group:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    parts = []
    if case_id:
        parts.append(f"case_id: {case_id}")
    parts.append(BRAND)
    parts.append(ts)
    line = "  ·  ".join(parts)
    return Group(
        Rule(style=MUTED),
        Align.center(Text(line, style=MUTED)),
        Align.center(Text.from_markup(DISCLAIMER_LINE)),
    )


# ─────────────────────────────────────────────────────────────────────────
# Diagnostic table
# ─────────────────────────────────────────────────────────────────────────


def diag_table() -> Table:
    table = Table(
        title=f"[{PRIMARY}]Partner diagnostics[/{PRIMARY}]",
        title_style=f"bold {PRIMARY}",
        box=ROUNDED,
        border_style=PRIMARY,
        header_style=f"bold {GOLD}",
        show_lines=False,
    )
    table.add_column("Partner", style=f"bold {INK}", min_width=18)
    table.add_column("Check", style=MUTED)
    table.add_column("Result", min_width=24)
    return table


# ─────────────────────────────────────────────────────────────────────────
# Convenience renderers
# ─────────────────────────────────────────────────────────────────────────


@contextmanager
def render_screen(console: Console) -> Iterator[None]:
    """Print the banner + a thin rule. Use at the top of every command."""
    console.print()
    console.print(banner())
    console.print()
    yield
    console.print()
