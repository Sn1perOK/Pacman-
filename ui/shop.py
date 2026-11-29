from __future__ import annotations

import arcade

from settings import CYAN, GOLD, GREEN, MUTED, PANEL, PANEL_HIGHLIGHT, RED, TEXT, WINDOW_HEIGHT, WINDOW_WIDTH


class ShopUI:
    """Окно магазина улучшений между уровнями."""

    def __init__(self) -> None:
        self.header = arcade.Text("", 0, 0, GOLD, 20, anchor_x="center", bold=True)
        self.balance = arcade.Text("", 0, 0, CYAN, 15, anchor_x="center", bold=True)
        self.footer = arcade.Text(
            "Нажмите 1–7 для покупки  |  ENTER или SPACE — следующий уровень",
            0, 0, GOLD, 13, anchor_x="center", bold=True,
        )
        self.rows = [
            (
                arcade.Text("", 0, 0, TEXT, 13, bold=True),
                arcade.Text("", 0, 0, MUTED, 11),
                arcade.Text("", 0, 0, GREEN, 13, anchor_x="right", bold=True),
            )
            for _ in range(7)
        ]

    def draw(self, game) -> None:
        s = game.scale_factor
        win_w = game.window.width if game.window else WINDOW_WIDTH
        win_h = game.window.height if game.window else WINDOW_HEIGHT
        arcade.draw_rect_filled(arcade.XYWH(win_w / 2, win_h / 2, win_w, win_h), (3, 6, 18, 215))

        box_w, box_h = 760, 560
        cx, cy = WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2
        arcade.draw_rect_filled(arcade.XYWH(game._sx(cx), game._sy(cy), box_w * s, box_h * s), PANEL)
        arcade.draw_rect_outline(arcade.XYWH(game._sx(cx), game._sy(cy), box_w * s, box_h * s), GOLD, max(1, 2 * s))

        self.header.text = f"МАГАЗИН УЛУЧШЕНИЙ · УРОВЕНЬ {game.level_number} ПРОЙДЕН"
        self.header.x, self.header.y = game._sx(cx), game._sy(cy + box_h / 2 - 42)
        self.header.font_size = max(11, int(20 * s))
        self.header.draw()

        self.balance.text = f"Доступно очков: {game.currency.balance}"
        self.balance.x, self.balance.y = game._sx(cx), game._sy(cy + box_h / 2 - 74)
        self.balance.font_size = max(9, int(15 * s))
        self.balance.draw()

        start_y = cy + box_h / 2 - 125
        for idx, offer in enumerate(game.shop_offers[:7]):
            row_y = start_y - idx * 52
            is_max = offer.level >= offer.max_level
            can_buy = not is_max and game.currency.can_afford(offer.cost)

            arcade.draw_rect_filled(arcade.XYWH(game._sx(cx), game._sy(row_y), (box_w - 60) * s, 42 * s), PANEL_HIGHLIGHT)
            name_t, desc_t, price_t = self.rows[idx]

            name_t.text = f"[{idx + 1}] {offer.name} ({offer.level}/{offer.max_level})"
            name_t.color = TEXT if not is_max else MUTED
            name_t.x, name_t.y = game._sx(cx - box_w / 2 + 45), game._sy(row_y - 6)
            name_t.font_size = max(8, int(13 * s))
            name_t.draw()

            desc_t.text = offer.description
            desc_t.x, desc_t.y = game._sx(cx - 40), game._sy(row_y - 6)
            desc_t.font_size = max(7, int(11 * s))
            desc_t.draw()

            price_t.text = "МАКС." if is_max else f"{offer.cost} очк."
            price_t.color = MUTED if is_max else (GREEN if can_buy else RED)
            price_t.x, price_t.y = game._sx(cx + box_w / 2 - 45), game._sy(row_y - 6)
            price_t.font_size = max(8, int(13 * s))
            price_t.draw()

        self.footer.x, self.footer.y = game._sx(cx), game._sy(cy - box_h / 2 + 26)
        self.footer.font_size = max(8, int(13 * s))
        self.footer.draw()
