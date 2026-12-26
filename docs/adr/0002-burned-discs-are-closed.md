# 2. Burned discs are closed

## Context

The first plan could put a new book on a burned disc that had room, and it listed a disc for reburning
when a book on it was renamed, moved or deleted. A burned disc can't be changed, so each of these cost a
whole new disc for a small difference.

## Decision

- **Burning a disc, or marking it burned, closes it.** The plan adds nothing to it and never lists it to burn.
- **New books go on open discs only,** and on a new disc when none has room.
- **A closed disc's books keep their place in `state.json`,** even after they leave the library, because
  they are still on the disc. Its number is never used again.
- **The manifest is gone.** It only told whether a burned disc should be burned again.

## Consequences

- Related books can end up on different discs. The catalog says which disc each is on.
- A burned disc's own catalog and folders stay as they were that day. The newest disc's catalog is current.
