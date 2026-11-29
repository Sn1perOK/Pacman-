"""Shared configuration for PAC-MAN."""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ROOT_DIR / "assets"
SAVE_DIR = ROOT_DIR / "saves"

WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 780
WINDOW_TITLE = "PAC-MAN"

MAP_COLUMNS = 21
MAP_ROWS = 17
TILE_SIZE = 30
MAP_ORIGIN_X = 32
MAP_ORIGIN_Y = 72
MAP_PIXEL_WIDTH = MAP_COLUMNS * TILE_SIZE
MAP_PIXEL_HEIGHT = MAP_ROWS * TILE_SIZE

FPS = 60
BASE_PLAYER_TILES_PER_SECOND = 5.0
BASE_GHOST_TILES_PER_SECOND = 2.45
MAX_GHOSTS = 6
MAX_LIVES = 7

BACKGROUND = (7, 10, 25)
PANEL = (13, 19, 42)
PANEL_HIGHLIGHT = (22, 32, 66)
TEXT = (228, 238, 255)
MUTED = (126, 146, 184)
CYAN = (53, 225, 255)
GOLD = (255, 207, 69)
PINK = (255, 83, 171)
GREEN = (83, 242, 165)
RED = (255, 91, 112)

DIFFICULTIES = {
    "easy": {
        "label": "ЛЁГКАЯ",
        "starting_lives": 4,
        "ghost_speed_multiplier": 0.78,
        "frightened_duration": 8.5,
    },
    "normal": {
        "label": "НОРМАЛЬНАЯ",
        "starting_lives": 3,
        "ghost_speed_multiplier": 1.0,
        "frightened_duration": 7.0,
    },
    "hard": {
        "label": "СЛОЖНАЯ",
        "starting_lives": 2,
        "ghost_speed_multiplier": 1.22,
        "frightened_duration": 5.5,
    },
}

DIRECTION_DELTAS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
}

DIRECTION_ANGLES = {
    "RIGHT": 0,
    "UP": 90,
    "LEFT": 180,
    "DOWN": 270,
}
