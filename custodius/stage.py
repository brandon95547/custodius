"""Lay out one disc as a folder, turn it into a disc image, and burn it.

A staged disc holds the disc's books at their library paths, plus Catalog.html for the whole library.
Books are hard-linked from the library, so staging takes no extra space. A disc image is about 4.4 GB,
so images are made one at a time, when a disc is about to be burned, and removed after.
"""

import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import pack, site
from .config import Config


def volume_name(config: Config, disc: int) -> str:
    return f"{config.volume_prefix}_{disc:02d}"


def stage(config: Config, books: list, assigned: dict, disc: int) -> Path:
    out = config.discs / f"disc-{disc:02d}"
    if out.exists():
        shutil.rmtree(out)
    on_disc = pack.discs(books, assigned).get(disc, [])
    if not on_disc:
        raise SystemExit(f"Disc {disc} has no books in the current plan.")
    for b in on_disc:
        target = out / b["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        site._place(config.library / b["path"], target)
    total = max(assigned.values())
    site.write(out, books, assigned, disc, total, base="", covers=config.covers)
    return out


def folder_bytes(folder: Path) -> int:
    return sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())


def image(config: Config, folder: Path, disc: int) -> Path:
    used = folder_bytes(folder)
    if used > config.disc_bytes:
        raise SystemExit(f"Disc {disc} holds {used:,} bytes, more than a disc's {config.disc_bytes:,}.")
    iso = config.data / "images" / f"{volume_name(config, disc)}.iso"
    iso.parent.mkdir(parents=True, exist_ok=True)
    iso.unlink(missing_ok=True)
    subprocess.run(
        [
            "hdiutil",
            "makehybrid",
            "-udf",
            "-udf-volume-name",
            volume_name(config, disc),
            "-o",
            str(iso),
            str(folder),
        ],
        check=True,
    )
    if iso.stat().st_size > config.disc_bytes:
        raise SystemExit(f"{iso.name} is {iso.stat().st_size:,} bytes, too big for a disc.")
    return iso


def burn(iso: Path) -> None:
    """Burns with macOS's own burner, which checks the disc after writing it."""
    subprocess.run(["hdiutil", "burn", str(iso)], check=True)


def record_burned(state: dict, books: list, assigned: dict, disc: int) -> None:
    state.setdefault("burned", {})[str(disc)] = {
        "manifest": pack.manifest(pack.discs(books, assigned).get(disc, [])),
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
