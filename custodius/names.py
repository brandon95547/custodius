"""Read a title and an author from a file name, when the file itself says nothing better."""

import re

_HASH = re.compile(r"^[0-9a-f]{32}$")
_NOISE = [
    re.compile(r"\s*[\[(](?:retail|Retail|RETAIL)[\])]"),
    re.compile(r"\s*\((?:z-library\.sk|z-lib|1lib)[^)]*\)"),
    re.compile(r"\s*-- [0-9a-f]{32}.*$"),  # an archive's hash and everything after it
    re.compile(r"\s*-- Anna’s Archive$"),
]


def clean(stem: str) -> str:
    for pattern in _NOISE:
        stem = pattern.sub("", stem)
    return re.sub(r"\s+", " ", stem).strip()


def title_and_author(filename: str) -> "tuple[str, str]":
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    stem = clean(re.sub(r"^\d+\.\s+", "", stem))
    if " -- " in stem:  # "Title -- Author -- edition -- publisher"
        parts = [p.strip() for p in stem.split(" -- ")]
        author = parts[1] if len(parts) > 1 and not _HASH.match(parts[1]) else ""
        return parts[0].replace("_", ":").strip(" :"), author
    for sep in (" – ", " - "):
        if sep in stem:
            author, title = stem.split(sep, 1)
            if len(author) <= 70 and not re.search(r"\d{3,}", author):
                return title.strip(), author.strip()
    return stem, ""
