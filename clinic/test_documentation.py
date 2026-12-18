import json
import re
from pathlib import Path
from uuid import uuid4

from rest_framework.test import APITestCase

ROOT = Path(__file__).resolve().parent.parent


class DocumentationTests(APITestCase):
    def test_docs(self):
        self.assertContains(self.client.get("/api/docs/"), "SwaggerUIBundle")
        self.assertEqual(self.client.get("/api/docs/settings.py").status_code, 404)
        self.assertEqual(self.client.post("/api/schema/").status_code, 405)

    def test_collection_against_schema_and_api(self):
        """Replay the collection with DRF, substituting the runner's local variables."""
        response = self.client.get("/api/schema/")
        spec = json.loads(b"".join(response.streaming_content))
        collection = json.loads((ROOT / "docs/WhatBytes.postman_collection.json").read_text())
        remaining = {(method, path) for path, ops in spec["paths"].items() for method in ops}
        values = {"baseUrl": "", "runId": str(uuid4()), "demoPassword": "Demo!" + str(uuid4())}

        def expand(text):
            return re.sub(r"{{(\w+)}}", lambda m: str(values[m[1]]), text)

        for item in collection["item"]:
            request = item["request"]
            method = request["method"].lower()
            path = expand(request["url"])
            template = re.sub(r"/\d+/", "/{id}/", path)
            remaining.remove((method, template))
            operation = spec["paths"][template][method]
            headers = {}
            if request.get("auth", {}).get("type") != "noauth":
                token = expand(collection["auth"]["bearer"][0]["value"])
                headers["HTTP_AUTHORIZATION"] = "Bearer " + token
            raw = request.get("body", {}).get("raw", "null")
            response = getattr(self.client, method)(path, json.loads(expand(raw)), format="json", **headers)
            self.assertIn(str(response.status_code), operation["responses"], item["name"])
            self.assertTrue(200 <= response.status_code < 300, item["name"])
            for event in item["event"]:
                for line in event["script"]["exec"]:
                    match = re.search(r'pm.variables.set\("(\w+)", pm.response.json\(\).(\w+)\)', line)
                    if match:
                        values[match[1]] = response.data[match[2]]
        self.assertFalse(remaining)
