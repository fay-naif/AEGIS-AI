const assert = require("node:assert/strict");
const data = require("../data/processed/index.json"),
  e = require("../src/core/engine.js").create(data);
const expected = {
  "HR-01": "risk",
  "HR-02": "pass",
  "OP-01": "risk",
  "OP-02": "pass",
  "PAY-01": "risk",
  "PAY-02": "risk",
  "PAY-03": "risk",
  "PAY-04": "pass",
  "OP-03": "risk",
  "OP-04": "pass",
  "HR-03": "risk",
  "FIN-01": "risk",
  "HR-04": "review",
  "OP-05": "pass",
  "IT-01": "review",
};
for (const p of data.policies) {
  let r = e.screen(p);
  assert.equal(r.status, expected[p.id], p.id);
  for (const c of r.checks)
    assert(
      r.evidence.some((d) => d.id === c.id),
      "Missing evidence",
    );
}
const custom = {
  id: "TEST",
  title: "Annual",
  dept: "HR",
  text: "الإجازة السنوية 21 يوم لجميع الموظفين في أول 5 سنوات.",
};
assert.equal(e.screen(custom).status, "pass");
assert.equal(e.screen({ ...custom, text: custom.text.replace("21", "10") }).status, "risk");
assert.equal(e.screen({ ...custom, text: "الإجازة السنوية حسب قرار المدير." }).status, "review");
assert.equal(e.screen({ ...custom, text: "كيف أصلح البلوتوث؟" }).status, "review");
const b = e.benchmark();
for (let v of b) {
  assert(v.hit3 >= v.hit1 && v.hit3 <= 1);
  assert.equal(v.details.length, data.tests.length);
}
// Wording that used to be missed or wrongly passed.
for (const [text, expected] of [
  ["مدة التجربة 90 يوم ويخصم من الراتب 80% عند الغياب", "review"],
  ["مدة التجربة 90 يوم والإجازة السنوية حسب رأي المدير", "review"],
  ["الإجازة السنوية 21 يوم لجميع الموظفين ولا يحق ترحيلها", "review"],
  ["الراحة الأسبوعية غير مدفوعة 24 ساعة", "review"],
  ["مدة التجربة 9 أشهر", "risk"],
  ["مدة التجربة ستة أشهر", "review"],
  ["تمنح الشركة إجازة سنوية مدتها خمسة عشر يوماً لجميع الموظفين", "risk"],
  ["يدفع الأجر الإضافي دون أي زيادة", "risk"],
  ["يتم صرف الراتب الشهري كل شهرين", "risk"],
  ["مدة التجربة مئة وثمانون يوماً", "pass"],
]) {
  const got = require("../src/core/engine.js")
    .create(require("../data/processed/index.json"))
    .screen({ id: "r", text }).status;
  if (got !== expected) throw new Error(text + ": " + got + " != " + expected);
}
console.log("PASS: 15 sample statuses, 4 custom cases, evidence integrity, 3 evaluation methods.");
console.log(
  JSON.stringify(
    b.map(({ details, ...x }) => x),
    null,
    2,
  ),
);

// Verify that each numeric observation is bound to its own clause.
const multi = e.screen({
  ...custom,
  text: "مدة التجربة 90 يوم والإجازة السنوية لجميع الموظفين 10 أيام",
});
assert.equal(multi.status, "risk");
assert.deepEqual(
  multi.checks.map((c) => [c.id, c.observed, c.clause]),
  [
    ["53", 90, 1],
    ["109", 10, 2],
  ],
);
assert.equal(
  e.screen({ ...custom, text: "مدة التجربة 90 يوم. والإجازة السنوية لجميع الموظفين 21 يوم" })
    .status,
  "pass",
);
assert.equal(
  e.screen({ ...custom, text: "الإجازة السنوية 21 يوم لجميع الموظفين ويفصل الموظف إذا طلبها" })
    .status,
  "review",
);
assert.equal(
  e.screen({ ...custom, text: "مدة التجربة 90 يوم الإجازة السنوية لجميع الموظفين 10 أيام" }).status,
  "review",
);
console.log("PASS: clause-level value binding and conservative multi-topic handling.");
