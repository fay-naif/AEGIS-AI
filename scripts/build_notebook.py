"""Create a self-contained Colab/Jupyter notebook from the project source."""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def read_json(path):
    return json.loads(read(path))


cells = []


def md(text):
    cells.append(
        {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}
    )


def code(text):
    cells.append(
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": text.strip() + "\n",
        }
    )


md("""# AEGIS AI | Compliance & Risk Intelligence
**Fay Naif · Fada Aja AI Track**

Evidence-grounded policy screening against selected Saudi labor-law references. The corpus contains paraphrased reference summaries and synthetic internal policies. Screening results do not constitute a legal determination.
""")
md("""## 1 · Environment configuration

Runtime configuration and dependency resolution. Local LSA is the default backend; MiniLM/ChromaDB and Groq are optional integrations.
""")
code("""
# Runtime configuration
USE_NEURAL = False  # Optional MiniLM + ChromaDB backend
RUN_GROQ = False    # Optional remote generation

import sys, subprocess, importlib.util
requirements = {"numpy":"numpy", "sklearn":"scikit-learn", "pandas":"pandas", "matplotlib":"matplotlib", "pypdf":"pypdf", "requests":"requests"}
if USE_NEURAL:
    requirements.update({"sentence_transformers":"sentence-transformers>=3.0,<6", "chromadb":"chromadb>=1.0,<2"})
missing = [package for module,package in requirements.items() if importlib.util.find_spec(module) is None]
if missing:
    print("Installing missing packages:", missing, flush=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *missing])
print("Configured mode:", "Neural + ChromaDB" if USE_NEURAL else "Local LSA + BM25 (non-neural)")
""")
md("""## 2 · Knowledge base and test data

21 selected reference articles, 35 synthetic policies, and 28 labeled retrieval queries. Evaluation queries are excluded from LSA fitting.
""")
regs = read_json("data/reference/regulations.json")
policies = read_json("data/synthetic/policies.json")
variations = read_json("data/synthetic/policy_variations.json")
test_cases = read_json("data/evaluation/retrieval_cases.json")
code(
    "import json\nimport pandas as pd\nfrom IPython.display import display\nREGULATIONS = json.loads("
    + repr(json.dumps(regs, ensure_ascii=False))
    + ")\nPOLICIES = json.loads("
    + repr(json.dumps(policies, ensure_ascii=False))
    + ")\nVARIATIONS = json.loads("
    + repr(json.dumps(variations, ensure_ascii=False))
    + ")\nTEST_CASES = json.loads("
    + repr(json.dumps(test_cases, ensure_ascii=False))
    + ")\nprint(f'References: {len(REGULATIONS)} | Synthetic policies: {len(POLICIES)+len(VARIATIONS)} | Test questions: {len(TEST_CASES)}')\ndisplay(pd.DataFrame(REGULATIONS)[['id','title','source','url']].head(8))"
)
md("""## 3 · Text normalization and keyword search (BM25)

Arabic text normalization, tokenization, and lexical relevance scoring.
""")
retrieval = read("src/rag/retrieval.py")
a = retrieval.index("class LSAEncoder:")
b = retrieval.index("class ReferenceIndex:")
code(
    retrieval[:a].strip()
    + "\n\nprint('Normalization:',normalize_text('إجازة سنوية ٢١ يومًا'))\nprint('Tokens:',tokens('كم يوم إجازة سنوية؟'))"
)
md("""## 4 · Embedding models

Local LSA: TF-IDF and Truncated SVD. Optional neural backend: multilingual MiniLM dense embeddings.
""")
code(retrieval[a:b].strip())
md("""## 5 · Vector database and retrieval techniques

Parent and child records retain canonical article IDs. The neural backend uses ChromaDB. Retrieval modes: Naive (dense), Hybrid (dense + BM25 + RRF), Advanced (query expansion, parent-child retrieval, and weighted reranking).
""")
code(retrieval[b:].strip())
md("""## 6 · Build the index

Index initialization, record counts, embedding dimensions, and active backend.
""")
code("""
index = ReferenceIndex(REGULATIONS, neural=USE_NEURAL)
print("Active backend:", index.backend)
print("Parent records:", len(index.ids), "| Child records:",len(index.children))
print("Embedding dimensions:",index.parent_vectors.shape[1])
if USE_NEURAL:
    print("Chroma parent count:",index.parent_db.count(), "| Chroma child count:",index.child_db.count())
print("First vector preview:",index.parent_vectors[0][:8])
""")
md("""## 7 · Retrieval comparison

Top-k evidence and relevance scores across the three retrieval methods for an identical query.
""")
code("""
QUESTION = "كم يوم عطلة سنوية للموظف؟"
for mode in ("naive","hybrid","advanced"):
    result=index.retrieve(QUESTION,mode,3)
    print("\\n",mode.upper(),"|",result["trace"]["backend"],"|",result["trace"]["ms"],"ms")
    print("Query:",result["trace"]["expanded"])
    display(pd.DataFrame(result["hits"])[["id","title","score","sem","lex","match"]] if result["hits"] else pd.DataFrame({"result":["No suitable evidence"]}))
""")
md("""## 8 · Retrieval evaluation

Hit@1, Hit@3, MRR, out-of-scope abstention, and measured retrieval latency.
""")
code(
    read("src/rag/evaluation.py")
    + """
metrics, detail_rows = evaluate(index,TEST_CASES)
metrics_df=pd.DataFrame(metrics)
display(metrics_df)
display(pd.DataFrame(detail_rows).head(12))
import matplotlib.pyplot as plt
ax=metrics_df.set_index('method')[['Hit@1','Hit@3','MRR']].plot(kind='bar',figsize=(9,4),color=['#729cce','#36b7a0','#e6ad6b'])
ax.set_ylim(0,1.05);ax.set_ylabel('Score');ax.set_title('Measured retrieval metrics — '+index.backend)
plt.tight_layout();plt.show()
metrics_df.to_csv('AEGIS_Retrieval_Metrics.csv',index=False,encoding='utf-8-sig')
"""
)
md("""## 9 · Policy screening and evidence

Bounded rule-based comparisons with retrieved article identifiers. Passing results indicate no conflict detected under the evaluated conditions.
""")
code(
    read("src/rag/screening.py").replace("from .retrieval import normalize_text\n", "")
    + """
audit = [screen_policy(p,index) for p in POLICIES+VARIATIONS]
audit_df=pd.DataFrame([{"id":r["id"],"policy":r["title"],"status":r["status"],"priority":r["priority"],
                      "articles":", ".join(dict.fromkeys(c["id"] for c in r["checks"])),
                      "action":"; ".join(r["actions"])} for r in audit])
display(audit_df)
print("Status counts:")
display(audit_df["status"].value_counts())
audit_df.to_csv("AEGIS_Policy_Screening.csv",index=False,encoding="utf-8-sig")
"""
)
md("""## 10 · PDF/TXT ingestion

Local extraction and clause segmentation. PDF support is restricted to text-based documents; OCR and encrypted documents are outside scope.
""")
code(
    read("src/rag/documents.py")
    + """
sample_text = "الإجازة السنوية 14 يوم لجميع الموظفين في أول 5 سنوات.\\n\\nيتم صرف الراتب الشهري كل 2 شهر."
sample_document=extract_document("sample_policy.txt", sample_text.encode("utf-8"))
display(pd.DataFrame(split_clauses(sample_document)))
"""
)
md("""## 11 · Optional document ingestion

File ingestion is disabled by default. Extracted policy text is processed separately from the reference corpus.
""")
code("""
UPLOAD_POLICY=False
if UPLOAD_POLICY:
    from google.colab import files
    uploaded=files.upload()
    for name,raw in uploaded.items():
        document=extract_document(name,raw)
        clauses=split_clauses(document)
        print(name, "Extracted chunks:",len(clauses),"truncated:",document['truncated'])
        display(pd.DataFrame(clauses).head(30))
        uploaded_results=[screen_policy({"id":f"UPLOAD-{i}","title":name,"text":c["text"]},index) for i,c in enumerate(clauses[:30],1)]
        display(pd.DataFrame([{"id":r["id"],"status":r["status"],"articles":[c["id"] for c in r["checks"]]} for r in uploaded_results]))
else:
    print("Optional file ingestion disabled. Sample ingestion completed.")
""")
md("""## 12 · Groq configuration and structured generation

Credential resolution via environment variables or Colab Secrets (`GROQ_API_KEY`, `GROQ_MODEL`). Optional evidence-conditioned generation validates response structure and citation IDs. Citation validation does not guarantee semantic grounding.
""")
gen = (
    read("src/backend/generation.py")
    .replace("from .config import generation_status\n", "")
    .replace("from .knowledge import get_evidence\n", "")
)
code(
    """
import os
def configure_groq():
    try:
        from google.colab import userdata
        for name in ("GROQ_API_KEY","GROQ_MODEL"):
            try:
                value=userdata.get(name)
                if value: os.environ[name]=value.strip()
            except Exception:
                pass
    except ImportError:
        pass

def generation_status():
    return {"available":bool(os.getenv("GROQ_API_KEY") and os.getenv("GROQ_MODEL")),"model":os.getenv("GROQ_MODEL","")}

DOCS={str(d["id"]):d for d in REGULATIONS}
def get_evidence(ids):
    return [{"id":i,"title":DOCS[i]["title"],"summary":DOCS[i]["children"]} for i in ids if i in DOCS]

configure_groq()
print("Groq configured:",generation_status()["available"])
"""
    + gen
)
md("""## 13 · End-to-end RAG

Retrieval, evidence augmentation, and optional generation on a synthetic policy. Remote generation is disabled by default.
""")
code("""
demo_policy = "الإجازة السنوية 14 يوم لجميع الموظفين في أول 5 سنوات."
retrieved = index.retrieve(demo_policy, "advanced", 3)
print("Retrieved articles:", [h["id"] for h in retrieved["hits"]])
display(pd.DataFrame(retrieved["hits"])[["id","title","match","url"]] if retrieved["hits"] else pd.DataFrame())
if RUN_GROQ and generation_status()["available"] and retrieved["hits"]:
    try:
        answer=generate({"query":demo_policy,"ids":[h["id"] for h in retrieved["hits"]],"consent":True})
        display(answer)
    except GenerationError as exc:
        print("Generation failed:",str(exc))
else:
    print("Remote generation disabled or not configured. Local screening completed.")
""")
md("""## 14 · Regression and grounding checks

Dataset integrity, evaluation coverage, source identity, and rejection of unsupported citation IDs.
""")
code("""
assert len(REGULATIONS)==21
assert len(POLICIES+VARIATIONS)==35
assert len(detail_rows)==len(TEST_CASES)*3
assert all(h["id"] in DOCS for h in retrieved["hits"])
assert validate_output({"answer":"test","citations":["109"]},{"109"})["citations"]==["109"]
try:
    validate_output({"answer":"test","citations":["999"]},{"109"})
except GenerationError:
    print("PASS — ungrounded citation rejected.")
else:
    raise AssertionError("Invalid citation accepted")
print("PASS — data, evaluation, source integrity and schema checks.")
""")
md("""## Implementation boundaries

The local pipeline is executable without a remote LLM. Optional neural and Groq integrations require external dependencies and credentials; live execution was not validated in the local test environment. The reference corpus is not exhaustive and all internal policy records are synthetic.

Technical references: [Sentence Transformers](https://www.sbert.net/), [Chroma](https://docs.trychroma.com/), [Groq](https://console.groq.com/docs/), [pypdf](https://pypdf.readthedocs.io/). Source URLs are retained in the reference dataset.
""")
for i, cell in enumerate(cells):
    cell["id"] = f"aegis-{i:02d}"
nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
        "colab": {"provenance": []},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
path = ROOT / "notebooks/AEGIS_AI.ipynb"
path.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Created {path.name}: {len(cells)} cells")
