"""Write the catalog page for one disc, or for the library on this computer."""

import json
import os
import shutil
from pathlib import Path

from .pack import order_key

WEB = Path(__file__).resolve().parent / "web"
ASSETS = "_catalog"
PAGE = "Catalog.html"


def rows(books: list, assigned: dict) -> list:
    """The compact rows the page reads, in the order of FIELDS in app.js."""
    out = []
    for b in sorted(books, key=order_key):
        out.append(
            [
                b["id"],
                b["title"],
                b["author"],
                b["category"],
                "/".join(b["folders"]),
                b["format"],
                b["size"],
                assigned.get(b["id"], 0),
                1 if b.get("cover") else 0,
                b["description"],
                b["path"],
            ]
        )
    return out


def _place(source: Path, target: Path) -> None:
    """A hard link when the two are on one volume (no space used), otherwise a copy."""
    if target.exists():
        return
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def write(out: Path, books: list, assigned: dict, disc: int, total: int, base: str, covers: Path) -> Path:
    """Writes Catalog.html and _catalog/ into `out`.

    Disc 0 is the copy on this computer, which opens every book.
    """
    assets = out / ASSETS
    (assets / "covers").mkdir(parents=True, exist_ok=True)
    for name in ("app.js", "app.css"):
        shutil.copyfile(WEB / name, assets / name)
    payload = {"disc": disc, "total": total, "base": base, "assets": ASSETS, "books": rows(books, assigned)}
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (assets / "data.js").write_text(f"window.CUSTODIUS={text};\n", encoding="utf-8")
    for b in books:
        if b.get("cover"):
            _place(covers / b["cover"], assets / "covers" / f"{b['id']}.jpg")
    page = (WEB / "index.html").read_text().replace("{{ASSETS}}", ASSETS)
    title = f"Catalog — disc {disc} of {total}" if disc else "Catalog"
    (out / PAGE).write_text(page.replace("<title>Catalog</title>", f"<title>{title}</title>"))
    return out / PAGE
