import io
import json
import os
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from anka.storage import connect, create_chat
import anka.server as server_module
from anka.live_data import (
    LiveDataUnavailable,
    fetch_for_chat,
    get_weather,
    live_data_status,
    search_web,
)


class LiveDataTests(unittest.TestCase):
    def test_pygpt_chat_endpoint_uses_anka_answer_and_memory(self):
        with TemporaryDirectory() as temp:
            db_path = Path(temp) / "anka.db"
            with connect(db_path) as db:
                db.execute("CREATE TABLE legacy_memories (raw_json TEXT NOT NULL)")
                db.execute(
                    "INSERT INTO legacy_memories(raw_json) VALUES(?)",
                    (json.dumps({
                        "id": 1,
                        "content": "Uzundal tercih olarak Python kodlarının adım adım açıklanmasını istiyor.",
                        "importance": 4,
                    }),)
                )
                db.commit()

            captured = {}

            def fake_answer(history, context=""):
                captured["history"] = history
                captured["context"] = context
                return "Ben ANKA'yım."

            httpd = server_module.ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(server_module, "DB", db_path), \
                        patch.object(server_module, "answer", side_effect=fake_answer):
                    body = json.dumps({
                        "messages": [
                            {"role": "system", "content": "Adın ANKA."},
                            {"role": "user", "content": "Python tercihimi hatırlıyor musun?"},
                        ]
                    }).encode("utf-8")
                    request = Request(
                        f"http://127.0.0.1:{httpd.server_address[1]}/api/agent/answer",
                        data=body,
                        headers={"Content-Type": "application/json"},
                    )
                    with urlopen(request, timeout=3) as response:
                        payload = json.load(response)
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=3)

        self.assertEqual(payload["reply"], "Ben ANKA'yım.")
        self.assertEqual(payload["memory_matches"], 1)
        self.assertEqual(captured["history"][-1]["role"], "user")
        self.assertIn("adım adım", captured["context"])

    def test_pygpt_chat_endpoint_rejects_malformed_or_oversized_history(self):
        httpd = server_module.ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            for messages in (
                [],
                [{"role": "tool", "content": "x"}],
                [{"role": "user", "content": "x" * 20001}],
            ):
                body = json.dumps({"messages": messages}).encode("utf-8")
                request = Request(
                    f"http://127.0.0.1:{httpd.server_address[1]}/api/agent/answer",
                    data=body,
                    headers={"Content-Type": "application/json"},
                )
                with self.assertRaises(HTTPError) as error:
                    urlopen(request, timeout=3)
                self.assertIn(error.exception.code, (400, 413))
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=3)

    def test_pygpt_openai_chat_endpoint_supports_json_and_sse(self):
        with TemporaryDirectory() as temp:
            db_path = Path(temp) / "anka.db"
            with connect(db_path) as db:
                db.execute("CREATE TABLE legacy_memories (raw_json TEXT NOT NULL)")
                db.commit()

            httpd = server_module.ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(server_module, "DB", db_path), \
                        patch.object(server_module, "answer", return_value="Ben ANKA'yım."):
                    endpoint = f"http://127.0.0.1:{httpd.server_address[1]}/v1/chat/completions"
                    payload = {
                        "model": "benim-anka",
                        "messages": [
                            {"role": "system", "content": "Sen ANKA'sın."},
                            {"role": "user", "content": "Sen kimsin?"},
                        ],
                    }
                    request = Request(
                        endpoint,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                    )
                    with urlopen(request, timeout=3) as response:
                        completion = json.load(response)

                    self.assertEqual(completion["object"], "chat.completion")
                    self.assertEqual(completion["model"], "benim-anka")
                    self.assertEqual(
                        completion["choices"][0]["message"]["content"],
                        "Ben ANKA'yım.",
                    )

                    payload["stream"] = True
                    request = Request(
                        endpoint,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                    )
                    with urlopen(request, timeout=3) as response:
                        stream = response.read().decode("utf-8")
                    self.assertIn("text/event-stream", response.headers.get("Content-Type", ""))
                    self.assertIn('"content": "Ben ANKA\'yım."', stream)
                    self.assertTrue(stream.endswith("data: [DONE]\n\n"))
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=3)

    def test_pygpt_memory_endpoint_returns_relevant_read_only_records(self):
        with TemporaryDirectory() as temp:
            db_path = Path(temp) / "anka.db"
            with connect(db_path) as db:
                db.execute(
                    "CREATE TABLE legacy_memories (raw_json TEXT NOT NULL)"
                )
                db.execute(
                    "INSERT INTO legacy_memories(raw_json) VALUES(?)",
                    (json.dumps({
                        "id": 1,
                        "content": "Uzundal Python kodlarını adım adım öğrenmeyi tercih ediyor.",
                        "importance": 4,
                        "source": "eski ANKA",
                        "category": "tercih",
                    }),)
                )
                db.commit()

            httpd = server_module.ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(server_module, "DB", db_path):
                    request = Request(
                        f"http://127.0.0.1:{httpd.server_address[1]}/api/agent/memories?q=Python"
                    )
                    with urlopen(request, timeout=3) as response:
                        payload = json.load(response)
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=3)

            self.assertEqual(len(payload["matches"]), 1)
            self.assertIn("Python", payload["matches"][0]["content"])
            self.assertIn("güvenilmeyen", payload["notice"])
            with connect(db_path) as db:
                self.assertEqual(
                    db.execute("SELECT COUNT(*) FROM legacy_memories").fetchone()[0],
                    1,
                )

    def test_pygpt_memory_endpoint_rejects_empty_or_oversized_queries(self):
        httpd = server_module.ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            for query in ("", "x" * 501):
                request = Request(
                    f"http://127.0.0.1:{httpd.server_address[1]}/api/agent/memories?"
                    f"{urlencode({'q': query})}"
                )
                with self.assertRaises(HTTPError) as error:
                    urlopen(request, timeout=3)
                self.assertEqual(error.exception.code, 400)
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=3)

    def test_weather_uses_explicit_city_and_open_meteo(self):
        responses = [
            {
                "results": [{
                    "name": "Osmaniye", "admin1": "Osmaniye", "country": "Türkiye",
                    "latitude": 37.07, "longitude": 36.25
                }]
            },
            {
                "timezone": "Europe/Istanbul",
                "current": {
                    "time": "2026-10-25T12:00", "temperature_2m": 23.0,
                    "apparent_temperature": 24.0, "relative_humidity_2m": 50,
                    "precipitation": 0.0, "wind_speed_10m": 8.0, "weather_code": 1
                }
            }
        ]
        requests = []

        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        def fake_urlopen(request, timeout):
            requests.append(request)
            return Response(json.dumps(responses.pop(0)).encode("utf-8"))

        with patch("anka.live_data.urlopen", side_effect=fake_urlopen):
            result = get_weather("Bugün Osmaniye'de hava nasıl?")

        self.assertEqual(result["location"], "Osmaniye, Osmaniye, Türkiye")
        self.assertEqual(result["description"], "Çoğunlukla açık")
        self.assertEqual(len(requests), 2)
        self.assertEqual(parse_qs(urlparse(requests[0].full_url).query)["name"], ["Osmaniye"])
        self.assertIn("api.open-meteo.com", requests[1].full_url)

    def test_weather_request_adds_live_context_without_searching(self):
        weather = {
            "location": "Osmaniye, Türkiye",
            "current": {"time": "12:00", "temperature_2m": 20, "weather_code": 0},
            "timezone": "Europe/Istanbul",
            "description": "Açık",
            "source": "Open-Meteo"
        }
        with patch("anka.live_data.get_weather", return_value=weather), \
                patch("anka.live_data.search_web") as search:
            result = fetch_for_chat("Bugün Osmaniye'de hava nasıl?")

        self.assertIn("20 °C", result["context"])
        self.assertEqual(result["sources"], ["Open-Meteo"])
        search.assert_not_called()

    def test_current_weather_does_not_make_web_request(self):
        weather = {
            "location": "Osmaniye, Türkiye",
            "current": {"time": "12:00", "temperature_2m": 20, "weather_code": 0},
            "timezone": "Europe/Istanbul",
            "description": "Açık",
            "source": "Open-Meteo"
        }
        with patch("anka.live_data.get_weather", return_value=weather), \
                patch("anka.live_data.search_web") as search:
            result = fetch_for_chat("Güncel Osmaniye hava durumu nasıl?")

        self.assertEqual(result["sources"], ["Open-Meteo"])
        search.assert_not_called()

    def test_you_com_free_profile_status_needs_no_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            status = live_data_status()
        self.assertEqual(status["web_search_provider"], "You.com")
        self.assertFalse(status["web_search_requires_api_key"])
        self.assertEqual(status["web_search_plan"], "free MCP, 100 queries/day")

    def test_web_search_request_adds_source_context(self):
        result = {
            "results": [{
                "title": "Güncel kaynak",
                "url": "https://example.com/news",
                "description": "Kısa özet"
            }],
            "source": "You.com"
        }
        with patch("anka.live_data.search_web", return_value=result):
            live = fetch_for_chat("İnternette ara: bugünkü teknoloji haberleri")

        self.assertIn("Kısa özet", live["context"])
        self.assertIn("https://example.com/news", live["context"])
        self.assertIn("yayın tarihi veya saati yalnızca sonuçta açıkça verilmişse", live["context"])
        self.assertIn("'ölçüm zamanı' ifadesini web sonuçları için kullanma", live["context"])
        self.assertEqual(live["sources"], ["You.com"])

    def test_super_lig_latest_scores_trigger_web_search(self):
        with patch("anka.live_data.search_web", return_value={
            "results": [{
                "title": "Son maçlar",
                "url": "https://example.com/super-lig",
                "description": "Güncel skorlar"
            }],
            "source": "You.com"
        }) as search:
            live = fetch_for_chat(
                "Süper Lig'de oynanan son maçların skorlarını verir misin?"
            )

        self.assertIn("Güncel skorlar", live["context"])
        self.assertIn("sonuçları ayrı maddeler halinde ver", live["context"])
        self.assertIn("bunu açıkça söyle ve sayı uydurma", live["context"])
        self.assertEqual(live["sources"], ["You.com"])
        query = search.call_args.args[0]
        self.assertIn("maç sonuçları skorları", query)

    def test_chat_api_injects_live_context_and_returns_sources(self):
        with TemporaryDirectory() as temp:
            db_path = Path(temp) / "anka.db"
            with connect(db_path) as db:
                chat_id = create_chat(db)

            captured = {}

            def fake_answer(history, context=""):
                captured["context"] = context
                return "Osmaniye'de hava açık."

            httpd = server_module.ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(server_module, "DB", db_path), \
                        patch.object(server_module, "fetch_for_chat", return_value={
                            "context": "Open-Meteo ölçümü: 20 °C",
                            "sources": ["Open-Meteo"]
                        }), \
                        patch.object(server_module, "answer", side_effect=fake_answer):
                    body = json.dumps({
                        "chat_id": chat_id,
                        "message": "Bugün Osmaniye'de hava nasıl?"
                    }).encode("utf-8")
                    request = Request(
                        f"http://127.0.0.1:{httpd.server_address[1]}/api/chat",
                        data=body,
                        headers={"Content-Type": "application/json"}
                    )
                    with urlopen(request, timeout=3) as response:
                        payload = json.load(response)
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=3)

        self.assertIn("Open-Meteo ölçümü", captured["context"])
        self.assertEqual(payload["live_sources"], ["Open-Meteo"])
        self.assertEqual(payload["reply"], "Osmaniye'de hava açık.")

    def test_web_search_uses_keyless_you_com_mcp_and_returns_https_sources(self):
        captured = []

        class Response(io.BytesIO):
            def __init__(self, body, headers=None):
                super().__init__(body)
                self.headers = headers or {}

        def fake_urlopen(request, timeout):
            captured.append((request, timeout))
            if len(captured) == 1:
                return Response(json.dumps({
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "serverInfo": {"name": "You.com", "version": "1"}
                    }
                }).encode("utf-8"), {"Mcp-Session-Id": "session-1"})
            if len(captured) == 2:
                return Response(b"")
            return Response(json.dumps({
                "jsonrpc": "2.0",
                "id": 2,
                "result": {
                    "structuredContent": {
                        "results": [
                            {"title": "Güncel kaynak", "url": "https://example.com/news", "description": "Özet"},
                            {"title": "Atlanan kaynak", "url": "http://example.com", "description": "Güvensiz"}
                        ]
                    }
                }
            }).encode("utf-8"), {"Content-Type": "application/json"})

        with patch.dict(os.environ, {}, clear=True), \
                patch("anka.live_data.urlopen", side_effect=fake_urlopen):
            result = search_web("güncel teknoloji haberleri")

        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["url"], "https://example.com/news")
        self.assertEqual(result["source"], "You.com")
        self.assertEqual(len(captured), 3)
        self.assertEqual(captured[0][0].full_url, "https://api.you.com/mcp?profile=free")
        initialized = json.loads(captured[0][0].data)
        self.assertEqual(initialized["method"], "initialize")
        self.assertEqual(json.loads(captured[1][0].data)["method"], "notifications/initialized")
        call = json.loads(captured[2][0].data)
        self.assertEqual(call["method"], "tools/call")
        self.assertEqual(call["params"]["name"], "you-search")
        self.assertEqual(call["params"]["arguments"]["query"], "güncel teknoloji haberleri")
        self.assertEqual(call["params"]["_meta"]["com.you.com/search"]["country"], "TR")
        self.assertNotIn("Authorization", captured[0][0].headers)
        self.assertEqual(captured[2][0].get_header("Mcp-session-id"), "session-1")


if __name__ == "__main__":
    unittest.main()
