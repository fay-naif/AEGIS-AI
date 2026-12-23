// Basic UI execution smoke test with a minimal DOM adapter, not a visual/browser test.
const fs = require("fs"),
  vm = require("vm"),
  assert = require("node:assert/strict"),
  path = require("node:path");
const root = path.resolve(__dirname, ".."),
  read = (p) => fs.readFileSync(path.join(root, p), "utf8");
const map = {},
  get = (id) =>
    map[id] ||
    (map[id] = {
      value: "",
      innerHTML: "",
      textContent: "",
      disabled: false,
      querySelectorAll: () => [],
      classList: { toggle() {} },
      focus() {},
    });
get("statusFilter").value = "all";
get("auditMode").value = "advanced";
get("queryMode").value = "advanced";
get("topK").value = "3";
get("policyDept").value = "الموارد البشرية";
const ctx = {
  console,
  performance,
  document: { getElementById: get, querySelectorAll: () => [] },
  window: { scrollTo() {} },
  location: { protocol: "file:" },
};
vm.createContext(ctx);
const manifest = JSON.parse(read("src/bundle.json"));
const bundle = (name) => manifest[name].map((file) => read(`src/${name}/${file}`)).join("\n");
vm.runInContext(
  [
    "const DATA=" + read("data/processed/index.json") + ";",
    bundle("core"),
    bundle("frontend"),
  ].join("\n"),
  ctx,
);
assert(get("kpis").innerHTML.includes("15"));
assert(get("benchCards").innerHTML.includes("92.3%"));
assert(get("sourceList").innerHTML.includes("المادة 109"));
get("policyText").value = "الإجازة السنوية 10 يوم لجميع الموظفين في أول 5 سنوات.";
get("runAudit").onclick();
assert(get("auditOutput").innerHTML.includes("تعارض محتمل"));
assert(get("auditOutput").innerHTML.includes("المادة 109"));
get("saveAudit").onclick();
assert(get("kpis").innerHTML.includes("16"));
get("query").value = "كم لازم الشركة تدفع عن الأوفر تايم؟";
get("runQuery").onclick();
assert(get("queryOutput").innerHTML.includes("المادة 107"));
get("expandDataset").onclick();
assert(get("kpis").innerHTML.includes("36"));
console.log(
  "PASS: expanded dataset; UI initialization, computed dashboard, custom policy check, save to table, query, sources. Simulated DOM.",
);
