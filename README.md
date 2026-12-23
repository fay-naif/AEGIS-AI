# AEGIS AI | فحص السياسات والامتثال

[العربية](README_AR.md) · [Full demo](docs/media/AEGIS-AI-demo.mp4) · [Research notebook](notebooks/AEGIS_AI.ipynb) · [Evaluation](docs/evaluation.md)

**AEGIS AI** helps reviewers compare Arabic workplace policies with selected Saudi Labor Law references. It highlights clauses that may need attention, shows the source behind each check, and leaves uncertain cases for human review.

![Python](https://img.shields.io/badge/Python-0b1730?style=for-the-badge&logo=python&logoColor=ffda5b) ![JavaScript](https://img.shields.io/badge/JavaScript-0b1730?style=for-the-badge&logo=javascript) ![Jupyter](https://img.shields.io/badge/Jupyter-0b1730?style=for-the-badge&logo=jupyter) ![scikit-learn](https://img.shields.io/badge/scikit--learn-0b1730?style=for-the-badge&logo=scikitlearn) ![ChromaDB](https://img.shields.io/badge/ChromaDB-0b1730?style=for-the-badge)

## Project demo

[![Animated preview of the Arabic dashboard, policy screening and retrieval comparison. Open the full recording.](docs/media/preview.gif)](docs/media/AEGIS-AI-demo.mp4)

**[Watch the full walkthrough · 1:41](docs/media/AEGIS-AI-demo.mp4)** · [Download MP4](docs/media/AEGIS-AI-demo.mp4?raw=true)

The recording follows a review from the dashboard to an individual policy, then compares retrieval methods and opens the reference library. The dashboard works offline. The recording also shows an optional Groq configuration.

## Try a policy

Download and extract the repository, then open [`dist/AEGIS_AI.html`](dist/AEGIS_AI.html) in Chrome or Edge. No server, API key, or installation is needed for the offline demo.

1. Select **فحص سياسة جديدة** and paste this sample from [HR-01](data/synthetic/policies.json):

   > الإجازة السنوية 14 يوم لجميع الموظفين في أول 5 سنوات.

2. Select **تشغيل الفحص**. The dashboard flags a **potential conflict**: the sample grants 14 days, while the stored summary of Article 109 specifies a 21-day minimum for this example.
3. Inspect the retrieved evidence, open the official source, or add the result to the review log. Export a CSV before closing the page to keep your work.

## What the dashboard does

| Workspace | Reviewer task |
| --- | --- |
| **Overview** | Review findings by department, filter the log by status, and expand the dataset from 15 to 35 synthetic policies. |
| **Policy screening** | Check a clause or import a TXT document. The local Python server also supports text-based PDFs. |
| **Retrieval lab** | Run the same question through Naive, Hybrid, and Advanced retrieval and compare the ranked sources. |
| **Reference library** | Search 21 article summaries by topic or article number and follow links to official sources. |

## How it works

The browser normalizes Arabic text and retrieves article summaries. The screening engine compares supported numerical conditions **only when the relevant evidence is present**. A missing value or ambiguous clause can trigger human review instead of a pass.

The optional Python path uses multilingual MiniLM and ChromaDB for retrieval. With consent, Groq can explain selected evidence. The model does not decide the screening outcome. See [architecture](docs/architecture.md) and [local setup](docs/setup.md).

## Retrieval results

On **26 in-scope queries**, Advanced retrieval placed the target article in the top three for **24 queries**. Two additional out-of-scope queries tested whether the engine would return no result.

| Offline browser method | Hit@1 | Hit@3 | MRR |
| --- | ---: | ---: | ---: |
| Naive · TF-IDF and cosine similarity | 42.3% | 42.3% | 0.423 |
| Hybrid · BM25, LSA and rank fusion | 69.2% | 84.6% | 0.756 |
| **Advanced · query expansion and reranking** | **88.5%** | **92.3%** | **0.904** |

These figures measure **retrieval, not legal accuracy**. Many test questions match hand-written aliases. The [evaluation notes](docs/evaluation.md) explain this overlap and report the separate Colab results.

## Repository structure

```text
AEGIS-AI/
├── src/
│   ├── frontend/     Arabic RTL interface and feature modules
│   ├── core/         Browser retrieval, screening and evaluation
│   ├── backend/      Local HTTP server and optional generation
│   ├── rag/          Python retrieval and document processing
│   └── bundle.json   Shared browser build and test order
├── data/             References, synthetic policies and test queries
├── notebooks/        Executed Colab experiment
├── dist/             Self-contained offline dashboard
├── docs/             Demo video, setup, methodology and results
├── scripts/          Build tools and Windows utilities
├── tests/            JavaScript and Python checks
└── run.py            Local server entry point
```

[Run locally and test](docs/setup.md) · [Explore the data](data/README.md) · [Inspect the source](src/)

> **Scope:** This prototype uses synthetic policies and a limited set of paraphrased references. It does not certify compliance or replace professional review. Do not submit confidential policies to external services.

## Author

**[Fay Naif](https://github.com/fay-naif)** · Fada Aja AI Track
