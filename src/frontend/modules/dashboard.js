function overview() {
  const n = results.length,
    red = num("risk"),
    green = num("pass"),
    amber = num("review");
  $("kpis").innerHTML = [
    ["السياسات المفحوصة", n, "", "سياسات داخلية افتراضية"],
    ["تعارضات محتملة", red, "red", "تستدعي تحققًا وتصحيحًا"],
    ["دون تعارض في الفحص", green, "teal", "في الشروط المدعومة فقط"],
    ["تحتاج مراجعة", amber, "amber", "أدلة أو تفاصيل غير كافية"],
  ]
    .map(
      ([a, b, c, d]) =>
        '<div class="card kpi"><small>' +
        a +
        '</small><span class="value ' +
        c +
        '">' +
        b +
        '</span><div class="hint">' +
        d +
        "</div></div>",
    )
    .join("");
  const a = (red / n) * 100,
    b = a + (green / n) * 100;
  $("ring").innerHTML =
    '<div class="ring" style="background:conic-gradient(' +
    colors.risk +
    " 0 " +
    a +
    "%," +
    colors.pass +
    " " +
    a +
    "% " +
    b +
    "%," +
    colors.review +
    " " +
    b +
    '% 100%)"><div class="ring-inner"><strong>' +
    n +
    '</strong><small>سياسة</small></div></div><div class="legend">' +
    ["risk", "pass", "review"]
      .map(
        (s) =>
          '<div><span><i class="dot" style="background:' +
          colors[s] +
          '"></i>' +
          names[s] +
          "</span><b>" +
          num(s) +
          "</b></div>",
      )
      .join("") +
    "</div>";
  const groups = [...new Set(results.map((x) => x.dept))];
  $("departments").innerHTML = groups
    .map((g) => {
      let a = results.filter((x) => x.dept === g);
      return (
        '<div><div class="bar-label"><span>' +
        E(g) +
        "</span><span>" +
        a.length +
        ' سياسة</span></div><div class="track">' +
        ["risk", "pass", "review"]
          .map(
            (s) =>
              '<span title="' +
              names[s] +
              '" style="background:' +
              colors[s] +
              ";width:" +
              (100 * a.filter((x) => x.status === s).length) / a.length +
              '%"></span>',
          )
          .join("") +
        "</div></div>"
      );
    })
    .join("");
  rows();
  refreshSamples();
}
function rows() {
  const q = $("filter").value.trim().toLowerCase(),
    s = $("statusFilter").value;
  let filtered = results.filter(
    (r) =>
      (s === "all" || r.status === s) &&
      (!q || [r.title, r.id, r.dept, r.text].join(" ").toLowerCase().includes(q)),
  );
  $("policyRows").innerHTML = filtered.length
    ? filtered
        .map(
          (r) =>
            '<tr class="clickrow" data-id="' +
            E(r.id) +
            '" tabindex="0"><td><b>' +
            E(r.title) +
            '</b><br><small class="ltr">' +
            E(r.id) +
            "</small></td><td>" +
            E(r.dept) +
            "</td><td>" +
            flag(r.status) +
            '</td><td class="' +
            (r.severity === "high"
              ? "red"
              : r.severity === "review" || r.severity === "medium"
                ? "amber"
                : "muted") +
            '">' +
            priority[r.severity] +
            "</td><td>" +
            ([...new Set(r.checks.map((c) => "م" + c.id))].join("، ") || "—") +
            '</td><td><button class="btn ghost">التفاصيل</button></td></tr>',
        )
        .join("")
    : '<tr><td colspan="6" class="empty">لا توجد نتائج مطابقة.</td></tr>';
  $("policyRows")
    .querySelectorAll("tr[data-id]")
    .forEach((tr) => {
      tr.onclick = () => openPolicy(tr.dataset.id);
      tr.onkeydown = (e) => {
        if (e.key === "Enter") openPolicy(tr.dataset.id);
      };
    });
}
$("filter").oninput = rows;
$("statusFilter").onchange = rows;
