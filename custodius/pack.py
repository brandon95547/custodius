"""Decide which disc each book goes on.

The first time, books are laid down in catalog order (category, then folder, then title) and a new disc
starts when one is full, so a category's books sit together on as few discs as possible.

After that, assignments are kept. A new book joins the disc that holds its nearest neighbours in the
catalog (the same folder, then the same subject, then the same category) when there is room, and
otherwise goes on the last disc or a new one. Only the discs that gained or lost books need reburning.
"""

import hashlib
import json
from pathlib import Path


def order_key(book: dict) -> tuple:
    return (
        book["category"].lower(),
        [f.lower() for f in book["folders"]],
        book["title"].lower(),
        book["path"],
    )


def manifest(books: list) -> str:
    """A fingerprint of a disc's contents, to tell whether it changed since it was burned."""
    lines = sorted(f"{b['id']}:{b['size']}:{b['path']}" for b in books)
    return hashlib.sha1("\n".join(lines).encode()).hexdigest()


def load_state(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {"assigned": {}, "burned": {}}


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1, sort_keys=True))


def pack(books: list, state: dict, room: int) -> "tuple[dict, list]":
    """Returns {book id: disc number} and the books too big for any disc."""
    by_id = {b["id"]: b for b in books}
    assigned = {i: d for i, d in state.get("assigned", {}).items() if i in by_id}
    used: dict = {}
    for i, d in assigned.items():
        used[d] = used.get(d, 0) + by_id[i]["size"]
    too_big = [b for b in books if b["size"] > room]
    waiting = sorted((b for b in books if b["id"] not in assigned and b["size"] <= room), key=order_key)

    # A disc whose files grew past its room gives up its last books, which are placed again.
    for d in sorted(used):
        on_disc = sorted((by_id[i] for i, x in assigned.items() if x == d), key=order_key)
        while used[d] > room and on_disc:
            book = on_disc.pop()
            del assigned[book["id"]]
            used[d] -= book["size"]
            waiting.append(book)
    waiting.sort(key=order_key)

    def neighbours(book: dict, depth: int) -> list:
        prefix = [book["category"]] + book["folders"][:depth]
        discs = {}
        for i, d in assigned.items():
            other = by_id[i]
            if ([other["category"]] + other["folders"][:depth]) == prefix:
                discs[d] = discs.get(d, 0) + 1
        return sorted(discs, key=lambda d: (-discs[d], d))

    first_pass = not assigned
    for book in waiting:
        target = None
        if not first_pass:
            for depth in range(len(book["folders"]), -1, -1):
                target = next((d for d in neighbours(book, depth) if used[d] + book["size"] <= room), None)
                if target:
                    break
        last = max(used) if used else 0
        if target is None and last and used[last] + book["size"] <= room:
            target = last
        if target is None:
            target = last + 1
            used[target] = 0
        assigned[book["id"]] = target
        used[target] += book["size"]
    return assigned, too_big


def discs(books: list, assigned: dict) -> dict:
    """{disc number: its books in catalog order}."""
    out: dict = {}
    for book in sorted(books, key=order_key):
        if book["id"] in assigned:
            out.setdefault(assigned[book["id"]], []).append(book)
    return dict(sorted(out.items()))


def changed(books: list, assigned: dict, state: dict) -> list:
    """Disc numbers whose contents differ from what was last burned (or were never burned)."""
    burned = state.get("burned", {})
    return [
        d
        for d, on in discs(books, assigned).items()
        if burned.get(str(d), {}).get("manifest") != manifest(on)
    ]
