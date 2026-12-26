"""Recent Projects yang disimpan sebagai JSON lokal."""
import json
import os
from pathlib import Path

from .config import data_dir, legacy_file


class RecentProjects:
    LIMIT = 5

    def __init__(self, file: Path | None = None):
        self.file = file or data_dir() / "recent.json"
        old = legacy_file("recent.json") if file is None and not self.file.exists() else None
        source = old or self.file
        self.items: list[str] = self._load(source)

    def _load(self, source: Path) -> list[str]:
        """File yang belum ada atau rusak dianggap sebagai riwayat kosong."""
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        return [p for p in data if isinstance(p, str) and p][: self.LIMIT]

    def add(self, path: str) -> None:
        self._drop(path)
        self.items = [path, *self.items][: self.LIMIT]
        self._save()

    def remove(self, path: str) -> None:
        self._drop(path)
        self._save()

    def clear(self) -> None:
        self.items = []
        self._save()

    def _drop(self, path: str) -> None:
        key = os.path.normcase(path)
        self.items = [p for p in self.items if os.path.normcase(p) != key]

    def _save(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        temp = self.file.with_suffix(".tmp")
        temp.write_text(json.dumps(self.items, indent=2), encoding="utf-8")
        temp.replace(self.file)  # penulisan atomik
