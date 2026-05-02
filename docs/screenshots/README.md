# README screenshots

Add three full-terminal captures (font ≥18pt, dark theme) after running from repo root with a working `.env`:

| File | Scenario | Command |
|------|----------|---------|
| `ask1.png` | Visa chargeback | `uv run python -m src.cli ask "I paid £80 for headphones at a shop. They never arrived."` |
| `ask2.png` | PSR MRS / APP fraud | `uv run python -m src.cli ask "I sent £450 by bank transfer to a builder I found online. He took the money and disappeared."` |
| `ask3.png` | Section 75 | `uv run python -m src.cli ask "I bought a £2,000 holiday on my credit card. The travel company collapsed last week."` |

Use **PNG** and these exact names so [`README.md`](../../README.md) image links resolve. If you saved as `ask1` with no extension, rename to `ask1.png` (same for 2 and 3).

Then reference them from the root [`README.md`](../../README.md) Demo section so judges see all three routes without running the CLI.
