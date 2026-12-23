/* Bounded policy checks. A retrieved reference is required for every finding. */
(function (root) {
  const { normalize } = typeof module !== "undefined" ? require("./text.js") : root.AegisText;
  // Spelled-out Arabic numbers, so "خمسة عشر يوماً" is read like "15 يوم".
  const UNITS = {
    واحد: 1,
    اثنين: 2,
    اثنان: 2,
    ثلاث: 3,
    ثلاثه: 3,
    اربع: 4,
    اربعه: 4,
    خمس: 5,
    خمسه: 5,
    ست: 6,
    سته: 6,
    سبع: 7,
    سبعه: 7,
    ثمان: 8,
    ثماني: 8,
    ثمانيه: 8,
    تسع: 9,
    تسعه: 9,
    عشر: 10,
    عشره: 10,
  };
  const TENS = {
    عشرين: 20,
    عشرون: 20,
    ثلاثين: 30,
    ثلاثون: 30,
    اربعين: 40,
    اربعون: 40,
    خمسين: 50,
    خمسون: 50,
    ستين: 60,
    ستون: 60,
    سبعين: 70,
    سبعون: 70,
    ثمانين: 80,
    ثمانون: 80,
    تسعين: 90,
    تسعون: 90,
  };
  const HUNDREDS = { ميه: 100, مايه: 100, ميتين: 200, مايتين: 200, ميتان: 200, مايتان: 200 };
  const DUALS = {
    يومين: "2 يوم",
    يومان: "2 يوم",
    شهرين: "2 شهر",
    شهران: "2 شهر",
    ساعتين: "2 ساعه",
    ساعتان: "2 ساعه",
    سنتين: "2 سنه",
    سنتان: "2 سنه",
  };
  function digits(s) {
    const out = [];
    let total = null,
      last = null;
    const flush = () => {
      if (total !== null) out.push(String(total));
      total = last = null;
    };
    for (const word of s.split(/\s+/)) {
      const w = total !== null && word.startsWith("و") && word !== "واحد" ? word.slice(1) : word;
      const teen = (w === "عشر" || w === "عشره") && last !== null && last < 10;
      const value =
        w === "احد" || w === "اثنا" || w === "اثني"
          ? null
          : (UNITS[w] ?? TENS[w] ?? HUNDREDS[w] ?? null);
      if (teen) {
        total += 10;
        last = null;
      } else if (value !== null) {
        const joins = total !== null && (word !== w || w === "واحد");
        if (!joins) {
          flush();
          total = 0;
        }
        total += value;
        last = value;
      } else {
        flush();
        out.push(DUALS[word] ?? word);
      }
    }
    flush();
    return out.join(" ").replace(/(\d+)\s*(?:بالميه|بالمايه|في الميه|في المايه)/g, "$1%");
  }
  // Wording that can change the meaning of a clause and that no rule below evaluates.
  const RESTRICTIVE =
    /(?:^| )[وف]?(?:لا يحق|لا يستحق|لا يمنح|لا تمنح|لا يدفع|لا توجد|لا يوجد|ولا|ولن|يحرم|يمنع|يلغي|تلغي|يسقط|تسقط|يفصل|تفصل|فصل الموظف|فصل العامل|انهاء الخدمه|دون|بدون|بلا|غير|الا|باستثناء|ماعدا|ما عدا|نصف|ربع|ثلث|ضعف)(?= |$|[.،؛])/;
  const DEDUCTION = /(?:خصم|يخصم|تخصم|حسم|يحسم|تحسم|حسومات|غرامه)/;
  // Subjects a clause may raise, by the article that would have to check them.
  const TOPICS = {
    109: ["اجازه سنويه", "الاجازه السنويه", "اجازات سنويه", "annual leave"],
    98: ["دوام", "ساعات العمل"],
    90: ["الراتب الشهري", "راتب الشهري", "الاجر الشهري", "اجر الشهري"],
    107: ["اضافي"],
    92: ["قرض"],
    93: ["حسومات"],
    101: ["استراحه"],
    104: ["راحه اسبوعيه", "الراحه الاسبوعيه"],
    53: ["مده التجربه", "فتره التجربه"],
    88: ["تصفيه"],
    none: ["مرضيه", "مكافاه", "ترحيل", "استقاله", "اجازه الزواج"],
  };
  // Segment independent provisions before binding numeric values to a rule.
  const TOPIC_START =
    "(?:مده التجربه|فتره التجربه|(?:ال)?اجازه السنويه|(?:ال)?اجازه سنويه|(?:ال)?راحه الاسبوعيه|راحه اسبوعيه|(?:ال)?راتب الشهري|(?:ال)?اجر الشهري|(?:ال)?دوام|ساعات العمل|اجمالي الحسومات|مجموع الحسومات|تصفية المستحقات|تصفيه المستحقات|تصفيه الحقوق|(?:ال)?اجازه المرضيه)";
  const JOIN = new RegExp("\\s+و\\s*(?=" + TOPIC_START + ")", "g");
  function clauses(text) {
    return normalize(text)
      .split(/\n+|[؛;!?؟]+|\.(?=\s|$)/)
      .flatMap((s) => s.split(JOIN))
      .map((s) => s.trim())
      .filter(Boolean);
  }
  function createScreening(retrieve) {
    // Rules only operate when matching explicit policy text and the cited article was retrieved.
    // Unsupported wording / exception scope is referred to human review, not certified.
    function screenClause(policy, mode = "advanced") {
      const q = policy.text,
        s = digits(normalize(q)),
        ret = retrieve(q, mode, 5);
      const h = ret.hits;
      const topics = Object.entries(TOPICS)
        .filter(([id, words]) => id !== "none" && words.some((w) => s.includes(w)))
        .map(([id]) => id);
      if (new Set(topics).size > 1)
        return {
          ...policy,
          status: "review",
          severity: "review",
          explanation: "توجد موضوعات متداخلة لم يمكن عزل قيمها رقميًا؛ تتطلب مراجعة بشرية.",
          actions: [],
          checks: [],
          evidence: h,
          trace: ret.trace,
        };
      let applicable = [],
        result = null;
      const has = (...words) => words.some((w) => s.includes(normalize(w)));
      const used = new Set();
      let found = null;
      // Remember where each number came from: a number that no rule consumed blocks a "pass".
      const number = (re) => {
        const m = s.match(re);
        found = m ? m.index + m[0].indexOf(m[1]) : null;
        return m ? Number(m[1]) : null;
      };
      const detected = (id, value, limit, op, unit, action) => {
        if (value === null || !Number.isFinite(value)) return;
        const violated = op === "max" ? value > limit : value < limit;
        applicable.push({
          id,
          observed: value,
          limit,
          unit,
          operator: op,
          violated,
          action,
          at: found,
        });
        found = null;
      };
      if (has("إجازة سنوية", "الإجازة السنوية", "إجازات سنوية", "annual leave")) {
        const years = number(/(?:بعد|خدمه)\s*(\d+)\s*سن/),
          yearsAt = found;
        number(/(?:اول|خلال)\s*(\d+)\s*سن/);
        const periodAt = found;
        const v = number(/(\d+)\s*(?:يوم|ايام|day)/);
        if (v !== null && (years !== null || has("أول", "جميع الموظفين"))) {
          used.add(yearsAt);
          used.add(periodAt);
        }
        if (v !== null && (years !== null || has("أول", "جميع الموظفين")))
          detected(
            "109",
            v,
            years !== null && years >= 5 ? 30 : 21,
            "min",
            "يوم",
            "مواءمة الحد السنوي مع مدة الخدمة ومراجعة الرصيد.",
          );
      }
      if (
        has("دوام", "الدوام", "ساعات العمل") &&
        has("المعيار") &&
        !has("موافقة الوزارة", "تناوب", "موسم", "طوارئ", "جرد")
      ) {
        let weekly = has("أسبوعي"),
          ramadan = has("رمضان");
        if (!ramadan || has("المسلمين"))
          detected(
            "98",
            number(/(\d+)\s*ساع/),
            ramadan ? (weekly ? 36 : 6) : weekly ? 48 : 8,
            "max",
            "ساعة",
            "تعديل جدول العمل والتحقق من الاستثناءات المعتمدة.",
          );
      }
      if (has("راتب الشهري", "أجر الشهري", "الراتب الشهري"))
        detected(
          "90",
          number(/كل\s*(\d+)\s*شهر/),
          1,
          "max",
          "شهر",
          "ضبط جدول الصرف الشهري والتحقق من سجلات الرواتب.",
        );
      if (
        has("الإضافي", "الإضافية", "overtime") &&
        has("زيادة", "زياده", "زيادة أجر") &&
        !has("إجازة تعويضية")
      )
        detected(
          "107",
          /(?:دون|بدون|بلا)\s*(?:اي\s*)?زياده/.test(s) ? 0 : number(/(\d+)\s*[%٪]/),
          50,
          "min",
          "%",
          "مراجعة معادلة الأجر الإضافي وأساس احتساب الزيادة.",
        );
      if (has("قرض صاحب العمل") && has("خصم", "حسم"))
        detected("92", number(/(\d+)\s*[%٪]/), 10, "max", "%", "مراجعة نسب استقطاع قروض المنشأة.");
      if (has("إجمالي الحسومات", "مجموع الحسومات", "مجموع الخصم") && !has("بموافقة المحكمة"))
        detected(
          "93",
          number(/(\d+)\s*[%٪]/),
          50,
          "max",
          "%",
          "مراجعة مجموع الحسومات والاستثناءات القضائية.",
        );
      if (has("متواصلة", "متتالية") && has("استراحة") && !has("طوارئ", "موافقة الوزارة")) {
        detected(
          "101",
          number(/(\d+)\s*ساع/),
          5,
          "max",
          "ساعة",
          "إعادة توزيع الاستراحات والتحقق من استثناءات طبيعة العمل.",
        );
        detected(
          "101",
          number(/استراحه\s*(\d+)\s*دقيق/),
          30,
          "min",
          "دقيقة",
          "تعديل مدة الاستراحة اليومية.",
        );
      }
      if (has("الراحة الأسبوعية", "راحة أسبوعية") && has("مدفوعة") && !has("تجميع"))
        detected("104", number(/(\d+)\s*ساع/), 24, "min", "ساعة", "مراجعة جدول الراحة الأسبوعية.");
      if (has("مدة التجربة", "فترة التجربة")) {
        const days = number(/(\d+)\s*(?:يوم|ايام)/),
          action = "تعديل مدة التجربة في العقود ومراجعة اللائحة.";
        if (days !== null) detected("53", days, 180, "max", "يوم", action);
        // Six months may be slightly over 180 days, so it is left to a human.
        else {
          const months = number(/(\d+)\s*(?:شهر|اشهر)/);
          if (months !== 6) detected("53", months, 6, "max", "شهر", action);
        }
      }
      if (has("تصفية المستحقات", "تصفية الحقوق") && has("إنهاء صاحب العمل", "إنهاء العامل"))
        detected(
          "88",
          number(/(\d+)\s*(?:يوم|ايام)/),
          has("إنهاء العامل") ? 14 : 7,
          "max",
          "يوم",
          "مراجعة إجراءات المخالصة والمدة النظامية.",
        );
      // A retrieved article is mandatory; lexical detection alone cannot authorize the finding.
      const verified = applicable.filter((c) => h.some((d) => d.id === c.id));
      const fails = verified.filter((c) => c.violated);
      verified.forEach((c) => used.add(c.at));
      let rest = s
        .replace(/دون استثناء (?:نظامي|قضايي)/g, "")
        .replace(/دون (?:اي )?زياده/g, fails.some((c) => c.id === "107") ? "" : "$&");
      const unread = [...s.matchAll(/\d+/g)].some((m) => !used.has(m.index));
      const deductionChecked = verified.some((c) => c.id === "92" || c.id === "93");
      const unchecked = Object.entries(TOPICS).some(
        ([id, words]) => words.some((w) => s.includes(w)) && !verified.some((c) => c.id === id),
      );
      const partial =
        unchecked ||
        unread ||
        RESTRICTIVE.test(rest) ||
        (!deductionChecked && DEDUCTION.test(rest));
      const status = fails.length
        ? "risk"
        : verified.length && verified.length === applicable.length && !partial
          ? "pass"
          : "review";
      let severity =
        status === "risk"
          ? fails.some((c) => ["90", "107", "92", "88", "98"].includes(c.id))
            ? "high"
            : "medium"
          : status === "review"
            ? "review"
            : "low";
      const explanation =
        status === "risk"
          ? fails
              .map(
                (c) =>
                  `القيمة المذكورة ${c.observed} ${c.unit}؛ الحد ${c.operator === "max" ? "الأعلى" : "الأدنى"} ${c.limit} ${c.unit} [م${c.id}].`,
              )
              .join(" ")
          : status === "pass"
            ? "لم يظهر تعارض في القيم المحددة التي أمكن فحصها؛ لا يعني ذلك اعتماد السياسة كاملة."
            : "المعلومات أو المرجع غير كافيين للفحص الآلي. تحتاج السياسة إلى مراجعة بشرية.";
      const note =
        partial && verified.length ? " في النص أجزاء لم تُفحص آلياً وتحتاج مراجعة بشرية." : "";
      const actions = [...new Set(fails.map((c) => c.action))];
      return {
        ...policy,
        status,
        severity,
        explanation: explanation + (status === "pass" ? "" : note),
        actions,
        checks: verified.map(({ at, ...c }) => c),
        evidence: h,
        trace: ret.trace,
      };
    }
    function screen(policy, mode = "advanced") {
      const parts = clauses(policy.text);
      if (parts.length <= 1) return screenClause(policy, mode);
      const items = parts.map((text) => screenClause({ ...policy, text }, mode));
      const checks = items.flatMap((r, i) => r.checks.map((c) => ({ ...c, clause: i + 1 }))),
        evidence = [...new Map(items.flatMap((r) => r.evidence).map((d) => [d.id, d])).values()];
      const status = items.some((r) => r.status === "risk")
        ? "risk"
        : items.every((r) => r.status === "pass")
          ? "pass"
          : "review";
      const severity =
        status === "risk"
          ? items.some((r) => r.severity === "high")
            ? "high"
            : "medium"
          : status === "pass"
            ? "low"
            : "review";
      return {
        ...policy,
        status,
        severity,
        checks,
        evidence,
        actions: [...new Set(items.flatMap((r) => r.actions))],
        explanation: items.map((r, i) => "البند " + (i + 1) + ": " + r.explanation).join(" "),
        trace: {
          ...items[0].trace,
          ms: items.reduce((a, r) => a + r.trace.ms, 0),
          clauses: items.length,
        },
      };
    }
    return screen;
  }
  const api = { createScreening };
  if (typeof module !== "undefined") module.exports = api;
  else root.AegisScreening = api;
})(globalThis);
