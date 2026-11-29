from __future__ import annotations

import random
from typing import TYPE_CHECKING

from settings import BASE_GHOST_TILES_PER_SECOND, DIRECTION_DELTAS

if TYPE_CHECKING:
    from game.level import Cell, Level
    from game.player import Player
else:
    from game.level import Cell, Level


GHOST_TYPES = ("chaser", "ambusher", "predictor", "patroller", "random", "guard")

GHOST_COLORS = {
    "chaser": (255, 70, 70),
    "ambusher": (255, 130, 210),
    "predictor": (70, 230, 240),
    "patroller": (255, 170, 55),
    "random": (180, 120, 255),
    "guard": (100, 235, 130),
    "boss": (255, 205, 55),
}


class Ghost:
    def __init__(
        self,
        spawn: Cell,
        ghost_type: str = "chaser",
        *,
        level_number: int = 1,
        speed_multiplier: float = 1.0,
        seed: int | None = None,
        is_boss: bool = False,
    ) -> None:
        if ghost_type not in GHOST_TYPES:
            raise ValueError(f"Unknown ghost type: {ghost_type!r}")
        self.spawn_position = spawn
        self.cell = spawn
        self.target_cell: Cell | None = None
        self.move_progress = 0.0
        self.direction = "LEFT"
        self.ghost_type = ghost_type
        self.level_number = max(1, int(level_number))
        self.speed_multiplier = max(0.1, float(speed_multiplier))
        self.is_boss = is_boss
        self.color = GHOST_COLORS["boss" if is_boss else ghost_type]
        self.rng = random.Random(seed)
        self.frightened_timer = 0.0
        self.frozen_timer = 0.0
        self.respawn_timer = 0.0
        self.animation_timer = 0.0
        self.is_eaten = False
        self.patrol_index = 0
        self.patrol_points: list[Cell] = []
        self.boss_health = 3 if is_boss else 1

    @property
    def speed_tiles_per_second(self) -> float:
        speed = BASE_GHOST_TILES_PER_SECOND * self.speed_multiplier
        if self.frightened_timer > 0:
            speed *= 0.68
        if self.is_boss:
            speed *= 1.12
        return speed

    @property
    def frightened(self) -> bool:
        return self.frightened_timer > 0

    @property
    def frozen(self) -> bool:
        return self.frozen_timer > 0

    def frighten(self, duration: float) -> None:
        self.frightened_timer = max(self.frightened_timer, max(0.0, duration))

    def freeze(self, duration: float) -> None:
        self.frozen_timer = max(self.frozen_timer, max(0.0, duration))
        self.target_cell = None
        self.move_progress = 0.0

    def reset(self) -> None:
        self.cell = self.spawn_position
        self.target_cell = None
        self.move_progress = 0.0
        self.direction = "LEFT"
        self.frightened_timer = 0.0
        self.frozen_timer = 0.0
        self.respawn_timer = 0.0
        self.is_eaten = False
        self.boss_health = 3 if self.is_boss else 1

    def _player_cell(self, player: Player) -> Cell:
        # The player's current tile is used for navigation. The target tile is
        # considered when the player is already moving towards it.
        if player.target_cell is not None and player.move_progress >= 0.5:
            return player.target_cell
        return player.cell

    def _target_for(self, player: Player, level: Level) -> Cell:
        player_cell = self._player_cell(player)

        if self.ghost_type == "ambusher":
            return level.project_cell(player_cell, player.direction, 4)

        if self.ghost_type == "predictor":
            ahead = level.project_cell(player_cell, player.direction, 2)
            # Aim beyond the player, but avoid choosing an unreachable tile.
            return ahead if level.is_walkable(ahead) else player_cell

        if self.ghost_type == "patroller":
            if not self.patrol_points:
                self.patrol_points = [
                    self.spawn_position,
                    level.nearest_walkable((level.columns - 2, 1)),
                    level.nearest_walkable((level.columns - 2, level.rows - 2)),
                    level.nearest_walkable((1, level.rows - 2)),
                ]
            target = self.patrol_points[self.patrol_index % len(self.patrol_points)]
            if self.cell == target:
                self.patrol_index = (self.patrol_index + 1) % len(self.patrol_points)
                target = self.patrol_points[self.patrol_index]
            return target

        if self.ghost_type == "guard":
            # Guard a point a few tiles in front of the player when nearby;
            # otherwise return to its spawn area.
            if level.distance(self.cell, player_cell) <= 5:
                return player_cell
            return self.spawn_position

        return player_cell

    def _choose_next_cell(self, player: Player, level: Level) -> Cell | None:
        neighbors = level.get_walkable_neighbors(self.cell)
        if not neighbors:
            return None

        if self.frightened:
            # Prefer the neighbor that leaves the greatest BFS distance to Pac-Man.
            player_cell = self._player_cell(player)
            distances = level.distance_map(player_cell)
            return max(neighbors, key=lambda cell: distances.get(cell, -1))

        if self.ghost_type == "random":
            # Avoid immediately reversing direction where another route exists.
            reverse = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}
            alternatives = [cell for cell in neighbors
                            if self._direction_between(self.cell, cell) != reverse.get(self.direction)]
            return self.rng.choice(alternatives or neighbors)

        target = self._target_for(player, level)
        path = level.shortest_path(self.cell, target)
        if path:
            return path[0]

        return self.rng.choice(neighbors)

    @staticmethod
    def _direction_between(start: Cell, end: Cell) -> str:
        dx, dy = end[0] - start[0], end[1] - start[1]
        for direction, delta in DIRECTION_DELTAS.items():
            if delta == (dx, dy):
                return direction
        return "LEFT"

    def update(self, delta_time: float, level: Level, player: Player) -> None:
        dt = max(0.0, float(delta_time))
        self.animation_timer += dt
        self.frightened_timer = max(0.0, self.frightened_timer - dt)
        self.frozen_timer = max(0.0, self.frozen_timer - dt)

        if self.is_eaten:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0:
                self.reset()
            return
        if self.frozen:
            return

        remaining = dt
        for _ in range(4):
            if self.target_cell is None:
                next_cell = self._choose_next_cell(player, level)
                if next_cell is None:
                    break
                self.direction = self._direction_between(self.cell, next_cell)
                self.target_cell = next_cell
                self.move_progress = 0.0

            needed = (1.0 - self.move_progress) / max(0.01, self.speed_tiles_per_second)
            used = min(remaining, needed)
            self.move_progress += used * self.speed_tiles_per_second
            remaining -= used

            if self.move_progress >= 0.999999:
                self.cell = self.target_cell
                self.target_cell = None
                self.move_progress = 0.0
                if remaining <= 0:
                    break
            else:
                break

    def world_position(self, level: Level) -> tuple[float, float]:
        start_x, start_y = level.cell_to_world(self.cell)
        if self.target_cell is None:
            return start_x, start_y
        end_x, end_y = level.cell_to_world(self.target_cell)
        progress = max(0.0, min(1.0, self.move_progress))
        return (
            start_x + (end_x - start_x) * progress,
            start_y + (end_y - start_y) * progress,
        )

    def eat(self) -> bool:
        if not self.frightened or self.is_eaten:
            return False
        self.is_eaten = True
        self.respawn_timer = 2.0
        self.target_cell = None
        self.move_progress = 0.0
        self.frightened_timer = 0.0
        return True


class BossGhost(Ghost):

    def __init__(self, spawn: Cell, *, level_number: int = 5,
                 speed_multiplier: float = 1.0, seed: int | None = None) -> None:
        super().__init__(
            spawn,
            "chaser",
            level_number=level_number,
            speed_multiplier=speed_multiplier,
            seed=seed,
            is_boss=True,
        )

    def hit(self) -> bool:
        if self.frightened:
            self.boss_health -= 1
        return self.boss_health <= 0
