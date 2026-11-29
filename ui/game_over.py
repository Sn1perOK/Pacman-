from __future__ import annotations

import arcade

from settings import CYAN, GOLD, GREEN, MUTED, PANEL, RED, TEXT, WINDOW_HEIGHT, WINDOW_WIDTH


class GameOverUI:
    """Экран завершения забега и отображения рекордов."""

    def __init__(self) -> None:
        self.title = arcade.Text("ИГРА ОКОНЧЕНА", 0, 0, RED, 28, anchor_x="center", bold=True)
        self.score = arcade.Text("", 0, 0, GOLD, 18, anchor_x="center", bold=True)
        self.level = arcade.Text("", 0, 0, TEXT, 15, anchor_x="center")
        self.best = arcade.Text("", 0, 0, CYAN, 13, anchor_x="center")
        self.restart = arcade.Text("R — начать новый забег", 0, 0, GREEN, 14, anchor_x="center", bold=True)
        self.menu = arcade.Text("ENTER или ESC — вернуться в меню", 0, 0, MUTED, 13, anchor_x="center")

    def draw(self, game) -> None:
        s = game.scale_factor
        cx, cy = WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2
        box_w, box_h = 540, 340

        arcade.draw_rect_filled(arcade.XYWH(game._sx(cx), game._sy(cy), box_w * s, box_h * s), PANEL)
        arcade.draw_rect_outline(arcade.XYWH(game._sx(cx), game._sy(cy), box_w * s, box_h * s), RED, max(1, 2 * s))

        best_score = game.save_manager.data.get("best_run_score", 0)
        best_level = game.save_manager.data.get("best_level", 1)

        items = [
            (self.title, None, cy + 115, 28, 14),
            (self.score, f"Итоговый счёт: {game.currency.net_score}", cy + 55, 18, 10),
            (self.level, f"Достигнутый уровень: {game.level_number}", cy + 20, 15, 9),
            (self.best, f"Лучший счёт: {best_score}  ·  Макс. уровень: {best_level}", cy - 25, 13, 8),
            (self.restart, None, cy - 85, 14, 9),
            (self.menu, None, cy - 115, 13, 8),
        ]
        for obj, text, y, size, min_size in items:
            if text is not None:
                obj.text = text
            obj.x = game._sx(cx)
            obj.y = game._sy(y)
            obj.font_size = max(min_size, int(size * s))
            obj.draw()
