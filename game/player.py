"""Grid-based player movement and run-time upgrade stats."""
from __future__ import annotations

from settings import BASE_PLAYER_TILES_PER_SECOND, DIRECTION_DELTAS, MAX_LIVES
from game.level import Cell, Level


class Player:
    """Pac-Man's movement model. Rendering is handled by the Arcade game view."""

    def __init__(self, spawn: Cell, starting_lives: int = 3) -> None:
        self.spawn_position = spawn
        self.cell = spawn
        self.target_cell: Cell | None = None
        self.move_progress = 0.0
        self.direction = "LEFT"
        self.queued_direction: str | None = None
        self.lives = starting_lives
        self.max_lives = 7
        self.invulnerability_timer = 0.0
        self.animation_timer = 0.0
        self.stats = {
            "speed_multiplier": 1.0,
            "magnet_radius": 0,
            "power_duration": 7.0,
            "points_multiplier": 1.0,
            "shield_charges": 0,
            "freeze_bombs": 0,
        }
        self.active_buffs = {
            "speed": 0.0,
            "magnet": 0.0,
        }

    @property
    def speed_tiles_per_second(self) -> float:
        speed = BASE_PLAYER_TILES_PER_SECOND * self.stats["speed_multiplier"]
        if self.active_buffs["speed"] > 0:
            speed *= 1.35
        return speed

    @property
    def shield_charges(self) -> int:
        return int(self.stats["shield_charges"])

    @property
    def magnet_radius(self) -> int:
        if self.active_buffs["magnet"] > 0:
            return max(2, int(self.stats["magnet_radius"]))
        return int(self.stats["magnet_radius"])

    def set_direction(self, direction: str, level: Level) -> None:
        if direction not in DIRECTION_DELTAS:
            return
        self.queued_direction = direction
        if self.target_cell is None:
            self._try_start_move(direction, level)

    def _neighbor(self, direction: str) -> Cell:
        dx, dy = DIRECTION_DELTAS[direction]
        return self.cell[0] + dx, self.cell[1] + dy

    def _try_start_move(self, direction: str, level: Level) -> bool:
        target = self._neighbor(direction)
        if not level.is_walkable(target):
            return False
        self.direction = direction
        self.target_cell = target
        self.move_progress = 0.0
        return True

    def update(self, delta_time: float, level: Level) -> Cell | None:
        """Advance movement; return the newly entered cell when a tile is reached."""
        self.animation_timer += delta_time
        self.invulnerability_timer = max(0.0, self.invulnerability_timer - delta_time)
        for name in self.active_buffs:
            self.active_buffs[name] = max(0.0, self.active_buffs[name] - delta_time)

        entered: Cell | None = None
        remaining_time = max(0.0, delta_time)
        # The loop keeps movement smooth if a long frame spans multiple tiles.
        for _ in range(4):
            if self.target_cell is None:
                chosen = None
                if self.queued_direction:
                    candidate = self._neighbor(self.queued_direction)
                    if level.is_walkable(candidate):
                        chosen = self.queued_direction
                if chosen is None and self.direction:
                    candidate = self._neighbor(self.direction)
                    if level.is_walkable(candidate):
                        chosen = self.direction
                if chosen is None or not self._try_start_move(chosen, level):
                    break
                if chosen == self.queued_direction:
                    self.queued_direction = None

            needed = (1.0 - self.move_progress) / self.speed_tiles_per_second
            used = min(remaining_time, needed)
            self.move_progress += used * self.speed_tiles_per_second
            remaining_time -= used
            if self.move_progress >= 0.999999:
                self.cell = self.target_cell
                self.target_cell = None
                self.move_progress = 0.0
                entered = self.cell
                if remaining_time <= 0:
                    break
            else:
                break
        return entered

    def world_position(self, level: Level) -> tuple[float, float]:
        start_x, start_y = level.cell_to_world(self.cell)
        if self.target_cell is None:
            return start_x, start_y
        end_x, end_y = level.cell_to_world(self.target_cell)
        p = max(0.0, min(1.0, self.move_progress))
        return start_x + (end_x - start_x) * p, start_y + (end_y - start_y) * p

    def take_damage(self, amount: int = 1) -> bool:
        """Lose a life unless protected; return True if damage was applied."""
        if self.invulnerability_timer > 0 or self.lives <= 0:
            return False
        if self.shield_charges > 0:
            self.stats["shield_charges"] -= 1
            self.invulnerability_timer = 0.8
            return True
        self.lives = max(0, self.lives - max(1, amount))
        self.invulnerability_timer = 2.0
        self.reset_position()
        return True

    def heal(self, amount: int = 1) -> None:
        self.lives = min(self.max_lives, self.lives + max(0, amount))

    def reset_position(self) -> None:
        self.cell = self.spawn_position
        self.target_cell = None
        self.move_progress = 0.0
        self.direction = "LEFT"
        self.queued_direction = None

    def apply_upgrade(self, stat_name: str, value: float) -> bool:
        """Apply an upgrade; return False when unknown or already at its cap."""
        amount = max(0.0, float(value))
        if amount <= 0:
            return False

        if stat_name == "extra_life":
            if self.max_lives >= MAX_LIVES and self.lives >= self.max_lives:
                return False
            self.max_lives = min(MAX_LIVES, self.max_lives + int(amount))
            self.heal(int(amount))
            return True

        if stat_name not in self.stats:
            return False

        caps = {
            "speed_multiplier": 2.5,
            "points_multiplier": 2.5,
            "magnet_radius": 6,
            "power_duration": 20.0,
            "shield_charges": 5,
            "freeze_bombs": 5,
        }
        current = self.stats[stat_name]
        cap = caps.get(stat_name)
        if cap is None or current >= cap:
            return False
        if stat_name in {"magnet_radius", "shield_charges", "freeze_bombs"}:
            new_value = min(cap, int(current + amount))
        else:
            new_value = min(cap, current + amount)
        if new_value == current:
            return False
        self.stats[stat_name] = new_value
        return True

    def activate_pickup(self, pickup_type: str) -> bool:
        duration = float(self.stats["power_duration"])
        if pickup_type == "speed":
            self.active_buffs["speed"] = max(self.active_buffs["speed"], duration)
        elif pickup_type == "magnet":
            self.active_buffs["magnet"] = max(self.active_buffs["magnet"], duration)
        elif pickup_type == "shield":
            self.stats["shield_charges"] = min(5, self.stats["shield_charges"] + 1)
        elif pickup_type == "heart":
            self.heal(1)
        else:
            return False
        return True

    def use_freeze_bomb(self) -> bool:
        if self.stats["freeze_bombs"] <= 0:
            return False
        self.stats["freeze_bombs"] -= 1
        return True

    def get_animation_frame(self) -> int:
        return int(self.animation_timer * 10) % 2
