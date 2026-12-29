"""Settings come from the environment, or from a `.env` file at the repository root."""

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class Config:
    library: Path
    data: Path
    work: Path
    disc_bytes: int
    reserve_bytes: int
    volume_prefix: str

    @property
    def disc_room(self) -> int:
        """Bytes of books one disc may hold."""
        return self.disc_bytes - self.reserve_bytes

    @property
    def state_file(self) -> Path:
        return self.data / "state.json"

    @property
    def catalog_file(self) -> Path:
        return self.data / "catalog.json"

    @property
    def covers(self) -> Path:
        return self.data / "covers"

    @property
    def discs(self) -> Path:
        return self.work / "discs"

    @property
    def images(self) -> Path:
        return self.work / "images"


def load() -> Config:
    _load_env_file(ROOT / ".env")
    library = os.environ.get("CUSTODIUS_LIBRARY")
    if not library:
        raise SystemExit("Set CUSTODIUS_LIBRARY to your library folder (see .env.example).")
    data = Path(os.environ.get("CUSTODIUS_DATA", "~/Documents/Custodius")).expanduser()
    return Config(
        library=Path(library).expanduser(),
        data=data,
        work=Path(os.environ.get("CUSTODIUS_WORK") or data).expanduser(),
        disc_bytes=int(os.environ.get("CUSTODIUS_DISC_BYTES", "4700372992")),
        reserve_bytes=int(os.environ.get("CUSTODIUS_RESERVE_MB", "300")) * 1024 * 1024,
        volume_prefix=os.environ.get("CUSTODIUS_VOLUME_PREFIX", "CUSTODIUS"),
    )
