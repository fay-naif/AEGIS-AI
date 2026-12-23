function sources() {
  let q = AEGIS.normalize($("sourceFilter").value);
  $("sourceList").innerHTML = eng.docs
    .filter((d) => AEGIS.normalize([d.id, d.title, d.group, ...d.children].join(" ")).includes(q))
    .map(
      (d) =>
        '<div class="card"><div class="evhead"><h3>المادة ' +
        E(d.id) +
        " · " +
        E(d.title) +
        '</h3><span class="tag">' +
        E(d.group) +
        '</span></div><p style="margin:10px 0;font-size:13px">' +
        E(d.children.join(" ")) +
        '</p><a class="source" href="' +
        E(d.url) +
        '" target="_blank" rel="noopener">' +
        E(d.source) +
        " ↗</a></div>",
    )
    .join("");
}
$("sourceFilter").oninput = sources;
