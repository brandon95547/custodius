import tempfile
import unittest
import zipfile
from pathlib import Path

from custodius import meta

OPF = """<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:title>The Iliad</dc:title><dc:creator>Homer</dc:creator><dc:description>&lt;p&gt;Rage, goddess.&lt;/p&gt;</dc:description>
<meta name="cover" content="cov"/></metadata>
<manifest><item id="cov" href="img/cover.jpg" media-type="image/jpeg"/></manifest></package>"""
CONTAINER = """<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""


class Meta(unittest.TestCase):
    def test_epub(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.epub"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("META-INF/container.xml", CONTAINER)
                z.writestr("OEBPS/content.opf", OPF)
            info = meta.read(path)
        self.assertEqual(info["title"], "The Iliad")
        self.assertEqual(info["author"], "Homer")
        self.assertEqual(info["description"], "Rage, goddess.")
        self.assertEqual(info["cover_entry"], "OEBPS/img/cover.jpg")

    def test_pdf_info(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.pdf"
            path.write_bytes(b"%PDF-1.4\n1 0 obj<</Title (Phaedo) /Author (Plato)>>endobj\n%%EOF")
            self.assertEqual(meta.read(path), {"title": "Phaedo", "author": "Plato"})

    def test_broken_file_gives_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.epub"
            path.write_bytes(b"not a zip")
            self.assertEqual(meta.read(path), {})
