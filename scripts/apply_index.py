"""Create the Atlas Vector Search index for corpus_chunks.embedding.

Idempotent: drops and recreates if the index already exists.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from pymongo.operations import SearchIndexModel
from rich.console import Console

from src import db

console = Console()

INDEX_DEF_PATH = Path(__file__).parent.parent / "infra" / "atlas_vector_index.json"


def main() -> int:
    with INDEX_DEF_PATH.open() as f:
        index_def = json.load(f)

    name = index_def["name"]
    chunks = db.corpus_chunks()
    database = chunks.database
    # Atlas refuses to attach a vector index to a namespace that does not exist yet.
    if "corpus_chunks" not in database.list_collection_names():
        database.create_collection("corpus_chunks")
        console.print("[dim]Created empty corpus_chunks (first run before seed).[/dim]")

    # Drop existing index with the same name (Atlas Search indexes are not
    # affected by `chunks.drop_indexes()` which only handles standard indexes)
    existing = list(chunks.list_search_indexes())
    if any(idx["name"] == name for idx in existing):
        console.print(f"[yellow]Dropping existing index '{name}'[/yellow]")
        chunks.drop_search_index(name)
        # Wait for drop to complete
        for _ in range(60):
            time.sleep(1)
            if not any(i["name"] == name for i in chunks.list_search_indexes()):
                break

    console.print(f"[cyan]Creating Atlas Vector Search index '{name}'[/cyan]")
    chunks.create_search_index(
        SearchIndexModel(
            name=name,
            type=index_def["type"],
            definition=index_def["definition"],
        )
    )

    console.print("[dim]Waiting for index to become queryable...[/dim]")
    for _ in range(120):
        time.sleep(2)
        idx = next(
            (i for i in chunks.list_search_indexes() if i["name"] == name),
            None,
        )
        if idx and idx.get("status") in ("READY", "STEADY"):
            console.print(f"[green]Index ready: {idx.get('status')}[/green]")
            return 0

    console.print("[yellow]Index created but did not reach READY in time. Check Atlas UI.[/yellow]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
