function refreshSamples() {
  let prev = $("sample").value;
  $("sample").innerHTML =
    '<option value="">سياسة جديدة</option>' +
    results
      .map((r) => '<option value="' + E(r.id) + '">' + E(r.id) + " · " + E(r.title) + "</option>")
      .join("");
  $("sample").value = prev;
}
function clearAudit() {
  current = null;
  $("sample").value = "";
  $("policyTitle").value = "";
  $("policyText").value = "";
  $("auditOutput").innerHTML =
    '<div class="card empty">تظهر المقارنة والأدلة بعد تشغيل الفحص.</div>';
  $("saveAudit").disabled = true;
  page("audit");
}
$("newAudit").onclick = clearAudit;
$("expandDataset").onclick = () => {
  const seen = new Set(results.map((p) => p.id));
  (DATA.variations || [])
    .filter((p) => !seen.has(p.id))
    .forEach((p) => results.push(eng.screen(p)));
  overview();
  $("expandDataset").textContent = "تم إضافة الحالات";
  $("expandDataset").disabled = true;
};
function openPolicy(id) {
  let r = results.find((x) => x.id === id);
  if (!r) return;
  $("sample").value = id;
  $("policyTitle").value = r.title;
  $("policyDept").value = r.dept;
  $("policyText").value = r.text;
  $("auditMode").value = r.trace.mode;
  current = r;
  renderAudit(r);
  $("saveAudit").disabled = true;
  page("audit");
}
$("sample").onchange = () => {
  $("sample").value ? openPolicy($("sample").value) : clearAudit();
};
function renderAudit(r) {
  $("auditOutput").innerHTML =
    '<div class="card stack"><div class="sectionhead"><h2>نتيجة الفحص</h2>' +
    flag(r.status) +
    "</div><p>" +
    E(r.explanation) +
    '</p><div class="notice ' +
    (r.status === "risk" ? "risknotice" : "") +
    '">أولوية المراجعة: ' +
    priority[r.severity] +
    " · التقييم قائم على قواعد تشغيلية.</div>" +
    r.checks
      .map(
        (c) =>
          '<div class="ruleline"><div class="evhead"><b>' +
          (c.clause ? "البند " + E(c.clause) + " · " : "") +
          "المادة " +
          E(c.id) +
          "</b>" +
          flag(c.violated ? "risk" : "pass") +
          "</div><p>السياسة: " +
          E(c.observed) +
          " " +
          E(c.unit) +
          " · الحد " +
          (c.operator === "max" ? "الأعلى" : "الأدنى") +
          ": " +
          E(c.limit) +
          " " +
          E(c.unit) +
          "</p></div>",
      )
      .join("") +
    (r.actions.length
      ? "<div><h3>الإجراء التصحيحي المقترح</h3>" +
        r.actions.map((a) => "<p>• " + E(a) + "</p>").join("") +
        "</div>"
      : "") +
    '</div><div class="card"><div class="sectionhead"><h2>الأدلة المسترجعة</h2><small class="ltr">' +
    E(r.trace.mode) +
    " · " +
    r.trace.ms.toFixed(2) +
    " ms</small></div>" +
    evidenceHTML(r.evidence) +
    "</div>" +
    genBox(
      r.text,
      r.evidence.map((d) => d.id),
      "audit",
    );
  bindGen(
    r.text,
    r.evidence.map((d) => d.id),
    "audit",
  );
}
$("runAudit").onclick = () => {
  const t = $("policyText").value.trim();
  if (!t) {
    $("policyText").focus();
    return;
  }
  const old = $("sample").value;
  current = eng.screen(
    {
      id: old || "CUSTOM-" + String(results.length + 1).padStart(2, "0"),
      title: $("policyTitle").value.trim() || "سياسة مخصصة",
      dept: $("policyDept").value,
      text: t,
    },
    $("auditMode").value,
  );
  renderAudit(current);
  $("saveAudit").disabled = false;
};
$("saveAudit").onclick = () => {
  if (!current) return;
  let i = results.findIndex((x) => x.id === current.id);
  if (i >= 0) results[i] = current;
  else results.push(current);
  overview();
  $("saveAudit").disabled = true;
  page("overview");
};
