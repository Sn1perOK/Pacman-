"""Collectible placement and collection events."""
from __future__ import annotations

from dataclasses import dataclass
import random

from game.level import Cell, Level


@dataclass(frozen=True)
class PickupEvent:
    kind: str
    points: int = 0
    buff_type: str | None = None


class CollectibleManager:
    """Stores map collectibles and reports events when the player enters a tile."""

    def __init__(self, level: Level) -> None:
        rng = random.Random(level.seed + 2718)
        occupied = {level.player_spawn, *level.ghost_spawns}
        cells = [cell for cell in level.walkable_cells if cell not in occupied]
        rng.shuffle(cells)
        self.dots: set[Cell] = set()
        self.coins: set[Cell] = set()
        self.powerups: dict[Cell, str] = {}

        for cell in cells:
            if rng.random() < 0.11:
                self.coins.add(cell)
            else:
                self.dots.add(cell)

        buff_types = ["speed", "magnet", "shield", "freeze", "heart", "fright"]
        available = [cell for cell in cells if cell not in self.coins]
        rng.shuffle(available)
        buff_count = min(len(available), 2 + min(level.level_number // 2, 3))
        for cell in available[:buff_count]:
            self.powerups[cell] = rng.choice(buff_types)

        self.total_objectives = len(self.dots) + len(self.coins)

    @property
    def remaining_objectives(self) -> int:
        return len(self.dots) + len(self.coins)

    def collect_at(self, cell: Cell, point_multiplier: float) -> list[PickupEvent]:
        events: list[PickupEvent] = []
        if cell in self.dots:
            self.dots.remove(cell)
            events.append(PickupEvent("dot", points=max(1, round(10 * point_multiplier))))
        if cell in self.coins:
            self.coins.remove(cell)
            events.append(PickupEvent("coin", points=max(1, round(25 * point_multiplier))))
        if cell in self.powerups:
            buff_type = self.powerups.pop(cell)
            events.append(PickupEvent("powerup", buff_type=buff_type))
        return events

    def collect_with_magnet(self, player_cell: Cell, radius: int, point_multiplier: float, level: Level | None = None) -> list[PickupEvent]:
        """Collect one nearby currency pickup; path distance prevents pulling through walls."""
        if radius <= 0:
            return []
        candidates = self.dots | self.coins
        if level is not None:
            distances = level.distance_map(player_cell)
            nearby = [cell for cell in candidates if distances.get(cell, radius + 1) <= radius]
            distance_to = lambda cell: distances.get(cell, radius + 1)
        else:
            nearby = [cell for cell in candidates if abs(cell[0] - player_cell[0]) + abs(cell[1] - player_cell[1]) <= radius]
            distance_to = lambda cell: abs(cell[0] - player_cell[0]) + abs(cell[1] - player_cell[1])
        if not nearby:
            return []
        target = min(nearby, key=distance_to)
        # Magnet pulls currency only; a nearby map buff must still be touched.
        if target in self.dots:
            self.dots.remove(target)
            return [PickupEvent("dot", points=max(1, round(10 * point_multiplier)))]
        self.coins.remove(target)
        return [PickupEvent("coin", points=max(1, round(25 * point_multiplier)))]
