$("export").onclick = () => {
  const csv = (v) =>
    '"' +
    String(v ?? "")
      .replace(/^[=+\-@]/, "'$&")
      .replace(/"/g, '""') +
    '"';
  let rows = [
    [
      "ID",
      "Department",
      "Policy",
      "Text",
      "Screening",
      "Priority",
      "Cited articles",
      "Finding",
      "Corrective action",
      "Method",
    ],
    ...results.map((r) => [
      r.id,
      r.dept,
      r.title,
      r.text,
      names[r.status],
      priority[r.severity],
      r.checks.map((c) => c.id).join(";"),
      r.explanation,
      r.actions.join(";"),
      r.trace.mode,
    ]),
  ];
  let url = URL.createObjectURL(
    new Blob(["\ufeff" + rows.map((r) => r.map(csv).join(",")).join("\r\n")], {
      type: "text/csv;charset=utf-8",
    }),
  );
  let a = document.createElement("a");
  a.href = url;
  a.download = "AEGIS_Audit_Report.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
