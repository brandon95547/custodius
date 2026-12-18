import json
import tempfile
import unittest
from pathlib import Path

from custodius import site


class Site(unittest.TestCase):
    def test_writes_page_and_data(self):
        books = [
            {
                "id": "a1",
                "path": "Arts/Music/x.pdf",
                "category": "Arts",
                "folders": ["Music"],
                "title": "</script>x",
                "author": "",
                "description": "",
                "format": "PDF",
                "size": 10,
                "cover": None,
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            page = site.write(out, books, {"a1": 2}, disc=2, total=3, base="", covers=out)
            self.assertIn("disc 2 of 3", page.read_text())
            data = (out / "_catalog" / "data.js").read_text()
            self.assertNotIn("</script>", data)
            payload = json.loads(data[len("window.CUSTODIUS=") : -2].replace("<\\/", "</"))
            self.assertEqual(payload["books"][0][7], 2)
            self.assertTrue((out / "_catalog" / "app.js").exists())
