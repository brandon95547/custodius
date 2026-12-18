# Custodius

Custodius keeps a library folder on DVDs. It reads the library, decides which disc each book goes on,
and writes a browsable catalog onto every disc. Then it makes each disc's image and burns it.

Each disc's `Catalog.html` opens in any browser and lists the **whole** library:
- **browse** by category and folder;
- **switch views** between covers and a list;
- **search** titles, authors and descriptions;
- **filter** by format.

A book on the disc in the drive opens with one click. A book on another disc shows that disc's number.

The library folder is only read. Custodius never changes, moves or deletes a book.

## Setup

macOS, Python 3.9 or later. Nothing to install to run it; `ruff` is only for development.

```bash
cp .env.example .env    # then set CUSTODIUS_LIBRARY to your library folder
```

## Use

```bash
python3 -m custodius scan        # read the library: titles, authors, descriptions, covers
python3 -m custodius plan        # assign books to discs; lists the discs and which need burning
python3 -m custodius home        # a catalog on this computer that opens every book
python3 -m custodius burn 1      # make disc 1's image, burn it, check it, record it
```

`stage <n|all>` lays discs out as folders to look at. `image <n|all>` makes disc images without burning.
`mark-burned <n|all>` records discs burned some other way. `status` shows the plan again.

### When the library changes

Run `scan` and then `plan`. Books already on a disc stay there.
- **A new book** joins a disc that holds its folder, if there's room. Otherwise it goes on the last disc or a new one.
- **A deleted or changed book** marks its disc as changed.

`plan` lists the discs whose contents differ from what was burned. Only those need reburning.
Every disc's catalog lists the whole library, so after a big change the older discs' catalogs are out of
date. The newest disc's catalog, or `home`, is the current one.

## What it keeps

The state is kept in `CUSTODIUS_DATA` (default `~/Documents/Custodius`), outside this repository:
- `catalog.json`: every file, with its permanent id;
- `state.json`: which disc each id is on, and what each disc held when it was burned;
- `covers/`: the cover pictures;
- `discs/` and `images/`: work folders, safe to delete.

A book's id comes from its size and its first and last megabyte. So it survives being renamed or moved.
Two byte-identical files get the same id, and `scan` lists them.

## Check

```bash
python3 -m unittest discover -s tests
ruff check . && ruff format --check .
```

CI runs both on every push.
