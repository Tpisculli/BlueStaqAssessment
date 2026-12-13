# Test file that utilizes a local SQL to prevent corrupting/cluttering user notes #
###################################################################################

import asyncio
import json
import unittest
from urllib.parse import urlsplit

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

import main


class NotesApiTests(unittest.TestCase):
    def setUp(self):
        self.original_engine = main.engine
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        main.Base.metadata.create_all(bind=self.engine)
        main.engine = self.engine

    def tearDown(self):
        main.engine = self.original_engine
        self.engine.dispose()

    def request(self, method, url, body=None, headers=None):
        return asyncio.run(self._request(method, url, body, headers))

    async def _request(self, method, url, body, headers):
        parsed_url = urlsplit(url)
        request_body = b"" if body is None else json.dumps(body).encode("utf-8")
        request_headers = [(b"host", b"testserver")]

        if body is not None:
            request_headers.append((b"content-type", b"application/json"))
        if headers:
            request_headers.extend(
                (name.lower().encode("latin-1"), value.encode("latin-1"))
                for name, value in headers.items()
            )

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": parsed_url.path,
            "raw_path": parsed_url.path.encode("ascii"),
            "query_string": parsed_url.query.encode("ascii"),
            "root_path": "",
            "headers": request_headers,
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
            "state": {},
        }
        messages = []
        body_sent = False

        async def receive():
            nonlocal body_sent
            if not body_sent:
                body_sent = True
                return {
                    "type": "http.request",
                    "body": request_body,
                    "more_body": False,
                }
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)

        await main.app(scope, receive, send)

        response_start = next(
            message for message in messages if message["type"] == "http.response.start"
        )
        response_body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )
        response_headers = {
            name.decode("latin-1"): value.decode("latin-1")
            for name, value in response_start["headers"]
        }
        is_json = response_headers.get("content-type", "").startswith(
            "application/json"
        )
        data = json.loads(response_body) if response_body and is_json else None
        return response_start["status"], response_headers, data

    def create_note(self, title="Example note", content="Example content"):
        return self.request(
            "POST",
            "/v1/notes",
            {"title": title, "content": content},
        )

    def test_create_and_get_note(self):
        status, _, created = self.create_note()

        self.assertEqual(status, 201)
        self.assertEqual(created["title"], "Example note")
        self.assertEqual(created["content"], "Example content")
        self.assertFalse(created["archived"])
        self.assertIsInstance(created["id"], int)
        self.assertIn("createdAt", created)
        self.assertIn("updatedAt", created)

        get_status, _, fetched = self.request("GET", f"/v1/notes/{created['id']}")
        self.assertEqual(get_status, 200)
        self.assertEqual(fetched, created)

    def test_list_filters_active_and_archived_notes(self):
        _, _, active = self.create_note("Active", "Active content")
        _, _, archived = self.create_note("Archived", "Archived content")
        self.request("POST", f"/v1/notes/{archived['id']}/archive")

        status, _, active_result = self.request("GET", "/v1/notes")
        self.assertEqual(status, 200)
        self.assertEqual([note["id"] for note in active_result["items"]], [active["id"]])

        status, _, archived_result = self.request(
            "GET", "/v1/notes?archived=true"
        )
        self.assertEqual(status, 200)
        self.assertEqual(
            [note["id"] for note in archived_result["items"]], [archived["id"]]
        )

    def test_patch_updates_only_provided_fields(self):
        _, _, created = self.create_note()

        status, _, updated = self.request(
            "PATCH",
            f"/v1/notes/{created['id']}",
            {"title": "Updated title"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Updated title")
        self.assertEqual(updated["content"], created["content"])

    def test_archive_and_restore_note(self):
        _, _, created = self.create_note()

        status, _, archived = self.request(
            "POST", f"/v1/notes/{created['id']}/archive"
        )
        self.assertEqual(status, 200)
        self.assertTrue(archived["archived"])

        status, _, restored = self.request(
            "POST", f"/v1/notes/{created['id']}/restore"
        )
        self.assertEqual(status, 200)
        self.assertFalse(restored["archived"])

    def test_delete_note_and_get_missing_note(self):
        _, _, created = self.create_note()

        status, _, body = self.request("DELETE", f"/v1/notes/{created['id']}")
        self.assertEqual(status, 204)
        self.assertIsNone(body)

        status, _, error = self.request("GET", f"/v1/notes/{created['id']}")
        self.assertEqual(status, 404)
        self.assertEqual(error["detail"], "Note not found")

    def test_invalid_create_payload_returns_validation_error(self):
        status, _, error = self.request(
            "POST", "/v1/notes", {"title": "", "content": ""}
        )

        self.assertEqual(status, 422)
        self.assertIn("detail", error)

    def test_cors_preflight_allows_note_taker_origin(self):
        status, headers, _ = self.request(
            "OPTIONS",
            "/v1/notes",
            headers={
                "Origin": "http://localhost:5500",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        self.assertEqual(status, 200)
        self.assertEqual(
            headers.get("access-control-allow-origin"), "http://localhost:5500"
        )
        self.assertIn("POST", headers.get("access-control-allow-methods", ""))


if __name__ == "__main__":
    unittest.main()
