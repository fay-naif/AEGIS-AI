function evidenceHTML(h, compact = false, vectorLabel = "LSA") {
  return (
    h
      .map(
        (d) =>
          '<article class="evidence"><div class="evhead"><h3>المادة ' +
          E(d.id) +
          " · " +
          E(d.title) +
          '</h3><span class="score">score ' +
          E(d.score) +
          "</span></div><p>" +
          E(compact ? d.match : d.children.join(" ")) +
          '</p><div class="tagrow"><span class="tag ltr">' +
          E(vectorLabel) +
          " " +
          E(d.sem) +
          '</span><span class="tag ltr">BM25 ' +
          E(d.lex) +
          '</span><span class="tag ltr">Child ' +
          E(d.child) +
          '</span></div><a class="source" href="' +
          E(d.url) +
          '" target="_blank" rel="noopener">فتح المرجع الرسمي ↗</a></article>',
      )
      .join("") || '<p class="notice">لم يُسترجع مرجع مناسب من المجموعة الحالية.</p>'
  );
}
function genBox(query, ids, scope) {
  if (!generatedAvailable || !ids.length)
    return '<div class="notice">النتيجة المحلية لا تستخدم LLM. يتطلب توليد RAG عبر Groq خادمًا محليًا مهيأ بالمفتاح والنموذج.</div>';
  return (
    '<div class="card stack"><h3>التفسير بمساعدة LLM</h3><p class="muted">سيرسل نص السؤال والمراجع المسترجعة إلى Groq؛ يقتصر الإرسال على النصوص غير الحساسة.</p><button class="btn" id="generate-' +
    scope +
    '">أوافق، توليد تفسير مسند</button><div id="generation-' +
    scope +
    '" class="llm-result"></div></div>'
  );
}
function bindGen(query, ids, scope) {
  const btn = $("generate-" + scope);
  if (!btn) return;
  btn.onclick = async () => {
    btn.disabled = true;
    $("generation-" + scope).textContent = "جاري التوليد…";
    try {
      const r = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, ids, consent: true }),
      });
      const o = await r.json();
      if (!r.ok) throw Error(o.error);
      $("generation-" + scope).textContent =
        o.answer +
        "\nالمواد المصرّح بها: " +
        (o.citations.join("، ") || "لا توجد") +
        "\nالموديل: " +
        o.model +
        " · مراجعة بشرية مطلوبة";
    } catch (e) {
      $("generation-" + scope).textContent = e.message;
    } finally {
      btn.disabled = false;
    }
  };
}
