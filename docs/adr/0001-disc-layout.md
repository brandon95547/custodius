# 1. How books are laid out on discs

Partly replaced by [2](0002-burned-discs-are-closed.md): burned discs take no more books, and have no manifest.

## Context

The library is about 77 GB, so it takes 17 or more DVDs, and it keeps growing.
- A burned disc can't be changed.
- Reburning should be rare and limited to the discs that changed.
- Every disc must be usable alone.

## Decision

- **Permanent ids from content.** An id is a hash of a file's size and its first and last megabyte. Paths change; ids don't.
- **The catalog is kept apart from the disc plan.** `catalog.json` describes the books, and `state.json` says which disc holds each id.
- **The first plan fills discs in catalog order** (category, folder, title), so a subject sits on as few
  discs as possible. Whole categories per disc were rejected: Humanities alone is 63 GB, and small
  categories would waste most of a disc.
- **Later plans keep every assignment.** A new book goes beside its folder's books when that disc has room, and on the last or a new disc when it doesn't.
- **A manifest per burned disc.** Its fingerprint (the ids, sizes and paths) says whether the disc changed.
- **Every disc carries the whole catalog.** It marks which books are on that disc and names the disc for the rest.
- **The catalog is static HTML with a `data.js`, not a JSON fetch.** Browsers refuse `fetch()` on `file://` pages.
- **UDF images from `hdiutil makehybrid`, burned with `hdiutil burn`.** Both come with macOS, and the burn checks the disc after writing it.
- 300 MB of each disc is kept free for the catalog, the covers and file-system overhead.
