const eng = AEGIS.create(DATA),
  $ = (id) => document.getElementById(id);
const escapeHTML = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const E = escapeHTML,
  names = { risk: "تعارض محتمل", pass: "لا تعارض في الفحص", review: "يحتاج مراجعة" },
  priority = { high: "عالية", medium: "متوسطة", review: "غير محسومة", low: "منخفضة" };
const colors = { risk: "#b4494d", pass: "#397f6d", review: "#b18b3a" };
let results = DATA.policies.map((p) => eng.screen(p)),
  current = null,
  generatedAvailable = false,
  uploadedClauses = [];
function flag(s) {
  return '<span class="flag ' + s + '">' + names[s] + "</span>";
}
function page(name) {
  document.querySelectorAll(".page").forEach((x) => x.classList.toggle("active", x.id === name));
  document
    .querySelectorAll(".nav")
    .forEach((x) => x.classList.toggle("active", x.dataset.page === name));
  window.scrollTo(0, 0);
}
document.querySelectorAll(".nav").forEach((x) => (x.onclick = () => page(x.dataset.page)));
function num(s) {
  return results.filter((x) => x.status === s).length;
}
