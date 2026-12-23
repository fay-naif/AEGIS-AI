# Evaluation methodology

All retrieval approaches use the same 28 queries. The 26 in-scope queries have manually specified relevant article IDs. Two queries are outside scope. Test questions were not fitted into the LSA model.

- Hit@1: fraction of in-scope queries where the target article appears first.
- Hit@3: fraction where it appears within the first three results.
- MRR: mean reciprocal rank using the first matching article.
- Abstention: fraction of the 2 out-of-scope questions returning no evidence.

## Offline browser results

| Method | Hit@1 | Hit@3 | MRR |
|---|---:|---:|---:|
| Naive | 42.3% | 42.3% | 0.423 |
| Hybrid | 69.2% | 84.6% | 0.756 |
| Advanced | 88.5% | 92.3% | 0.904 |

The table measures retrieval in the browser, not the optional neural pipeline. The 28-query dataset contains 26 in-scope queries and 2 out-of-scope queries. It is a small, scope-specific retrieval test, **not** a legal-accuracy or generation-quality measurement. The Advanced result depends heavily on the hand-written article aliases: 24 of the 26 in-scope queries contain an alias of a target article, and with aliases removed its Hit@1 falls to 38.5%. Metrics are recomputed in the app.

## Recorded neural retrieval — Google Colab

| Method | Hit@1 | Hit@3 | MRR | Mean retrieval latency |
|---|---:|---:|---:|---:|
| Naive | 53.85% | 80.77% | 0.647436 | 31.38 ms |
| Hybrid | 65.38% | 84.62% | 0.743590 | 31.85 ms |
| Advanced | 76.92% | 92.31% | 0.826923 | 53.25 ms |

All three methods abstained on both out-of-scope queries. The recorded neural index contained 21 parent records, 35 child records and 384-dimensional vectors. The screening example classified 17 policies as potential risk, 16 as rule-check pass, and 2 as requiring human review. These are prototype screening results, not legal determinations. The metrics measure the same small labeled test set and should not be interpreted as general performance.

## Evidence and reproducibility

- [Labeled questions](../data/evaluation/retrieval_cases.json) and [data provenance](../data/README.md).
- [Recorded Colab metrics](results/colab/retrieval.csv) and the [executed notebook](../notebooks/AEGIS_AI.ipynb). The supplied Colab session included one Groq call using GPT-OSS 20B on synthetic data. It is not a generation benchmark.
- [Python LSA results](results/offline/AEGIS_Retrieval_Metrics.csv), [policy checks](results/offline/AEGIS_Policy_Screening.csv) and [offline notebook log](results/offline/validation.txt). The Python LSA experiment differs from the browser implementation and the neural experiment. Do not compare these exports as if they were repeated runs of one engine.
- [Original test log](results/original-tests.txt) and [commands for a fresh run](setup.md). The unit tests use mocked Groq transport. A successful mock does not verify a live integration.
