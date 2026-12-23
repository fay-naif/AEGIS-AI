function splitLocal(text) {
  return text
    .split(/\n\s*\n|(?<=[.؛؟!])\s+/)
    .map((s) => ({ page: 1, text: s.trim() }))
    .filter((x) => x.text.length >= 12);
}
$("policyFile").onchange = async () => {
  const file = $("policyFile").files[0];
  if (!file) return;
  uploadedClauses = [];
  $("clauseSelect").hidden = true;
  $("scanDocument").hidden = true;
  $("uploadStatus").textContent = "جاري قراءة المستند…";
  try {
    if (file.size > 8 * 1024 * 1024) throw Error("الحد الأقصى 8 MB.");
    let doc;
    if (file.name.toLowerCase().endsWith(".txt")) {
      let text = await file.text();
      doc = {
        filename: file.name,
        clauses: splitLocal(text.slice(0, 60000)),
        truncated: text.length > 60000,
      };
    } else {
      const bytes = new Uint8Array(await file.arrayBuffer());
      let binary = "";
      for (let i = 0; i < bytes.length; i += 8192)
        binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
      doc = await postJSON("/api/extract", { filename: file.name, content: btoa(binary) });
    }
    uploadedClauses = doc.clauses || [];
    if (!uploadedClauses.length) throw Error("لا توجد فقرات نصية كافية.");
    $("sample").value = "";
    $("policyTitle").value = doc.filename;
    $("clauseSelect").innerHTML = uploadedClauses
      .map(
        (c, i) =>
          '<option value="' +
          i +
          '">صفحة ' +
          E(c.page) +
          " · " +
          E(c.text.slice(0, 65)) +
          "</option>",
      )
      .join("");
    $("clauseSelect").hidden = false;
    $("scanDocument").hidden = false;
    $("policyText").value = uploadedClauses[0].text;
    $("uploadStatus").textContent =
      "تم استخراج " +
      uploadedClauses.length +
      " مقطع. النصوص متاحة للمراجعة والفحص." +
      (doc.truncated ? " تم اختصار أطول من الحد." : "");
  } catch (e) {
    $("uploadStatus").textContent = e.message;
  }
};
$("clauseSelect").onchange = () => {
  let c = uploadedClauses[Number($("clauseSelect").value)];
  if (c) $("policyText").value = c.text;
};
$("scanDocument").onclick = () => {
  if (!uploadedClauses.length) return;
  const cap = Math.min(30, uploadedClauses.length),
    batch = Date.now().toString(36),
    method = $("auditMode").value;
  uploadedClauses
    .slice(0, cap)
    .forEach((c, i) =>
      results.push(
        eng.screen(
          {
            id: "DOC-" + batch + "-" + (i + 1),
            title: ($("policyTitle").value || "مستند") + " · صفحة " + c.page + " / " + (i + 1),
            dept: $("policyDept").value,
            text: c.text,
          },
          method,
        ),
      ),
    );
  overview();
  $("uploadStatus").textContent =
    "أضيفت " +
    cap +
    " نتائج أولية للسجل." +
    (uploadedClauses.length > cap
      ? " تم فحص أول 30 مقطعًا؛ المقاطع المتبقية خارج نطاق الفحص التلقائي."
      : "");
  page("overview");
};
