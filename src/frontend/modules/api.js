if (location.protocol === "http:" || location.protocol === "https:")
  fetch("/api/status")
    .then((r) => r.json())
    .then((x) => {
      generatedAvailable = x.available;
      $("llmstatus").textContent = x.available
        ? "Groq: مهيأ · " + x.model
        : "التوليد اللغوي: غير مهيأ";
      $("neuralStatus").textContent = x.neural_dependencies
        ? "المكتبات متوفرة. يتم تحميل النموذج وإنشاء الفهرس عند أول استرجاع عصبي."
        : "يتطلب هذا المسار مكتبات requirements-rag.txt وإعادة تشغيل الخادم.";
    })
    .catch(() => {});

async function postJSON(path, data) {
  if (location.protocol === "file:")
    throw Error("الخادم المحلي غير متصل. يمكن تشغيله بواسطة START_WINDOWS.bat.");
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const o = await r.json();
  if (!r.ok) throw Error(o.error || "تعذر الطلب");
  return o;
}
