$("runNeural").onclick = async () => {
  let q = $("query").value.trim();
  if (!q) return;
  $("runNeural").disabled = true;
  $("neuralOutput").textContent = "جاري تحميل النموذج أو الاسترجاع…";
  try {
    let r = await postJSON("/api/retrieve", {
      query: q,
      mode: $("queryMode").value,
      k: Number($("topK").value),
    });
    $("neuralOutput").innerHTML =
      '<div class="notice">' +
      E(r.trace.backend) +
      " · " +
      E(r.trace.mode) +
      " · " +
      E(r.trace.ms) +
      " ms<br>" +
      E(r.trace.expanded) +
      "</div>" +
      evidenceHTML(r.hits, false, "Dense") +
      genBox(
        q,
        r.hits.map((h) => h.id),
        "neural",
      );
    bindGen(
      q,
      r.hits.map((h) => h.id),
      "neural",
    );
  } catch (e) {
    $("neuralOutput").textContent = e.message;
  } finally {
    $("runNeural").disabled = false;
  }
};
$("runNeuralBench").onclick = async () => {
  $("runNeuralBench").disabled = true;
  $("neuralOutput").textContent = "جاري تشغيل طرق الاسترجاع الثلاث على مجموعة الاختبار…";
  try {
    let r = await postJSON("/api/benchmark", {});
    $("neuralOutput").innerHTML =
      '<div class="notice">' +
      E(r.backend) +
      ' · تقييم الاسترجاع فقط، وليس الدقة القانونية.</div><div class="tablewrap"><table><thead><tr><th>Method</th><th>Hit@1</th><th>Hit@3</th><th>MRR</th><th>Out-of-scope</th></tr></thead><tbody>' +
      r.metrics
        .map(
          (m) =>
            "<tr><td>" +
            E(m.method) +
            "</td><td>" +
            (100 * m["Hit@1"]).toFixed(1) +
            "%</td><td>" +
            (100 * m["Hit@3"]).toFixed(1) +
            "%</td><td>" +
            m.MRR.toFixed(3) +
            "</td><td>" +
            E(m["Out-of-scope abstention"]) +
            "</td></tr>",
        )
        .join("") +
      "</tbody></table></div>";
  } catch (e) {
    $("neuralOutput").textContent = e.message;
  } finally {
    $("runNeuralBench").disabled = false;
  }
};
