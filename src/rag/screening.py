"""Bounded numerical screening using retrieved reference IDs, not a legal verdict."""

import re
from .retrieval import normalize_text

# Spelled-out Arabic numbers, so "خمسة عشر يوماً" is read like "15 يوم".
UNITS = {
    "واحد": 1,
    "اثنين": 2,
    "اثنان": 2,
    "ثلاث": 3,
    "ثلاثه": 3,
    "اربع": 4,
    "اربعه": 4,
    "خمس": 5,
    "خمسه": 5,
    "ست": 6,
    "سته": 6,
    "سبع": 7,
    "سبعه": 7,
    "ثمان": 8,
    "ثماني": 8,
    "ثمانيه": 8,
    "تسع": 9,
    "تسعه": 9,
    "عشر": 10,
    "عشره": 10,
}
TENS = {
    "عشرين": 20,
    "عشرون": 20,
    "ثلاثين": 30,
    "ثلاثون": 30,
    "اربعين": 40,
    "اربعون": 40,
    "خمسين": 50,
    "خمسون": 50,
    "ستين": 60,
    "ستون": 60,
    "سبعين": 70,
    "سبعون": 70,
    "ثمانين": 80,
    "ثمانون": 80,
    "تسعين": 90,
    "تسعون": 90,
}
HUNDREDS = {"ميه": 100, "مايه": 100, "ميتين": 200, "مايتين": 200, "ميتان": 200, "مايتان": 200}
DUALS = {
    "يومين": "2 يوم",
    "يومان": "2 يوم",
    "شهرين": "2 شهر",
    "شهران": "2 شهر",
    "ساعتين": "2 ساعه",
    "ساعتان": "2 ساعه",
    "سنتين": "2 سنه",
    "سنتان": "2 سنه",
}
VALUES = {**UNITS, **TENS, **HUNDREDS}
# Wording that can change the meaning of a clause and that no rule below evaluates.
RESTRICTIVE = re.compile(
    r"(?:^| )[وف]?(?:لا يحق|لا يستحق|لا يمنح|لا تمنح|لا يدفع|لا توجد|لا يوجد|ولا|ولن|يحرم|يمنع|يلغي|تلغي|يسقط|تسقط|يفصل|تفصل|فصل الموظف|فصل العامل|انهاء الخدمه|دون|بدون|بلا|غير|الا|باستثناء|ماعدا|ما عدا|نصف|ربع|ثلث|ضعف)(?= |$|[.،؛])"
)
DEDUCTION = re.compile(r"(?:خصم|يخصم|تخصم|حسم|يحسم|تحسم|حسومات|غرامه)")

# Subjects a clause may raise, by the article that would have to check them.
TOPICS = {
    "109": ["اجازه سنويه", "الاجازه السنويه", "اجازات سنويه", "annual leave"],
    "98": ["دوام", "ساعات العمل"],
    "90": ["الراتب الشهري", "راتب الشهري", "الاجر الشهري", "اجر الشهري"],
    "107": ["اضافي"],
    "92": ["قرض"],
    "93": ["حسومات"],
    "101": ["استراحه"],
    "104": ["راحه اسبوعيه", "الراحه الاسبوعيه"],
    "53": ["مده التجربه", "فتره التجربه"],
    "88": ["تصفيه"],
    "none": ["مرضيه", "مكافاه", "ترحيل", "استقاله", "اجازه الزواج"],
}


def spelled_to_digits(s):
    out = []
    total = last = None
    for word in s.split():
        w = word[1:] if total is not None and word.startswith("و") and word != "واحد" else word
        if w in ("عشر", "عشره") and last is not None and last < 10:
            total += 10
            last = None
        elif w in VALUES:
            if total is None or not (word != w or w == "واحد"):
                if total is not None:
                    out.append(str(total))
                total = 0
            total += VALUES[w]
            last = VALUES[w]
        else:
            if total is not None:
                out.append(str(total))
            total = last = None
            out.append(DUALS.get(word, word))
    if total is not None:
        out.append(str(total))
    return re.sub(r"(\d+)\s*(?:بالميه|بالمايه|في الميه|في المايه)", r"\1%", " ".join(out))


TOPIC_START = r"(?:مده التجربه|فتره التجربه|(?:ال)?اجازه السنويه|(?:ال)?اجازه سنويه|(?:ال)?راحه الاسبوعيه|راحه اسبوعيه|(?:ال)?راتب الشهري|(?:ال)?اجر الشهري|(?:ال)?دوام|ساعات العمل|اجمالي الحسومات|مجموع الحسومات|تصفيه المستحقات|تصفيه الحقوق|(?:ال)?اجازه المرضيه)"
JOIN = re.compile(r"\s+و\s*(?=" + TOPIC_START + r")")


def policy_clauses(text):
    return [
        part.strip()
        for sentence in re.split(r"\n+|[؛;!?؟]+|\.(?=\s|$)", normalize_text(text))
        for part in JOIN.split(sentence)
        if part.strip()
    ]


def _screen_clause(policy, index, mode="advanced"):
    text = policy["text"]
    s = spelled_to_digits(normalize_text(text))
    ret = index.retrieve(text, mode, k=5)
    topics = {i for i, words in TOPICS.items() if i != "none" and any(w in s for w in words)}
    if len(topics) > 1:
        return {
            **policy,
            "status": "review",
            "priority": "review",
            "unchecked_text": True,
            "checks": [],
            "evidence": ret["hits"],
            "trace": ret["trace"],
            "actions": [],
        }
    checks = []

    def has(*words):
        return any(normalize_text(w) in s for w in words)

    used = set()
    found = None

    # Remember where each number came from: a number that no rule consumed blocks a "pass".
    def number(pattern):
        nonlocal found
        m = re.search(pattern, s)
        found = m.start(1) if m else None
        return int(m.group(1)) if m else None

    def check(article, observed, limit, op, unit, action):
        nonlocal found
        if observed is not None:
            checks.append(
                dict(
                    id=article,
                    observed=observed,
                    limit=limit,
                    operator=op,
                    unit=unit,
                    violated=observed > limit if op == "max" else observed < limit,
                    action=action,
                    at=found,
                )
            )
            found = None

    if has("إجازة سنوية", "الإجازة السنوية", "إجازات سنوية", "annual leave"):
        years = number(r"(?:بعد|خدمه)\s*(\d+)\s*سن")
        years_at = found
        number(r"(?:اول|خلال)\s*(\d+)\s*سن")
        period_at = found
        value = number(r"(\d+)\s*(?:يوم|ايام|day)")
        if value is not None and (years is not None or has("أول", "جميع الموظفين")):
            used.update((years_at, period_at))
        if years is not None or has("أول", "جميع الموظفين"):
            check(
                "109",
                value,
                30 if years is not None and years >= 5 else 21,
                "min",
                "يوم",
                "مراجعة رصيد الإجازة وفق مدة الخدمة.",
            )
    if (
        has("دوام", "ساعات العمل")
        and has("المعيار")
        and not has("موافقة الوزارة", "تناوب", "موسم", "طوارئ", "جرد")
    ):
        weekly = has("أسبوعي")
        ramadan = has("رمضان")
        if not ramadan or has("المسلمين"):
            check(
                "98",
                number(r"(\d+)\s*ساع"),
                (36 if weekly else 6) if ramadan else (48 if weekly else 8),
                "max",
                "ساعة",
                "مراجعة جدول العمل والاستثناءات.",
            )
    if has("الراتب الشهري", "راتب الشهري", "أجر الشهري"):
        check("90", number(r"كل\s*(\d+)\s*شهر"), 1, "max", "شهر", "مراجعة دورية صرف الأجور.")
    if has("الإضافي", "الإضافية", "overtime") and has("زيادة") and not has("إجازة تعويضية"):
        check(
            "107",
            0 if re.search(r"(?:دون|بدون|بلا)\s*(?:اي\s*)?زياده", s) else number(r"(\d+)\s*[%٪]"),
            50,
            "min",
            "%",
            "مراجعة طريقة احتساب الإضافي.",
        )
    if has("قرض صاحب العمل") and has("خصم", "حسم"):
        check("92", number(r"(\d+)\s*[%٪]"), 10, "max", "%", "مراجعة استقطاع القرض.")
    if has("إجمالي الحسومات", "مجموع الحسومات", "مجموع الخصم") and not has("بموافقة المحكمة"):
        check("93", number(r"(\d+)\s*[%٪]"), 50, "max", "%", "مراجعة الحسومات والاستثناءات.")
    if has("متواصلة", "متتالية") and has("استراحة") and not has("طوارئ", "موافقة الوزارة"):
        check("101", number(r"(\d+)\s*ساع"), 5, "max", "ساعة", "مراجعة توزيع الاستراحات.")
        check("101", number(r"استراحه\s*(\d+)\s*دقيق"), 30, "min", "دقيقة", "مراجعة مدة الاستراحة.")
    if has("الراحة الأسبوعية", "راحة أسبوعية") and has("مدفوعة") and not has("تجميع"):
        check("104", number(r"(\d+)\s*ساع"), 24, "min", "ساعة", "مراجعة الراحة الأسبوعية.")
    if has("مدة التجربة", "فترة التجربة"):
        days = number(r"(\d+)\s*(?:يوم|ايام)")
        if days is not None:
            check("53", days, 180, "max", "يوم", "مراجعة فترة التجربة.")
        else:
            # Six months may be slightly over 180 days, so it is left to a human.
            months = number(r"(\d+)\s*(?:شهر|اشهر)")
            if months != 6:
                check("53", months, 6, "max", "شهر", "مراجعة فترة التجربة.")
    if has("تصفية المستحقات", "تصفية الحقوق") and has("إنهاء صاحب العمل", "إنهاء العامل"):
        check(
            "88",
            number(r"(\d+)\s*(?:يوم|ايام)"),
            14 if has("إنهاء العامل") else 7,
            "max",
            "يوم",
            "مراجعة مهلة تصفية الحقوق.",
        )
    retrieved = {d["id"] for d in ret["hits"]}
    verified = [c for c in checks if c["id"] in retrieved]
    failed = [c for c in verified if c["violated"]]
    used.update(c["at"] for c in verified)
    rest = re.sub(r"دون استثناء (?:نظامي|قضايي)", "", s)
    if any(c["id"] == "107" for c in failed):
        rest = re.sub(r"دون (?:اي )?زياده", "", rest)
    unread = any(m.start() not in used for m in re.finditer(r"\d+", s))
    deduction_checked = any(c["id"] in {"92", "93"} for c in verified)
    checked = {c["id"] for c in verified}
    unchecked = any(i not in checked and any(w in s for w in words) for i, words in TOPICS.items())
    partial = (
        unchecked
        or unread
        or bool(RESTRICTIVE.search(rest))
        or (not deduction_checked and bool(DEDUCTION.search(rest)))
    )
    status = (
        "risk"
        if failed
        else ("pass" if verified and len(verified) == len(checks) and not partial else "review")
    )
    verified = [{k: v for k, v in c.items() if k != "at"} for c in verified]
    return {
        **policy,
        "status": status,
        "unchecked_text": partial,
        "checks": verified,
        "evidence": ret["hits"],
        "trace": ret["trace"],
        "priority": "high"
        if any(c["id"] in {"90", "107", "92", "88", "98"} for c in failed)
        else ("medium" if failed else "review" if status == "review" else "low"),
        "actions": list(dict.fromkeys(c["action"] for c in failed)),
    }


def screen_policy(policy, index, mode="advanced"):
    parts = policy_clauses(policy["text"])
    if len(parts) <= 1:
        return _screen_clause(policy, index, mode)
    items = [_screen_clause({**policy, "text": text}, index, mode) for text in parts]
    status = (
        "risk"
        if any(r["status"] == "risk" for r in items)
        else "pass"
        if all(r["status"] == "pass" for r in items)
        else "review"
    )
    priority = (
        ("high" if any(r["priority"] == "high" for r in items) else "medium")
        if status == "risk"
        else "low"
        if status == "pass"
        else "review"
    )
    evidence = {d["id"]: d for r in items for d in r["evidence"]}
    checks = [{**c, "clause": i} for i, r in enumerate(items, 1) for c in r["checks"]]
    return {
        **policy,
        "status": status,
        "priority": priority,
        "unchecked_text": any(r["unchecked_text"] or r["status"] == "review" for r in items),
        "checks": checks,
        "evidence": list(evidence.values()),
        "trace": {
            **items[0]["trace"],
            "ms": sum(r["trace"]["ms"] for r in items),
            "clauses": len(items),
        },
        "actions": list(dict.fromkeys(a for r in items for a in r["actions"])),
    }
