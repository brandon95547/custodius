"""custodius <command>. Run with no command for help."""

import argparse
import json
import logging
import sys

from . import config as settings
from . import covers, pack, scan, site, stage


def _catalog(config) -> list:
    if not config.catalog_file.exists():
        raise SystemExit("No catalog yet. Run `custodius scan` first.")
    return json.loads(config.catalog_file.read_text())["books"]


def _plan(config, books) -> "tuple[dict, dict]":
    state = pack.load_state(config.state_file)
    assigned, too_big = pack.pack(books, state, config.disc_room)
    for b in too_big:
        logging.warning("Too big for one disc, left out: %s (%s bytes)", b["path"], f"{b['size']:,}")
    return state, assigned


def _discs(value: str, assigned: dict) -> list:
    every = sorted(set(assigned.values()))
    return every if value == "all" else [int(v) for v in value.split(",")]


def cmd_scan(config, args) -> None:
    catalog = scan.scan(config.library, config.catalog_file)
    books = catalog["books"]
    if not args.no_covers:
        made = covers.make_all(config.library, books, config.covers)
        config.catalog_file.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
        print(f"{made:,} covers")
    print(f"{len(books):,} files, {sum(b['size'] for b in books) / 1e9:.1f} GB")
    by_id = {b["id"]: b for b in books}
    for b in books:
        if b.get("copy_of"):
            print("Same file twice:", by_id[b["copy_of"]]["path"], b["path"], sep="\n  ")


def cmd_plan(config, args) -> None:
    books = _catalog(config)
    state, assigned = _plan(config, books)
    state["assigned"] = assigned
    pack.save_state(config.state_file, state)
    cmd_status(config, args)


def cmd_status(config, args) -> None:
    books = _catalog(config)
    state = pack.load_state(config.state_file)
    assigned = state.get("assigned", {})
    if not assigned:
        raise SystemExit("No disc plan yet. Run `custodius plan`.")
    to_burn = pack.to_burn(books, assigned, state)
    print(f"{'Disc':>4}  {'Files':>6}  {'GB':>5}  Status   First → last")
    for d, on in pack.discs(books, assigned).items():
        gb = sum(b["size"] for b in on) / 1e9
        mark = "to burn" if d in to_burn else "burned"
        first, last = (
            " › ".join([on[0]["category"], *on[0]["folders"][:2]]),
            " › ".join([on[-1]["category"], *on[-1]["folders"][:2]]),
        )
        print(f"{d:>4}  {len(on):>6}  {gb:>5.2f}  {mark:<7}  {first} → {last}")
    if to_burn:
        print(f"\nTo burn: {', '.join(str(d) for d in to_burn)}")
    else:
        print("\nNothing to burn.")


def cmd_home(config, args) -> None:
    books = _catalog(config)
    _, assigned = _plan(config, books)
    out = config.data / "home"
    page = site.write(
        out, books, assigned, 0, max(assigned.values()), config.library.as_uri() + "/", config.covers
    )
    print(page)


def cmd_stage(config, args) -> None:
    books = _catalog(config)
    state = pack.load_state(config.state_file)
    for d in _discs(args.discs, state["assigned"]):
        print(stage.stage(config, books, state["assigned"], d))


def cmd_image(config, args) -> None:
    books = _catalog(config)
    state = pack.load_state(config.state_file)
    for d in _discs(args.discs, state["assigned"]):
        print(stage.image(config, stage.stage(config, books, state["assigned"], d), d))


def cmd_burn(config, args) -> None:
    books = _catalog(config)
    state = pack.load_state(config.state_file)
    d = args.disc
    iso = stage.image(config, stage.stage(config, books, state["assigned"], d), d)
    input(f"Insert a blank disc for disc {d} ({stage.volume_name(config, d)}) and press Return. ")
    stage.burn(iso)
    stage.record_burned(state, d)
    pack.save_state(config.state_file, state)
    iso.unlink()
    print(f"Disc {d} burned and recorded.")


def cmd_mark_burned(config, args) -> None:
    state = pack.load_state(config.state_file)
    numbers = _discs(args.discs, state["assigned"])
    unknown = sorted(set(numbers) - set(state["assigned"].values()))
    if unknown:
        raise SystemExit(f"Not in the disc plan: {', '.join(str(d) for d in unknown)}.")
    for d in numbers:
        stage.record_burned(state, d)
    pack.save_state(config.state_file, state)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="custodius", description="Catalog a library, pack it onto discs, and burn them."
    )
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("scan", help="read the library: titles, authors, descriptions, covers")
    s.add_argument("--no-covers", action="store_true", help="skip making cover pictures")
    s.set_defaults(run=cmd_scan)
    sub.add_parser("plan", help="assign books to discs and show which discs need burning").set_defaults(
        run=cmd_plan
    )
    sub.add_parser("status", help="show the discs and which need burning").set_defaults(run=cmd_status)
    sub.add_parser("home", help="write the catalog for this computer, which opens every book").set_defaults(
        run=cmd_home
    )
    for name, run, text in (
        ("stage", cmd_stage, "lay out discs as folders"),
        ("image", cmd_image, "make disc images"),
        ("mark-burned", cmd_mark_burned, "record discs as burned without burning"),
    ):
        s = sub.add_parser(name, help=text)
        s.add_argument("discs", help="disc numbers, comma separated, or all")
        s.set_defaults(run=run)
    s = sub.add_parser("burn", help="make one disc's image, burn it, and record it")
    s.add_argument("disc", type=int)
    s.set_defaults(run=cmd_burn)
    return p


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parser().parse_args(argv)
    args.run(settings.load(), args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
