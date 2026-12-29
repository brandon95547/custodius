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
python3 -m custodius plan        # assign books to discs; lists the discs and which are left to burn
python3 -m custodius home        # a catalog on this computer that opens every book
python3 -m custodius burn 1      # make disc 1's image, burn it, check it, record it
```

`stage <n|all>` lays discs out as folders to look at. `image <n|all>` makes disc images without burning.
`mark-burned <n|all>` records discs burned some other way, which closes them. `status` shows the plan again.

## Adding new books

1. **Download the book** anywhere, such as your Downloads folder.
2. **Move it into its subject folder** inside the library folder (`CUSTODIUS_LIBRARY` in `.env`). For example,
   a book on Roman history goes in `Humanities/History/Ancient History/Ancient Rome`. If you don't know
   where it belongs yet, put it in `Unsorted` and move it later. Custodius doesn't file books for you.
3. **Update the plan:**

   ```bash
   python3 -m custodius scan
   python3 -m custodius plan
   ```

   `scan` also lists files you have twice. `plan` puts the new books on a disc and shows which discs are
   left to burn.
4. **Update the catalog on this computer:** `python3 -m custodius home`.
5. **Burn when the new disc is nearly full.** A disc holds about 4.4 GB of books, and `plan` shows how full
   each one is. Until you burn it, new books keep joining it. Then burn it by its number, such as
   `python3 -m custodius burn 19`.

**Only the new books are burned.** A burned disc is closed: it never gets another book and is never listed
to burn again. If you burn a disc before it's full, its empty space stays unused, and the next books start
another disc.

### Other changes

- **A moved, renamed or deleted book** changes nothing on a burned disc.
- **A book whose file changed** counts as new. The old version stays on its disc.
- **A lost or damaged disc** can be replaced: run `burn` with its number. The new one holds the disc's books
  that are still in the library.

Every disc's catalog lists the whole library as it was when the disc was burned. The newest disc's catalog,
or `home`, is the current one.

## What it keeps

The state is kept in `CUSTODIUS_DATA` (default `~/Documents/Custodius`), outside this repository:
- `catalog.json`: every file, with its permanent id;
- `state.json`: which disc each id is on, and when each disc was burned;
- `covers/`: the cover pictures;
- `discs/` and `images/`: work folders, safe to delete. `CUSTODIUS_WORK` puts them somewhere else, which
  keeps them out of Google Drive when the state is kept there.

The state folder can sit inside the library folder. `scan` skips it.

A book's id comes from its size and its first and last megabyte. So it survives being renamed or moved.
Two byte-identical files get the same id, and `scan` lists them.

## Check

```bash
python3 -m unittest discover -s tests
ruff check . && ruff format --check .
```

CI runs both on every push.
