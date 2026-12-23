"""Build a small, reproducible LSA projection using the selected corpus only."""

import re, json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


DOCS = read_json("data/reference/regulations.json")
POLICIES = read_json("data/synthetic/policies.json")
TEST = read_json("data/evaluation/retrieval_cases.json")
VARIATIONS = read_json("data/synthetic/policy_variations.json")


def normalize(s):
    s = s.lower().translate(str.maketrans("أإآىةؤئ", "ااايهوي"))
    s = re.sub(r"[\u064b-\u065f\u0640]", "", s)
    return s


def tokens(s):
    return re.findall(r"[a-z0-9\u0621-\u064a]+", normalize(s))


train = [d["title"] + " " + " ".join(d["children"]) + " " + " ".join(d["aliases"]) for d in DOCS]
vec = TfidfVectorizer(analyzer=tokens, sublinear_tf=True)
x = vec.fit_transform(train)
svd = TruncatedSVD(n_components=15, random_state=42).fit(x)
obj = dict(
    docs=DOCS,
    policies=POLICIES,
    tests=TEST,
    variations=VARIATIONS,
    lsa=dict(
        vocab=vec.vocabulary_,
        idf=vec.idf_.round(7).tolist(),
        projection=svd.components_.T.round(7).tolist(),
    ),
)
(ROOT / "data/processed/index.json").write_text(
    json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
)
