/* Composition root: retrieval, screening, and evaluation. */
(function (root) {
  const text = typeof module !== "undefined" ? require("./text.js") : root.AegisText;
  const { createRetriever } =
    typeof module !== "undefined" ? require("./retrieval.js") : root.AegisRetrieval;
  const { createScreening } =
    typeof module !== "undefined" ? require("./screening.js") : root.AegisScreening;
  const { createEvaluation } =
    typeof module !== "undefined" ? require("./evaluation.js") : root.AegisEvaluation;
  function create(data) {
    const { retrieve, docs } = createRetriever(data);
    return {
      retrieve,
      screen: createScreening(retrieve),
      benchmark: createEvaluation(data, retrieve),
      docs,
      data,
    };
  }
  const api = { create, normalize: text.normalize, tokenize: text.tokenize };
  if (typeof module !== "undefined") module.exports = api;
  else root.AEGIS = api;
})(globalThis);
