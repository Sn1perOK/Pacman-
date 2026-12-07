from __future__ import annotations

from settings import DIFFICULTIES, MAX_GHOSTS
from enemies.ghost import BossGhost, Ghost, GHOST_TYPES

try:
    from game.level import Level
    from game.player import Player
except ImportError:  # Allows the modules to be tested in a flat project layout.
    from level import Level
    from player import Player


class GhostManager:

    def __init__(
        self,
        level: Level,
        *,
        difficulty: str = "normal",
        seed: int | None = None,
    ) -> None:
        if difficulty not in DIFFICULTIES:
            difficulty = "normal"
        self.difficulty = difficulty
        self.difficulty_settings = DIFFICULTIES[difficulty]
        self.seed = seed if seed is not None else getattr(level, "seed", 0)
        self.ghosts: list[Ghost] = []
        self.level_number = level.level_number
        self.eaten_count = 0
        self.collision_cooldown = 0.0
        self._create_ghosts(level)

    def _create_ghosts(self, level: Level) -> None:
        count = min(MAX_GHOSTS, max(1, int(level.ghost_count)))
        spawns = list(level.ghost_spawns[:count])
        speed = self.difficulty_settings["ghost_speed_multiplier"]
        boss_level = level.level_number % 5 == 0 and bool(spawns)

        for index, spawn in enumerate(spawns):
            ghost_type = GHOST_TYPES[index % len(GHOST_TYPES)]
            if boss_level and index == len(spawns) - 1:
                ghost = BossGhost(
                    spawn,
                    level_number=level.level_number,
                    speed_multiplier=speed * (1.0 + level.level_number * 0.015),
                    seed=self.seed + index,
                )
            else:
                ghost = Ghost(
                    spawn,
                    ghost_type,
                    level_number=level.level_number,
                    speed_multiplier=speed * (1.0 + level.level_number * 0.025),
                    seed=self.seed + index,
                )
            self.ghosts.append(ghost)

    def update(self, delta_time: float, level: Level, player: Player) -> None:
        self.collision_cooldown = max(0.0, self.collision_cooldown - max(0.0, delta_time))
        for ghost in self.ghosts:
            was_eaten = ghost.is_eaten
            ghost.update(delta_time, level, player)
            if was_eaten and not ghost.is_eaten:
                player_cells = self._occupied_cells(player)
                if ghost.cell in player_cells:
                    occupied = set(player_cells)
                    for other in self.ghosts:
                        if other is not ghost and not other.is_eaten:
                            occupied.update(self._occupied_cells(other))
                    candidates = [cell for cell in level.walkable_cells if cell not in occupied]
                    if candidates:
                        distances = level.distance_map(player.cell)
                        new_spawn = max(candidates, key=lambda cell: distances.get(cell, -1))
                        ghost.cell = new_spawn
                        ghost.spawn_position = new_spawn
                        ghost.target_cell = None
                        ghost.move_progress = 0.0

    def activate_frightened(self, duration: float | None = None) -> None:
        if duration is None:
            duration = self.difficulty_settings["frightened_duration"]
        for ghost in self.ghosts:
            if not ghost.is_eaten:
                ghost.frighten(duration)

    def freeze_all(self, duration: float = 3.0) -> None:
        for ghost in self.ghosts:
            if not ghost.is_eaten:
                ghost.freeze(duration)

    def use_player_freeze_bomb(self, player: Player, duration: float = 3.0) -> bool:
        if not player.use_freeze_bomb():
            return False
        self.freeze_all(duration)
        return True

    @staticmethod
    def _occupied_cells(entity: object) -> set[tuple[int, int]]:
        cells = {entity.cell}
        target = getattr(entity, "target_cell", None)
        if target is not None:
            cells.add(target)
        return cells

    def check_collisions(self, player: Player) -> list[str]:
        if self.collision_cooldown > 0:
            return []

        player_cells = self._occupied_cells(player)
        events: list[str] = []

        for ghost in self.ghosts:
            if ghost.is_eaten:
                continue
            if not (player_cells & self._occupied_cells(ghost)):
                continue

            if ghost.frightened:
                if ghost.is_boss:
                    defeated = ghost.hit()
                    events.append("boss_hit")
                    if defeated:
                        ghost.eat()
                        self.eaten_count += 1
                elif ghost.eat():
                    self.eaten_count += 1
                    events.append("ghost_eaten")
                self.collision_cooldown = 0.25
                break

            if player.take_damage(1):
                events.append("damage")
                self.collision_cooldown = 0.6
                break

        return events

    handle_collisions = check_collisions

    def reset_positions(self) -> None:
        for ghost in self.ghosts:
            ghost.reset()
        self.collision_cooldown = 0.6

    def set_level(self, level: Level) -> None:
        self.ghosts.clear()
        self.level_number = level.level_number
        self.eaten_count = 0
        self.collision_cooldown = 0.0
        self.seed = getattr(level, "seed", self.seed)
        self._create_ghosts(level)

    def get_active_ghosts(self) -> list[Ghost]:
        return [ghost for ghost in self.ghosts if not ghost.is_eaten]

    def get_boss(self) -> BossGhost | None:
        for ghost in self.ghosts:
            if isinstance(ghost, BossGhost):
                return ghost
        return None
