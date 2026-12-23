/* Shared Arabic normalization and tokenization. */
(function (root) {
  const normalize = (s) =>
    String(s)
      .toLowerCase()
      .replace(/[أإآ]/g, "ا")
      .replace(/ى/g, "ي")
      .replace(/ة/g, "ه")
      .replace(/ؤ/g, "و")
      .replace(/ئ/g, "ي")
      .replace(/[\u064b-\u065f\u0640]/g, "")
      .replace(/[٠-٩]/g, (x) => "٠١٢٣٤٥٦٧٨٩".indexOf(x));
  const tokenize = (s) => normalize(s).match(/[a-z0-9\u0621-\u064a]+/g) || [];

  const api = { normalize, tokenize };
  if (typeof module !== "undefined") module.exports = api;
  else root.AegisText = api;
})(globalThis);
