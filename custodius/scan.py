"""Walk the library and describe every file in it."""

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from . import meta, names

log = logging.getLogger(__name__)
SKIP = {".DS_Store", "Thumbs.db", "desktop.ini"}
# A title from a file's own metadata is used only if it looks like a real title, not a scanner's default.
_POOR_TITLES = {"untitled", "microsoft word", "document", "title", "pdf", "book"}


def book_id(path: Path) -> str:
    """A permanent id from the file's content, so it survives renames and moves."""
    digest = hashlib.sha1()
    size = path.stat().st_size
    digest.update(str(size).encode())
    with path.open("rb") as handle:
        digest.update(handle.read(1 << 20))
        if size > 2 << 20:
            handle.seek(size - (1 << 20))
            digest.update(handle.read())
    return digest.hexdigest()[:16]


def _good(title: str) -> bool:
    low = title.lower()
    return (
        len(title) > 3
        and not any(p in low for p in _POOR_TITLES)
        and not low.endswith((".pdf", ".doc", ".docx"))
    )


def describe(library: Path, path: Path, previous: dict) -> dict:
    rel = path.relative_to(library)
    stat = path.stat()
    old = previous.get(str(rel))
    if old and old["size"] == stat.st_size and old["mtime"] == int(stat.st_mtime):
        return old  # unchanged since the last scan
    title, author = names.title_and_author(path.name)
    info = meta.read(path)
    if info.get("title") and _good(info["title"]):
        title = info["title"]
    if info.get("author") and not author:
        author = info["author"]
    parts = rel.parts[:-1]
    return {
        "id": book_id(path),
        "path": str(rel),
        "category": parts[0] if parts else "",
        "folders": list(parts[1:]),
        "title": title,
        "author": author,
        "description": info.get("description", "")[:1200],
        "format": path.suffix.lstrip(".").upper(),
        "size": stat.st_size,
        "mtime": int(stat.st_mtime),
        "cover_entry": info.get("cover_entry"),
    }


def _unique_ids(books: list) -> None:
    """Byte-identical copies share a content id. The first path keeps it, and each copy gets its own."""
    seen = set()
    for book in books:
        base = book["id"].split("-")[0]
        if base in seen:
            book["id"] = f"{base}-{hashlib.sha1(book['path'].encode()).hexdigest()[:6]}"
            book["copy_of"] = base
        else:
            book["id"] = base
            book.pop("copy_of", None)
        seen.add(base)


def scan(library: Path, catalog_file: Path) -> dict:
    previous = {}
    if catalog_file.exists():
        previous = {b["path"]: b for b in json.loads(catalog_file.read_text())["books"]}
    books = []
    records = catalog_file.parent  # may sit inside the library, and holds no books
    for path in sorted(library.rglob("*")):
        if records in path.parents:
            continue
        if not path.is_file() or path.name in SKIP or path.name.startswith("._"):
            continue
        try:
            books.append(describe(library, path, previous))
        except OSError as error:
            log.warning("Skipped %s: %s", path, error)
    _unique_ids(books)
    catalog = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "books": books}
    catalog_file.parent.mkdir(parents=True, exist_ok=True)
    catalog_file.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
    return catalog
