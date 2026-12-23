import json
from .config import ROOT

DATA = json.loads((ROOT / "data/processed/index.json").read_text(encoding="utf-8"))
DOCS = {doc["id"]: doc for doc in DATA["docs"]}


def get_evidence(ids):
    return [
        {"id": i, "title": DOCS[i]["title"], "summary": DOCS[i]["children"]}
        for i in ids
        if i in DOCS
    ]
