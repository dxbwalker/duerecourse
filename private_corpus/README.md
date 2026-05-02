# private_corpus/

This directory is **gitignored**. It exists for local-only ingestion of proprietary documentation that cannot ship in a public repo.

If you have access to internal PSP / scheme operations docs (e.g. SmartVista FE/BO/CBS specs, ISO 8583 specs, Visa/MC scheme implementation guides), you can drop them here for **private testing only** — they will never be pushed to GitHub thanks to `.gitignore`.

## Future use (post-hackathon)

A `--private` flag could be added to `dr ask` that ingests this folder as an additional corpus slice with a `private=true` filter on the vector index. The public mode of DueRecourse would never query this slice; only an authenticated operator running locally would.

## Hackathon scope

For the 2026-05-02 build, this directory stays empty. The corpus we ship is built entirely from public-domain sources listed in `CORPUS_PUBLIC_SOURCES.md`.
