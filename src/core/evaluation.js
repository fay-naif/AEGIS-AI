/* Retrieval evaluation against the labeled query set. */
(function (root) {
  function createEvaluation(data, retrieve) {
    function benchmark() {
      return ["naive", "hybrid", "advanced"].map((mode) => {
        let hit1 = 0,
          hit3 = 0,
          rr = 0,
          out = 0,
          positive = 0,
          unknown = 0,
          t = 0,
          details = [];
        for (const [q, relevant] of data.tests) {
          const r = retrieve(q, mode, 3),
            ids = r.hits.map((h) => h.id),
            idx = ids.findIndex((id) => relevant.includes(id));
          t += r.trace.ms;
          if (relevant.length) {
            positive++;
            if (idx === 0) hit1++;
            if (idx >= 0) {
              hit3++;
              rr += 1 / (idx + 1);
            }
          } else {
            unknown++;
            if (!ids.length) out++;
          }
          details.push({ q, relevant, ids, hit: relevant.length ? idx >= 0 : !ids.length });
        }
        return {
          mode,
          hit1: hit1 / positive,
          hit3: hit3 / positive,
          mrr: rr / positive,
          abstain: out / unknown,
          avgMs: t / data.tests.length,
          positive,
          unknown,
          details,
        };
      });
    }
    return benchmark;
  }
  const api = { createEvaluation };
  if (typeof module !== "undefined") module.exports = api;
  else root.AegisEvaluation = api;
})(globalThis);
