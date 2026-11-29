from __future__ import annotations

import arcade
from PIL import Image, ImageOps
from settings import ASSETS_DIR


class AssetManager:
    """Загружает готовые PNG-спрайты из папки assets/."""

    def __init__(self) -> None:
        self._cache: dict[str, arcade.Texture] = {}
        self._empty = arcade.Texture(image=Image.new("RGBA", (30, 30), (0, 0, 0, 0)), name="empty")

    def get(self, key: str) -> arcade.Texture:
        if key in self._cache:
            return self._cache[key]
        path = ASSETS_DIR / f"{key}.png"
        if path.exists():
            tex = arcade.load_texture(str(path))
            self._cache[key] = tex
            return tex
        return self._empty

    def player_texture(self, direction: str, frame: int) -> arcade.Texture:
        f = frame % 2
        if (ASSETS_DIR / "player" / f"{direction.lower()}_{f}.png").exists():
            return self.get(f"player/{direction.lower()}_{f}")

        base = self.get(f"player/right_{f}")
        if direction == "RIGHT":
            return base

        key = f"player_rot_{direction}_{f}"
        if key not in self._cache:
            if direction == "LEFT":
                img = ImageOps.mirror(base.image)
            elif direction == "UP":
                img = base.image.rotate(90)
            elif direction == "DOWN":
                img = base.image.rotate(270)
            else:
                img = base.image
            self._cache[key] = arcade.Texture(image=img, name=key)
        return self._cache[key]

    def ghost_texture(self, ghost_type: str, frightened: bool = False,
                      frame: int = 0) -> arcade.Texture:
        f = frame % 2
        base_key = "ghosts/frightened" if frightened else f"ghosts/{ghost_type}"
        if (ASSETS_DIR / f"{base_key}_{f}.png").exists():
            return self.get(f"{base_key}_{f}")
        return self.get(base_key)

