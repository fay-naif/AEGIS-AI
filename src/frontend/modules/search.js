function bench() {
  let b = eng.benchmark();
  const labels = {
    naive: "TF-IDF · Cosine",
    hybrid: "BM25 + LSA · RRF",
    advanced: "Rewrite · Parent/Child · Rerank",
  };
  $("benchCards").innerHTML = b
    .map(
      (x) =>
        '<div class="card method-card"><div class="method-label">' +
        x.mode.toUpperCase() +
        '</div><small class="ltr">' +
        labels[x.mode] +
        '</small><div class="metric">' +
        (100 * x.hit3).toFixed(1) +
        "%</div><small>Hit@3 · " +
        Math.round(x.hit3 * x.positive) +
        " / " +
        x.positive +
        '</small><div class="track" style="margin:10px 0"><span style="background:var(--teal);width:' +
        100 * x.hit3 +
        '%"></span></div><div class="metric-row"><span>Hit@1</span><b>' +
        (100 * x.hit1).toFixed(1) +
        '%</b></div><div class="metric-row"><span>MRR</span><b>' +
        x.mrr.toFixed(3) +
        '</b></div><div class="metric-row"><span>رفض خارج النطاق</span><b>' +
        Math.round(x.abstain * x.unknown) +
        "/" +
        x.unknown +
        '</b></div><div class="metric-row"><span>متوسط الزمن المحلي</span><b>' +
        x.avgMs.toFixed(2) +
        " ms</b></div></div>",
    )
    .join("");
  $("benchDetails").innerHTML = b[0].details
    .map(
      (d, i) =>
        "<tr><td>" +
        E(d.q) +
        "</td><td>" +
        E(d.relevant.join(",") || "خارج النطاق") +
        "</td>" +
        b
          .map(
            (x) =>
              '<td class="' +
              (x.details[i].hit ? "teal" : "red") +
              '">' +
              E(x.details[i].ids.join(", ") || "—") +
              "</td>",
          )
          .join("") +
        "</tr>",
    )
    .join("");
}
$("rebench").onclick = bench;
function query() {
  let q = $("query").value.trim();
  if (!q) return;
  let mode = $("queryMode").value,
    r = eng.retrieve(q, mode, Number($("topK").value));
  let flow =
    mode === "naive"
      ? ["Query", "TF-IDF", "Cosine", "Evidence"]
      : mode === "hybrid"
        ? ["Query", "BM25 + LSA", "RRF", "Evidence"]
        : ["Query", "Rewrite", "Child search", "Rerank", "Parent evidence"];
  $("queryOutput").innerHTML =
    '<div class="flow">' +
    flow
      .map((s, i) => "<span>" + s + "</span>" + (i < flow.length - 1 ? "<b>→</b>" : ""))
      .join("") +
    '</div><div class="notice">الاستعلام الفعلي: ' +
    E(r.trace.expanded) +
    "<br>النتائج: " +
    r.hits.length +
    " · " +
    r.trace.ms.toFixed(2) +
    " ms</div>" +
    evidenceHTML(r.hits) +
    genBox(
      q,
      r.hits.map((d) => d.id),
      "query",
    );
  bindGen(
    q,
    r.hits.map((d) => d.id),
    "query",
  );
}
$("runQuery").onclick = query;
