import tempfile
import unittest
from pathlib import Path

from custodius import scan


class Scan(unittest.TestCase):
    def test_skips_its_own_records_inside_the_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            library = Path(tmp)
            (library / "Arts").mkdir()
            (library / "Arts" / "Book.txt").write_text("a book")
            covers = library / "Custodius" / "covers"
            covers.mkdir(parents=True)
            (covers / "a1.jpg").write_text("a cover")
            catalog = scan.scan(library, library / "Custodius" / "catalog.json")
            self.assertEqual([b["path"] for b in catalog["books"]], ["Arts/Book.txt"])
