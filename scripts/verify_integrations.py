"""Run opt-in live integration smoke tests with real model and credentials."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.backend.config import generation_status
from src.backend.generation import generate, GenerationError
from src.backend.retrieval_api import get_index
from src.rag.evaluation import evaluate
from src.backend.knowledge import DATA

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--neural", action="store_true")
parser.add_argument("--groq", action="store_true")
args = parser.parse_args()
results = {}
if args.neural:
    try:
        idx = get_index(neural=True)
        rows, _ = evaluate(idx, DATA["tests"])
        results["neural"] = {
            "status": "PASS",
            "backend": idx.backend,
            "parent_count": idx.parent_db.count(),
            "child_count": idx.child_db.count(),
            "metrics": rows,
        }
    except Exception as exc:
        results["neural"] = {"status": "FAILED", "error": str(exc)}
if args.groq:
    if not generation_status()["available"]:
        results["groq"] = {"status": "NOT_CONFIGURED"}
    else:
        try:
            answer = generate(
                {
                    "query": "الإجازة السنوية 14 يوم لجميع الموظفين في أول 5 سنوات.",
                    "ids": ["109"],
                    "consent": True,
                }
            )
            results["groq"] = {
                "status": "PASS",
                "model": answer["model"],
                "citations": answer["citations"],
            }
        except GenerationError as exc:
            results["groq"] = {"status": "FAILED", "error": str(exc)}
print(json.dumps(results, ensure_ascii=False, indent=2))
sys.exit(0 if results and all(v["status"] == "PASS" for v in results.values()) else 1)
