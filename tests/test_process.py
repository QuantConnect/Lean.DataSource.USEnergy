"""Tests for the EIA bulk file download in process.ipynb.

The download cell is taken from the notebook itself and executed with a stand-in requests module
that serves an in-memory ZIP, so the test covers the notebook's code, not a copy of it. Only the
standard library is needed.

Run from the repo root:
    python tests/test_process.py
"""
import io
import json
import os
import unittest
from types import SimpleNamespace
from zipfile import ZipFile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTEBOOK = os.path.join(REPO, "process.ipynb")
URL = "https://api.eia.gov/bulk/PET.zip"
RECORD = {"series_id": "PET.RWTC.D", "f": "D", "data": [["20261218", 71.5]]}


class StubRequests:
    def __init__(self, content):
        self.content = content
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return SimpleNamespace(content=self.content)


def zipped(name, text):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as zip_file:
        zip_file.writestr(name, text)
    return buffer.getvalue()


def load_download(requests):
    with open(NOTEBOOK, encoding="utf-8") as file:
        cells = json.load(file)["cells"]
    source = next(
        "".join(cell["source"]) for cell in cells
        if cell["cell_type"] == "code" and "def download(" in "".join(cell["source"])
    )
    namespace = {"requests": requests, "io": io, "json": json, "ZipFile": ZipFile}
    exec(source, namespace)
    return namespace["download"]


class DownloadTests(unittest.TestCase):
    def test_downloads_with_the_default_user_agent_and_decodes_the_records(self):
        requests = StubRequests(zipped("PET.txt", json.dumps(RECORD) + "\n"))

        content = load_download(requests)(URL)

        self.assertEqual([RECORD], content)
        self.assertEqual(1, len(requests.calls))
        url, kwargs = requests.calls[0]
        self.assertEqual(URL, url)
        headers = {name.lower() for name in kwargs.get("headers") or {}}
        self.assertNotIn("user-agent", headers)


if __name__ == "__main__":
    unittest.main()
