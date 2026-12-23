import json, unittest
from pathlib import Path
from src.rag.retrieval import ReferenceIndex
from src.rag.evaluation import evaluate
from src.rag.documents import extract_document, split_clauses
from src.rag.screening import screen_policy

ROOT = Path(__file__).resolve().parents[1]


class RAGPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data/processed/index.json").read_text(encoding="utf-8"))
        cls.index = ReferenceIndex(cls.data["docs"], neural=False)

    def test_all_modes(self):
        for mode in ("naive", "hybrid", "advanced"):
            ret = self.index.retrieve("كم الإجازة السنوية للموظف؟", mode, 3)
            self.assertIn("109", [d["id"] for d in ret["hits"]])
            self.assertIn("offline", ret["trace"]["backend"])

    def test_corpus_ids_and_chunks(self):
        self.assertEqual(len(self.index.ids), 21)
        self.assertGreater(len(self.index.children), 21)
        self.assertEqual(len(self.index.child_ids), len(set(self.index.child_ids)))

    def test_evaluation(self):
        rows, details = evaluate(self.index, self.data["tests"])
        self.assertEqual(len(details), 84)
        for row in rows:
            self.assertGreaterEqual(row["Hit@3"], row["Hit@1"])

    def test_local_text_ingestion(self):
        raw = (ROOT / "data/samples/sample_policy.txt").read_bytes()
        result = extract_document("sample.txt", raw)
        clauses = split_clauses(result)
        self.assertEqual(len(clauses), 3)
        self.assertTrue(all("page" in c for c in clauses))

    def test_policy_screening(self):
        p = {"text": "الإجازة السنوية 14 يوم لجميع الموظفين في أول 5 سنوات."}
        r = screen_policy(p, self.index)
        self.assertEqual(r["status"], "risk")
        self.assertIn("109", [c["id"] for c in r["checks"]])

    def test_no_numerical_policy(self):
        self.assertEqual(
            screen_policy({"text": "الإجازة السنوية حسب قرار المدير."}, self.index)["status"],
            "review",
        )

    def test_reject_wrong_type(self):
        with self.assertRaises(ValueError):
            extract_document("test.exe", b"not a document")

    def test_pdf_with_no_text(self):
        import io
        from pypdf import PdfWriter

        w = PdfWriter()
        w.add_blank_page(width=72, height=72)
        out = io.BytesIO()
        w.write(out)
        with self.assertRaises(ValueError):
            extract_document("empty.pdf", out.getvalue())

    def test_wording_that_used_to_be_missed(self):
        for text, expected in [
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
        ]:
            with self.subTest(text=text):
                self.assertEqual(screen_policy({"text": text}, self.index)["status"], expected)

    def test_clause_value_binding(self):
        result = screen_policy(
            {"text": "مدة التجربة 90 يوم والإجازة السنوية لجميع الموظفين 10 أيام"}, self.index
        )
        self.assertEqual(result["status"], "risk")
        self.assertEqual(
            [(c["id"], c["observed"], c["clause"]) for c in result["checks"]],
            [("53", 90, 1), ("109", 10, 2)],
        )
        for text, expected in [
            ("مدة التجربة 90 يوم. والإجازة السنوية لجميع الموظفين 21 يوم", "pass"),
            ("الإجازة السنوية 21 يوم لجميع الموظفين ويفصل الموظف إذا طلبها", "review"),
            ("مدة التجربة 90 يوم الإجازة السنوية لجميع الموظفين 10 أيام", "review"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(screen_policy({"text": text}, self.index)["status"], expected)
