"""Procedurally generated, fully connected grid mazes."""
from __future__ import annotations

from collections import deque
import random
from typing import Iterable

from settings import MAP_COLUMNS, MAP_ROWS, MAP_ORIGIN_X, MAP_ORIGIN_Y, TILE_SIZE

Cell = tuple[int, int]  # (column, row), row 0 is the top row


class Level:
    """A deterministic maze for a given run seed and level number.

    The maze is carved with randomized depth-first search, then a few extra
    walls are removed to create loops and more interesting chase routes.
    Every walkable tile belongs to the same connected component.
    """

    def __init__(
        self,
        level_number: int,
        ghost_count: int | None = None,
        seed: int | None = None,
        columns: int = MAP_COLUMNS,
        rows: int = MAP_ROWS,
    ) -> None:
        if columns < 9 or rows < 9 or columns % 2 == 0 or rows % 2 == 0:
            raise ValueError("Maze dimensions must be odd numbers of at least 9")
        self.level_number = max(1, int(level_number))
        self.columns = columns
        self.rows = rows
        self.seed = seed if seed is not None else self.level_number * 7919 + 104729
        self.rng = random.Random(self.seed)
        self.ghost_count = ghost_count if ghost_count is not None else min(6, self.level_number + 1)
        self.ghost_count = max(1, min(6, int(self.ghost_count)))
        self.grid: list[list[int]] = [[1 for _ in range(columns)] for _ in range(rows)]
        self.player_spawn: Cell = (1, 1)
        self.ghost_spawns: list[Cell] = []
        self._generate_maze()
        self.walkable_cells = self._get_walkable_cells()
        self.ghost_spawns = self._choose_ghost_spawns(self.ghost_count)
        self.point_multiplier = 1.0 + (self.level_number - 1) * 0.15

    def _generate_maze(self) -> None:
        start = self.player_spawn
        self.grid[start[1]][start[0]] = 0
        stack = [start]
        visited = {start}
        directions = ((0, -2), (0, 2), (-2, 0), (2, 0))

        while stack:
            col, row = stack[-1]
            candidates = []
            for dx, dy in directions:
                nxt = (col + dx, row + dy)
                if 1 <= nxt[0] < self.columns - 1 and 1 <= nxt[1] < self.rows - 1 and nxt not in visited:
                    candidates.append((nxt, (col + dx // 2, row + dy // 2)))
            if not candidates:
                stack.pop()
                continue
            self.rng.shuffle(candidates)
            nxt, between = candidates[0]
            self.grid[between[1]][between[0]] = 0
            self.grid[nxt[1]][nxt[0]] = 0
            visited.add(nxt)
            stack.append(nxt)

        # Open selected walls between existing corridors to reduce dead ends.
        candidates_to_open: list[Cell] = []
        for row in range(1, self.rows - 1):
            for col in range(1, self.columns - 1):
                if self.grid[row][col] == 0:
                    continue
                horizontal = self.grid[row][col - 1] == 0 and self.grid[row][col + 1] == 0
                vertical = self.grid[row - 1][col] == 0 and self.grid[row + 1][col] == 0
                if horizontal or vertical:
                    candidates_to_open.append((col, row))
        self.rng.shuffle(candidates_to_open)
        loop_count = min(len(candidates_to_open), 12 + min(self.level_number, 10) * 2)
        for col, row in candidates_to_open[:loop_count]:
            self.grid[row][col] = 0

    def _get_walkable_cells(self) -> set[Cell]:
        return {
            (col, row)
            for row in range(self.rows)
            for col in range(self.columns)
            if self.grid[row][col] == 0
        }

    def _choose_ghost_spawns(self, count: int) -> list[Cell]:
        distances = self.distance_map(self.player_spawn)
        min_distance = 10
        candidates = [cell for cell in self.walkable_cells if distances.get(cell, -1) >= min_distance]
        if len(candidates) < count:
            min_distance = 6
            candidates = [cell for cell in self.walkable_cells if distances.get(cell, -1) >= min_distance]
        selected: list[Cell] = []
        selected_distance_maps: list[dict[Cell, int]] = []
        while candidates and len(selected) < count:
            if not selected:
                chosen = max(candidates, key=lambda cell: distances.get(cell, -1))
            else:
                chosen = max(
                    candidates,
                    key=lambda cell: min(distance_map.get(cell, 10**9)
                                         for distance_map in selected_distance_maps),
                )
            selected.append(chosen)
            candidates.remove(chosen)
            selected_distance_maps.append(self.distance_map(chosen))
        return selected

    def is_walkable(self, cell: Cell) -> bool:
        col, row = cell
        return 0 <= col < self.columns and 0 <= row < self.rows and self.grid[row][col] == 0

    def get_walkable_neighbors(self, cell: Cell) -> list[Cell]:
        col, row = cell
        neighbors = [(col, row - 1), (col, row + 1), (col - 1, row), (col + 1, row)]
        return [candidate for candidate in neighbors if self.is_walkable(candidate)]

    def shortest_path(self, start: Cell, target: Cell) -> list[Cell]:
        """Return cells after start through target; empty if no path or same cell."""
        if not self.is_walkable(start) or not self.is_walkable(target) or start == target:
            return []
        queue = deque([start])
        came_from: dict[Cell, Cell | None] = {start: None}
        while queue:
            current = queue.popleft()
            if current == target:
                break
            for neighbor in self.get_walkable_neighbors(current):
                if neighbor not in came_from:
                    came_from[neighbor] = current
                    queue.append(neighbor)
        if target not in came_from:
            return []
        path = []
        current: Cell | None = target
        while current is not None and current != start:
            path.append(current)
            current = came_from[current]
        path.reverse()
        return path

    def next_step(self, start: Cell, target: Cell) -> Cell | None:
        path = self.shortest_path(start, target)
        return path[0] if path else None

    def distance_map(self, start: Cell) -> dict[Cell, int]:
        if not self.is_walkable(start):
            return {}
        distances = {start: 0}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in self.get_walkable_neighbors(current):
                if neighbor not in distances:
                    distances[neighbor] = distances[current] + 1
                    queue.append(neighbor)
        return distances

    def distance(self, start: Cell, target: Cell) -> int:
        return self.distance_map(start).get(target, 10**9)

    def nearest_walkable(self, target: Cell) -> Cell:
        if self.is_walkable(target):
            return target
        col, row = target
        for radius in range(1, max(self.columns, self.rows)):
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    if abs(dx) != radius and abs(dy) != radius:
                        continue
                    candidate = (col + dx, row + dy)
                    if self.is_walkable(candidate):
                        return candidate
        return self.player_spawn

    def project_cell(self, start: Cell, direction: str, distance: int) -> Cell:
        deltas = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}
        dx, dy = deltas.get(direction, (0, 0))
        target = start
        for _ in range(max(0, distance)):
            candidate = (target[0] + dx, target[1] + dy)
            if not self.is_walkable(candidate):
                break
            target = candidate
        return target

    def cell_to_world(self, cell: Cell) -> tuple[float, float]:
        col, row = cell
        x = MAP_ORIGIN_X + (col + 0.5) * TILE_SIZE
        y = MAP_ORIGIN_Y + (self.rows - row - 0.5) * TILE_SIZE
        return x, y

    def world_to_cell(self, x: float, y: float) -> Cell:
        col = int((x - MAP_ORIGIN_X) // TILE_SIZE)
        row_from_bottom = int((y - MAP_ORIGIN_Y) // TILE_SIZE)
        row = self.rows - row_from_bottom - 1
        return col, row

    def iter_cells(self) -> Iterable[tuple[Cell, bool]]:
        for row in range(self.rows):
            for col in range(self.columns):
                yield (col, row), self.grid[row][col] == 0
