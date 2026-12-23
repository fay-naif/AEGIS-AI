/* Naive, Hybrid and Advanced retrieval over a local LSA index. */
(function (root) {
  const { normalize, tokenize } =
    typeof module !== "undefined" ? require("./text.js") : root.AegisText;
  const counts = (a) => {
    const m = {};
    for (const t of a) m[t] = (m[t] || 0) + 1;
    return m;
  };
  const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
  const unit = (a) => {
    const n = Math.sqrt(dot(a, a));
    return n ? a.map((x) => x / n) : a;
  };
  const now = () => (typeof performance !== "undefined" ? performance.now() : Date.now());
  const round = (x) => Math.round(x * 1000) / 1000;
  function createRetriever(data) {
    const docs = data.docs,
      lookup = Object.fromEntries(docs.map((d) => [d.id, d]));
    const stop = new Set(
      tokenize(
        "من في على الى عن هل ما كم كيف او و ان هو هي كل هذا التي الذي بعد قبل خلال مع عند يوم ايام ساعات ساعة العمل العامل الموظف شركة can is the what how to of in for a an days day",
      ),
    );
    const terms = (s) => tokenize(s).filter((t) => !stop.has(t));
    const text = (d) => d.title + " " + d.children.join(" ");
    const train = docs.map((d) => terms(text(d))),
      N = docs.length,
      avg = train.reduce((s, a) => s + a.length, 0) / N;
    const df = {};
    for (const a of train) for (const t of new Set(a)) df[t] = (df[t] || 0) + 1;
    const idf = (t) => Math.log(1 + (N - (df[t] || 0) + 0.5) / ((df[t] || 0) + 0.5));
    function sparse(s) {
      let v = {};
      for (const [t, c] of Object.entries(counts(terms(s)))) v[t] = (1 + Math.log(c)) * idf(t);
      return v;
    }
    function cosine(a, b) {
      let n = 0,
        aa = 0,
        bb = 0;
      for (const t in a) {
        aa += a[t] ** 2;
        n += a[t] * (b[t] || 0);
      }
      for (const t in b) bb += b[t] ** 2;
      return aa && bb ? n / Math.sqrt(aa * bb) : 0;
    }
    const sparseDocs = docs.map((d) => sparse(text(d)));
    function latent(s) {
      const { vocab, idf, projection } = data.lsa;
      let v = Array(projection[0].length).fill(0);
      for (const [t, c] of Object.entries(counts(tokenize(s)))) {
        let idx = vocab[t];
        if (idx === undefined) continue;
        const w = (1 + Math.log(c)) * idf[idx];
        for (let j = 0; j < v.length; j++) v[j] += w * projection[idx][j];
      }
      return unit(v);
    }
    const latentDocs = docs.map((d) => latent(text(d) + " " + d.aliases.join(" ")));
    function bm25(q, i) {
      const words = counts(train[i]),
        k = 1.4,
        b = 0.75;
      return [...new Set(terms(q))].reduce((s, t) => {
        let f = words[t] || 0;
        return s + (idf(t) * f * (k + 1)) / (f + k * (1 - b + (b * train[i].length) / avg));
      }, 0);
    }
    function hits(q, d) {
      const canon = (s) =>
        tokenize(s)
          .map((t) => t.replace(/^(?:وال|ال)/, ""))
          .join(" ");
      const n = " " + canon(q) + " ";
      return d.aliases.filter((a) => n.includes(" " + canon(a) + " ")).length;
    }
    function rewrite(q) {
      const matched = docs.filter((d) => hits(q, d) > 0);
      return {
        expanded:
          q +
          (matched.length
            ? " " + matched.map((d) => d.title + " " + d.aliases.slice(0, 2).join(" ")).join(" ")
            : ""),
        matched: matched.map((d) => d.id),
      };
    }
    function retrieve(q, mode = "advanced", k = 3) {
      if (!q.trim()) return { hits: [], trace: { query: q, expanded: q, ms: 0, mode } };
      const start = now(),
        rw = mode === "advanced" ? rewrite(q) : { expanded: q, matched: [] },
        sv = sparse(q),
        qv = latent(rw.expanded);
      let scores = docs.map((d, i) => ({
        id: d.id,
        i,
        lex: bm25(q, i),
        base: cosine(sv, sparseDocs[i]),
        sem: Math.max(0, dot(qv, latentDocs[i])),
        alias: hits(q, d),
        child: Math.max(
          ...d.children.map((c) => cosine(sparse(rw.expanded), sparse(d.title + " " + c))),
        ),
      }));
      const rank = (prop) =>
        Object.fromEntries(
          [...scores]
            .filter((x) => x[prop] > 0)
            .sort((a, b) => b[prop] - a[prop])
            .map((x, i) => [x.id, i + 1]),
        );
      let lr = rank("lex"),
        sr = rank("sem");
      for (const x of scores) {
        const fusion = (lr[x.id] ? 1 / (60 + lr[x.id]) : 0) + (sr[x.id] ? 1 / (60 + sr[x.id]) : 0);
        x.fusion = fusion;
        if (mode === "naive") x.score = x.base;
        else if (mode === "hybrid") x.score = fusion;
        else x.score = 0.38 * x.sem + 0.25 * x.child + 0.2 * x.base + 0.17 * Math.min(1, x.alias);
        // Relevance threshold rather than always returning arbitrary zero-score results.
        x.relevant =
          mode === "naive"
            ? x.base >= 0.08
            : mode === "hybrid"
              ? x.lex > 0 || x.sem >= 0.3
              : x.alias > 0 || x.base >= 0.13 || (x.child >= 0.22 && x.sem >= 0.28);
      }
      // The advanced candidate union is ranked using child and parent relevance.
      scores = scores.filter((x) => x.relevant).sort((a, b) => b.score - a.score);
      const h = scores.slice(0, k).map((x) => {
        let d = lookup[x.id];
        let child = d.children
          .map((c, i) => ({ i, score: cosine(sparse(rw.expanded), sparse(d.title + " " + c)) }))
          .sort((a, b) => b.score - a.score)[0];
        return {
          ...d,
          match: d.children[child.i],
          score: round(x.score),
          lex: round(x.lex),
          sem: round(x.sem),
          child: round(x.child),
          aliases: x.alias,
        };
      });
      return {
        hits: h,
        trace: {
          query: q,
          expanded: rw.expanded,
          ms: round(now() - start),
          mode,
          candidates: scores.length,
        },
      };
    }
    return { retrieve, docs };
  }
  const api = { createRetriever };
  if (typeof module !== "undefined") module.exports = api;
  else root.AegisRetrieval = api;
})(globalThis);
