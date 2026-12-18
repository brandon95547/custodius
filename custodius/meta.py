"""What a book says about itself: title, author, description and cover, from EPUB and PDF files."""

import html
import re
import zipfile
from pathlib import Path
from typing import Optional
from xml.etree import ElementTree

_NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
}
_TAGS = re.compile(r"<[^>]+>")


def _text(value: Optional[str]) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", html.unescape(_TAGS.sub(" ", value))).strip()


def epub(path: Path) -> dict:
    """Title, author, description and the zip entry of the cover picture, where the EPUB has them."""
    with zipfile.ZipFile(path) as book:
        container = ElementTree.fromstring(book.read("META-INF/container.xml"))
        rootfile = container.find(".//c:rootfile", _NS)
        if rootfile is None:
            return {}
        opf_path = rootfile.get("full-path", "")
        opf = ElementTree.fromstring(book.read(opf_path))
        base = opf_path.rsplit("/", 1)[0] + "/" if "/" in opf_path else ""
        info = {
            "title": _text(opf.findtext(".//dc:title", namespaces=_NS)),
            "author": _text(opf.findtext(".//dc:creator", namespaces=_NS)),
            "description": _text(opf.findtext(".//dc:description", namespaces=_NS)),
        }
        items = {i.get("id"): i for i in opf.findall(".//opf:manifest/opf:item", _NS)}
        cover = None
        meta = opf.find(".//opf:metadata/opf:meta[@name='cover']", _NS)
        if meta is not None and meta.get("content") in items:
            cover = items[meta.get("content")]
        if cover is None:
            cover = next((i for i in items.values() if "cover-image" in (i.get("properties") or "")), None)
        if cover is None:
            cover = next(
                (
                    i
                    for i in items.values()
                    if "cover" in (i.get("id") or "").lower()
                    and (i.get("media-type") or "").startswith("image/")
                ),
                None,
            )
        if cover is not None:
            info["cover_entry"] = base + cover.get("href", "")
        return info


_PDF_FIELD = re.compile(rb"/(Title|Author|Subject)\s*\(((?:\\.|[^\\)])*)\)")


def _pdf_string(raw: bytes) -> str:
    raw = re.sub(rb"\\([nrtbf()\\])", lambda m: m.group(1), raw)
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", "ignore")
    return raw.decode("latin-1", "ignore")


def pdf(path: Path) -> dict:
    """The document-info fields a PDF keeps in plain text near its start or end. Encoded ones are skipped."""
    size = path.stat().st_size
    with path.open("rb") as handle:
        chunk = handle.read(65536)
        if size > 65536:
            handle.seek(max(0, size - 65536))
            chunk += handle.read()
    found = {}
    for key, value in _PDF_FIELD.findall(chunk):
        name = {b"Title": "title", b"Author": "author", b"Subject": "description"}[key]
        text = _text(_pdf_string(value))
        if text and name not in found:
            found[name] = text
    return found


def read(path: Path) -> dict:
    """Whatever the file can tell us. A file that cannot be read gives an empty answer, never an error."""
    try:
        if path.suffix.lower() == ".epub":
            return epub(path)
        if path.suffix.lower() == ".pdf":
            return pdf(path)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, OSError, ValueError):
        return {}
    return {}
