# Engineering architecture

## Layers

| Layer | Responsibility |
|---|---|
| `src/core/text.js` | Shared Arabic text normalization and tokenization |
| `src/core/retrieval.js` | TF-IDF, cosine, BM25, LSA projection, RRF and weighted reranking |
| `src/core/screening.js` | Bounded comparisons; evidence requirement; review priority |
| `src/core/evaluation.js` | Hit@1, Hit@3, MRR, abstention, and timings |
| `src/core/engine.js` | Compose retrieval, screening and evaluation into one interface |
| `src/frontend/` | Presentation, interactions, report export and evidence display |
| `src/backend/config.py` | Environment, configuration and root paths |
| `src/backend/knowledge.py` | Canonical reference lookup |
| `src/backend/generation.py` | Groq request, prompt, evidence and JSON/citation validation |
| `src/backend/server.py` | Local HTTP routes |
| `scripts/` | Repeatable build tasks |

The client-side core deliberately runs offline to make the demo reproducible. Generation is isolated on a loopback-only HTTP server so API credentials never appear in client code.

## Data flow

1. `scripts/build_index.py` reads the three separate source datasets.
2. TF-IDF and Truncated SVD fit a local LSA model on the reference corpus, not evaluation queries.
3. The prebuilt data and the retrieval modules are combined into `dist/AEGIS_AI.html` by `scripts/build_app.py`.
4. Incoming policy text is retrieved against reference summaries; bounded comparisons require the relevant source article to be present.
5. If configured and consented, the generation API receives the query and selected reference IDs and resolves canonical evidence server-side.
6. The backend validates the model's JSON shape and that returned citation IDs are a subset of retrieved references. This is not a guarantee that all claims are actually supported.

The source code is maintained separately from the reproducible bundled build in `dist/`.

## Current boundaries

No persistent audit database, login, OCR, or legal certification is implemented. The optional neural pipeline uses an in-memory ChromaDB index and multilingual MiniLM; live model execution remains unverified in this environment. Session edits are exported as CSV rather than saved to a database. The prototype is suitable for a local demonstration, not a production legal system.

## Optional Python RAG pipeline

- `src/rag/retrieval.py`: parent/child vector stores, neural or explicitly selected local LSA, BM25 and RRF.
- `src/rag/screening.py`: equivalent bounded policy rules for notebook experiments.
- `src/rag/documents.py`: local PDF/TXT extraction and clause splitting.
- `src/backend/retrieval_api.py`: lazy initialization for the web interface, no silent substitution of neural model.
- `notebooks/AEGIS_AI.ipynb`: self-contained executable Python walk-through.

## Browser modules

The offline build concatenates classic scripts in the order defined by [`src/bundle.json`](../src/bundle.json). The UI smoke test reads that same manifest. This lets a locally opened HTML file run without a module server. The [feature modules](../src/frontend/modules/) share the page's engine instance and session state.

| Files | Responsibility |
| --- | --- |
| `state.js`, `dashboard.js` | Shared state, navigation, counts, filters and review log |
| `audit.js`, `evidence.js` | Policy checks, evidence cards and opt-in explanations |
| `search.js`, `references.js` | Retrieval comparison and source browsing |
| `documents.js`, `export.js` | TXT/PDF ingestion and CSV download |
| `api.js`, `neural.js` | Local server status, request handling and neural retrieval |

[`app.js`](../src/frontend/app.js) initializes the overview, benchmark and source library after the modules load.
