"""Small cover pictures for the catalog, made once per book and kept in the cover cache.

macOS draws them: `qlmanage` renders a file's first page or frame, and `sips` shrinks it.
A cover is at most 480 px on its longest side, about twice the 240 px a grid tile shows.
"""

import logging
import shutil
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

log = logging.getLogger(__name__)
LONGEST_SIDE = 480
QUALITY = 70
IMAGES = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".tif", ".tiff"}
NO_PREVIEW = {".mobi", ".azw", ".azw3", ".htmlz", ".chm", ".djvu", ".zip", ".rar", ".url", ".txt", ".md"}


def _shrink(source: Path, target: Path) -> bool:
    result = subprocess.run(
        [
            "sips",
            "-Z",
            str(LONGEST_SIDE),
            "-s",
            "format",
            "jpeg",
            "-s",
            "formatOptions",
            str(QUALITY),
            str(source),
            "--out",
            str(target),
        ],
        capture_output=True,
        timeout=60,
    )
    return result.returncode == 0 and target.exists()


def _quicklook(source: Path, work: Path) -> "Path | None":
    subprocess.run(
        ["qlmanage", "-t", "-s", "960", "-o", str(work), str(source)], capture_output=True, timeout=60
    )
    made = list(work.glob("*.png"))
    return made[0] if made else None


def make(library: Path, book: dict, covers: Path) -> "str | None":
    """The cover's file name in the cache, or None when the file has nothing to show."""
    target = covers / f"{book['id']}.jpg"
    if target.exists():
        return target.name
    source = library / book["path"]
    suffix = source.suffix.lower()
    if suffix in NO_PREVIEW:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        try:
            if suffix == ".epub" and book.get("cover_entry"):
                picture = work / ("cover" + Path(book["cover_entry"]).suffix)
                with (
                    zipfile.ZipFile(source) as epub,
                    epub.open(book["cover_entry"]) as entry,
                    picture.open("wb") as out,
                ):
                    shutil.copyfileobj(entry, out)
            elif suffix in IMAGES:
                picture = source
            else:
                picture = _quicklook(source, work)
            if picture and _shrink(picture, target):
                return target.name
        except (KeyError, zipfile.BadZipFile, subprocess.TimeoutExpired, OSError) as error:
            log.warning("No cover for %s: %s", book["path"], error)
    return None


def make_all(library: Path, books: list, covers: Path, workers: int = 4) -> int:
    covers.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(workers) as pool:
        names = list(pool.map(lambda b: make(library, b, covers), books))
    for book, name in zip(books, names):
        book["cover"] = name
    return sum(1 for n in names if n)
