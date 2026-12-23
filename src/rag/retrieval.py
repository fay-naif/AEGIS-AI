"""Neural/Chroma retrieval with an explicit offline LSA alternative."""

import math
import re
import time
from collections import Counter
from uuid import uuid4
import numpy as np

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
STOP = set(
    "في على من الى الي عن و او هل ما كيف كم لي إلى ان أن هو هي مع كل هذا هذه العامل الموظف العمل".split()
)


def normalize_text(text):
    s = str(text).lower().translate(str.maketrans("أإآىةؤئ٠١٢٣٤٥٦٧٨٩", "ااايهوي0123456789"))
    return re.sub(r"[\u064b-\u065f\u0640]", "", s)


def tokens(text):
    return [w for w in re.findall(r"[a-z0-9\u0621-\u064a]+", normalize_text(text)) if w not in STOP]


class BM25:
    def __init__(self, texts):
        self.docs = [Counter(tokens(t)) for t in texts]
        self.lengths = [sum(c.values()) for c in self.docs]
        self.avg = max(1.0, sum(self.lengths) / max(1, len(texts)))
        self.df = Counter(w for c in self.docs for w in c)
        self.n = len(self.docs)

    def score(self, query):
        q = set(tokens(query))
        scores = []
        for c, length in zip(self.docs, self.lengths):
            val = 0.0
            for w in q:
                tf = c[w]
                if tf:
                    df = self.df[w]
                    idf = math.log(1 + (self.n - df + 0.5) / (df + 0.5))
                    val += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * length / self.avg))
            scores.append(val)
        return np.asarray(scores, dtype=float)


class LSAEncoder:
    """Statistical vectors, not a pretrained or neural embedding model."""

    def __init__(self, training_texts):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD

        self.vectorizer = TfidfVectorizer(analyzer=tokens, sublinear_tf=True)
        matrix = self.vectorizer.fit_transform(training_texts)
        self.svd = TruncatedSVD(
            n_components=max(1, min(15, matrix.shape[0] - 1, matrix.shape[1] - 1)), random_state=42
        )
        self.svd.fit(matrix)

    def encode(self, texts):
        matrix = self.svd.transform(self.vectorizer.transform(texts))
        norm = np.linalg.norm(matrix, axis=1, keepdims=True)
        return matrix / np.maximum(norm, 1e-12)


class SentenceEncoder:
    def __init__(self, model_name=MODEL_NAME):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)
        self.model_name = model_name

    def encode(self, texts):
        return np.asarray(
            self.model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
        )


class ReferenceIndex:
    def __init__(self, docs, neural=False, model_name=MODEL_NAME):
        self.docs = [dict(d, id=str(d["id"])) for d in docs]
        if not self.docs or len({d["id"] for d in self.docs}) != len(self.docs):
            raise ValueError("Unique, nonempty reference IDs required")
        self.by_id = {d["id"]: d for d in self.docs}
        self.ids = list(self.by_id)
        self.parents = [d["title"] + " | " + " ".join(d["children"]) for d in self.docs]
        self.children = [
            (d["id"], d["title"] + " | " + part) for d in self.docs for part in d["children"]
        ]
        self.child_ids = [f"{parent}:{i}" for i, (parent, _) in enumerate(self.children)]
        self.child_map = dict(zip(self.child_ids, self.children))
        self.child_text = [s for _, s in self.children]
        self.train = [s + " " + " ".join(d["aliases"]) for s, d in zip(self.parents, self.docs)]
        self.backend = "SentenceTransformer + ChromaDB" if neural else "LSA + NumPy (offline)"
        self.encoder = SentenceEncoder(model_name) if neural else LSAEncoder(self.train)
        self.parent_vectors = self.encoder.encode(self.parents)
        self.child_vectors = self.encoder.encode(self.child_text)
        self.lexical = BM25(self.parents)
        self.neural = neural
        # Store real vectors in separate parent and child collections.
        if neural:
            import chromadb

            self.client = chromadb.Client()
            suffix = uuid4().hex[:10]
            self.parent_db = self.client.create_collection(
                name=f"aegis-parents-{suffix}",
                embedding_function=None,
                configuration={"hnsw": {"space": "cosine"}},
            )
            self.child_db = self.client.create_collection(
                name=f"aegis-children-{suffix}",
                embedding_function=None,
                configuration={"hnsw": {"space": "cosine"}},
            )
            self.parent_db.add(
                ids=self.ids,
                embeddings=self.parent_vectors.tolist(),
                documents=self.parents,
                metadatas=[{"article_id": i, "url": self.by_id[i]["url"]} for i in self.ids],
            )
            self.child_db.add(
                ids=self.child_ids,
                embeddings=self.child_vectors.tolist(),
                documents=self.child_text,
                metadatas=[{"article_id": p} for p, _ in self.children],
            )

    def expand(self, query):
        q = " " + " ".join(tokens(query)) + " "
        matches = []
        for doc in self.docs:
            for alias in [doc["title"], *doc["aliases"]]:
                words = " ".join(tokens(alias))
                if words and (" " + words + " ") in q:
                    matches.append(doc)
                    break
        return query + " " + " ".join(
            d["title"] + " " + " ".join(d["aliases"][:2]) for d in matches
        ), {d["id"] for d in matches}

    def _dense_rank(self, qv, child=False):
        vectors = self.child_vectors if child else self.parent_vectors
        ids = self.child_ids if child else self.ids
        if self.neural:
            collection = self.child_db if child else self.parent_db
            r = collection.query(
                query_embeddings=[qv.tolist()], n_results=len(ids), include=["distances"]
            )
            return [(i, 1.0 - float(d)) for i, d in zip(r["ids"][0], r["distances"][0])]
        scores = vectors @ qv
        return [(ids[i], float(scores[i])) for i in np.argsort(-scores, kind="stable")]

    @staticmethod
    def _rrf(*rankings):
        ranks = {}
        for ranking in rankings:
            for i, id_ in enumerate(ranking, 1):
                ranks[id_] = ranks.get(id_, 0) + 1 / (60 + i)
        return ranks

    def retrieve(self, query, mode="advanced", k=3):
        if mode not in {"naive", "hybrid", "advanced"} or not str(query).strip():
            raise ValueError("Provide a query and a valid retrieval mode.")
        start = time.perf_counter()
        query = str(query)[:4000]
        k = max(1, min(int(k), len(self.ids)))
        expanded, aliases = self.expand(query)
        variants = [query] if mode != "advanced" else list(dict.fromkeys([query, expanded]))
        vecs = self.encoder.encode(variants)
        lex = self.lexical.score(query)
        lex_map = dict(zip(self.ids, map(float, lex)))
        lex_rank = [self.ids[i] for i in np.argsort(-lex, kind="stable") if lex[i] > 0]
        dense_runs = [self._dense_rank(v) for v in vecs]
        base = dict(dense_runs[0])
        dense_score = {i: max(dict(run).get(i, -1) for run in dense_runs) for i in self.ids}
        dense_min = 0.38 if self.neural else 0.12
        eligible = [
            i for i in self.ids if dense_score[i] >= dense_min or lex_map[i] > 0 or i in aliases
        ]
        child_best = {}
        child_match = {}
        for v in vecs:
            for cid, score in self._dense_rank(v, child=True):
                p, t = self.child_map[cid]
                if p not in child_best or score > child_best[p]:
                    child_best[p] = score
                    child_match[p] = t
        dense_ranks = [[i for i, s in run if s >= dense_min] for run in dense_runs]
        fusion = self._rrf(lex_rank, *dense_ranks)
        lex_max = max(float(lex.max()), 1e-8)
        if mode == "naive":
            score = {i: base[i] for i in self.ids}
            eligible = [i for i in self.ids if base[i] >= dense_min]
        elif mode == "hybrid":
            score = fusion
            eligible = [i for i in eligible if i in score]
        else:
            # Rerank parent candidates using child similarity, lexical score and synonym matching.
            score = {
                i: 0.38 * max(0, dense_score[i])
                + 0.30 * max(0, child_best.get(i, 0))
                + 0.22 * lex_map[i] / lex_max
                + 0.10 * (i in aliases)
                for i in eligible
            }
            eligible = [i for i in eligible if score[i] >= 0.14]
        ranked = sorted(eligible, key=lambda i: -score[i])[:k]
        hits = [
            dict(
                self.by_id[i],
                score=round(float(score[i]), 4),
                lex=round(lex_map[i], 4),
                sem=round(dense_score[i], 4),
                child=round(child_best.get(i, 0), 4),
                match=child_match.get(i, self.by_id[i]["children"][0]),
            )
            for i in ranked
        ]
        return {
            "hits": hits,
            "trace": {
                "query": query,
                "expanded": expanded if mode == "advanced" else query,
                "mode": mode,
                "ms": round((time.perf_counter() - start) * 1000, 3),
                "backend": self.backend,
            },
        }
