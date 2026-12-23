"""Offline tests: local HTTP routes, evidence lookup, and response validation."""

import json
import os
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError

from src.backend.generation import GenerationError, generate, validate_output
from src.backend.knowledge import get_evidence
from src.backend.server import Handler


class GroundingTests(unittest.TestCase):
    def test_reference_lookup(self):
        self.assertEqual([x["id"] for x in get_evidence(["109", "NONEXISTENT"])], ["109"])

    def test_valid_response(self):
        self.assertEqual(
            validate_output({"answer": "Example", "citations": ["109"]}, {"109"})["citations"],
            ["109"],
        )

    def test_unretrieved_article_rejected(self):
        with self.assertRaises(GenerationError):
            validate_output({"answer": "Example", "citations": ["999"]}, {"109"})

    def test_invalid_schema_rejected(self):
        with self.assertRaises(GenerationError):
            validate_output({"answer": 123, "citations": []}, {"109"})

    @patch("src.backend.generation.generation_status", return_value={"available": True})
    def test_explicit_consent_required(self, _):
        with self.assertRaises(GenerationError) as ctx:
            generate({"query": "Test", "ids": ["109"], "consent": False})
        self.assertEqual(ctx.exception.status, 400)

    @patch("src.backend.generation.generation_status", return_value={"available": True})
    def test_no_evidence_rejected(self, _):
        with self.assertRaises(GenerationError) as ctx:
            generate({"query": "Test", "ids": ["999"], "consent": True})
        self.assertEqual(ctx.exception.status, 400)

    @patch.dict(os.environ, {"GROQ_API_KEY": "test-key-not-real", "GROQ_MODEL": "mock-model"})
    @patch("requests.post")
    def test_groq_contract_with_mock_transport(self, mock_request):
        payload = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {"answer": "Synthetic test response", "citations": ["109"]}
                        )
                    }
                }
            ]
        }
        mock_request.return_value.ok = True
        mock_request.return_value.json.return_value = payload
        result = generate({"query": "Synthetic policy", "ids": ["109"], "consent": True})
        self.assertEqual(result["citations"], ["109"])
        self.assertEqual(
            mock_request.call_args.args[0], "https://api.groq.com/openai/v1/chat/completions"
        )
        body = mock_request.call_args.kwargs["json"]
        self.assertEqual(body["model"], "mock-model")
        context = json.loads(body["messages"][1]["content"])
        self.assertEqual([r["id"] for r in context["evidence"]], ["109"])
        self.assertEqual(body["response_format"]["type"], "json_object")
        self.assertEqual(body["max_completion_tokens"], 1500)
        self.assertEqual(
            mock_request.call_args.kwargs["headers"]["Authorization"], "Bearer test-key-not-real"
        )

    @patch.dict(
        os.environ, {"GROQ_API_KEY": "test-key-not-real", "GROQ_MODEL": "openai/gpt-oss-20b"}
    )
    @patch("requests.post")
    def test_groq_http_error(self, mock_request):
        mock_request.return_value.ok = False
        mock_request.return_value.status_code = 403
        with self.assertRaises(GenerationError) as ctx:
            generate({"query": "Synthetic policy", "ids": ["109"], "consent": True})
        self.assertEqual(ctx.exception.status, 502)
        self.assertIn("403", str(ctx.exception))
        self.assertEqual(mock_request.call_args.kwargs["json"]["reasoning_effort"], "low")


class LocalHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_application_route(self):
        with urlopen(self.url) as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"AEGIS AI", response.read())

    def test_status_route(self):
        with urlopen(self.url + "/api/status") as response:
            self.assertIn("available", json.load(response))

    @patch("src.backend.generation.generation_status", return_value={"available": False})
    def test_generation_without_key(self, _):
        request = Request(
            self.url + "/api/generate",
            data=b'{"query":"test","ids":["109"],"consent":true}',
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(HTTPError) as ctx:
            urlopen(request)
        self.assertEqual(ctx.exception.code, 503)


if __name__ == "__main__":
    unittest.main()
