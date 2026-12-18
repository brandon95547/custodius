import unittest

from custodius.names import title_and_author


class TitleAndAuthor(unittest.TestCase):
    def test_author_then_title(self):
        self.assertEqual(
            title_and_author("Plato - Phaedo [tr. Gallop] (Oxford, 2009).pdf"),
            ("Phaedo [tr. Gallop] (Oxford, 2009)", "Plato"),
        )

    def test_en_dash_and_retail_tag(self):
        self.assertEqual(
            title_and_author("Gershom Scholem – Major Trends [Retail].epub"),
            ("Major Trends", "Gershom Scholem"),
        )

    def test_archive_style_name(self):
        name = "Let There Be Light -- Darius Dinshah -- 2nd ed, 1995 -- 89310a46d286a889d3fd75caf1b057e7 -- Anna’s Archive.pdf"
        self.assertEqual(title_and_author(name), ("Let There Be Light", "Darius Dinshah"))

    def test_numbered_series_prefix(self):
        self.assertEqual(title_and_author("03. Plato - Delphi Complete Works of Plato.epub")[1], "Plato")

    def test_plain_name(self):
        self.assertEqual(title_and_author("soul-trap.mp4"), ("soul-trap", ""))
