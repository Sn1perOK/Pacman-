from __future__ import annotations

import json
from pathlib import Path


class SaveManager:
    """Хранит статистику и рекорды игрока в JSON-файле."""

    def __init__(self, save_path: Path | str) -> None:
        self.path = Path(save_path)
        self.data: dict[str, int] = {
            "best_run_score": 0,
            "best_level": 1,
            "total_runs": 0,
        }
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                self.data["best_run_score"] = int(loaded.get("best_run_score", 0))
                self.data["best_level"] = int(loaded.get("best_level", 1))
                self.data["total_runs"] = int(loaded.get("total_runs", 0))
        except (OSError, ValueError, TypeError):
            pass

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")

    def record_run(self, score: int, level: int) -> None:
        self.data["total_runs"] += 1
        self.data["best_run_score"] = max(self.data["best_run_score"], int(score))
        self.data["best_level"] = max(self.data["best_level"], int(level))
        self.save()
