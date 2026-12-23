# Running AEGIS AI

[Project overview](../README.md) · [Architecture](architecture.md) · [Evaluation](evaluation.md)

## Offline dashboard

Open `dist/AEGIS_AI.html` in Chrome or Edge. The HTML file contains the data, styles, and browser engine. Test an upload with [`sample_policy.txt`](../data/samples/sample_policy.txt). The offline UI can screen text, compare retrieval methods and export CSV reports. It keeps edits in memory, not in a database.

## Local server

Run commands from the repository root using Python 3.10 or newer. The base server needs only Python's standard library.

```bash
python run.py
```

The server binds to [127.0.0.1:8765](http://127.0.0.1:8765). Use `python run.py --no-browser` to skip opening a tab, or double-click `START_WINDOWS.bat` on Windows. Stop the server with `Ctrl+C`.

| Optional feature | Setup |
| --- | --- |
| Text-based PDF ingestion | Run `python -m pip install pypdf` before starting the server. Scans require separate OCR. |
| Neural retrieval | Run `python -m pip install -r requirements-rag.txt`, restart the server, and select Neural RAG in the retrieval lab. The first MiniLM download needs network access. |
| Evidence-based explanations | Run `python -m pip install requests`. Copy `.env.example` to `.env`, set `GROQ_API_KEY` and `GROQ_MODEL` using an [active Groq model](https://console.groq.com/docs/models), then restart. |

The browser asks for consent before sending text and selected evidence to Groq. Keep `.env` local. Never put API keys, real company policies, or private reports in version control. Citation checks restrict the IDs a response can cite but cannot guarantee the explanation is correct.

## Notebook

The [executed notebook](../notebooks/AEGIS_AI.ipynb) preserves the supplied Colab run from 23 December 2026. Its recorded configuration enables `USE_NEURAL` and `RUN_GROQ`. To run the local LSA experiment without calling external models, set **both flags to `False`** before executing the cells. The first cell may install missing libraries. Keep the optional document upload disabled when using only the synthetic examples.

`python scripts/build_notebook.py` creates an unexecuted version with both flags off. **Run it in a separate working copy** to avoid replacing the recorded notebook and its outputs.

## Rebuild and verify

Use Python and Node.js 18 or newer. No `npm install` step is required. The build reads `src/bundle.json` to load the browser modules in the same order as the UI test.

```bash
python -m pip install -r requirements-build.txt pypdf
python scripts/build_index.py
python scripts/build_app.py
npm test
python -m unittest discover -s tests -p "test_*.py"
```

When only the interface or browser logic changes, rebuilding the app is enough. Rebuild the index first when you modify the source datasets. Do not edit `dist/AEGIS_AI.html` by hand.

## Optional live checks

```bash
python scripts/verify_integrations.py --neural --groq
```

This command downloads or loads the neural model and sends a synthetic example to Groq. Use only the flag for the service you intend to test. Windows helpers are in [`scripts/windows/`](../scripts/windows/). The normal unit tests use a mock transport rather than a live Groq request.
