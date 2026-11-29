from __future__ import annotations

import arcade

from settings import (
    CYAN, DIFFICULTIES, GOLD, GREEN, MAP_ORIGIN_X, MAP_ORIGIN_Y,
    MAP_PIXEL_HEIGHT, MAP_PIXEL_WIDTH, MUTED, PANEL, PANEL_HIGHLIGHT,
    PINK, RED, TEXT, WINDOW_HEIGHT, WINDOW_WIDTH,
)


class HUD:
    """Боковая информационная панель и экран паузы."""

    def __init__(self) -> None:
        self.t_level = arcade.Text("", 0, 0, GOLD, 22, bold=True)
        self.t_diff = arcade.Text("", 0, 0, MUTED, 11)
        self.t_points = arcade.Text("", 0, 0, CYAN, 18, bold=True)
        self.t_net = arcade.Text("", 0, 0, MUTED, 11)
        self.t_lives = arcade.Text("", 0, 0, RED, 15, bold=True)
        self.t_charges = arcade.Text("", 0, 0, GREEN, 13)
        self.t_goals = arcade.Text("", 0, 0, TEXT, 13)
        self.t_stats_hdr = arcade.Text("ХАРАКТЕРИСТИКИ:", 0, 0, MUTED, 11, bold=True)
        self.t_speed = arcade.Text("", 0, 0, TEXT, 12)
        self.t_magnet = arcade.Text("", 0, 0, TEXT, 12)
        self.t_mult = arcade.Text("", 0, 0, TEXT, 12)
        self.t_buff_speed = arcade.Text("", 0, 0, CYAN, 12, bold=True)
        self.t_buff_magnet = arcade.Text("", 0, 0, PINK, 12, bold=True)
        self.t_ctrl_1 = arcade.Text("WASD / Стрелки — движение", 0, 0, MUTED, 11)
        self.t_ctrl_2 = arcade.Text("E — заморозка  |  SPACE — пауза", 0, 0, MUTED, 11)
        self.t_ctrl_3 = arcade.Text("ESC — меню паузы", 0, 0, MUTED, 11)

        self.p_title = arcade.Text("ПАУЗА", 0, 0, GOLD, 28, anchor_x="center", bold=True)
        self.p_resume = arcade.Text("SPACE — продолжить игру", 0, 0, TEXT, 14, anchor_x="center")
        self.p_menu = arcade.Text("ESC — выйти в главное меню", 0, 0, MUTED, 13, anchor_x="center")

    def _draw_line(self, obj: arcade.Text, x: float, y: float, size: int, min_size: int, text: str | None = None) -> None:
        if text is not None:
            obj.text = text
        obj.x = x
        obj.y = y
        obj.font_size = max(min_size, size)
        obj.draw()

    def draw(self, game) -> None:
        player = game.player
        collectibles = game.collectibles
        if player is None or collectibles is None:
            return

        s = game.scale_factor
        panel_x = MAP_ORIGIN_X + MAP_PIXEL_WIDTH + 28
        panel_w = WINDOW_WIDTH - panel_x - 28
        panel_cx = panel_x + panel_w / 2
        panel_cy = MAP_ORIGIN_Y + MAP_PIXEL_HEIGHT / 2

        arcade.draw_rect_filled(arcade.XYWH(game._sx(panel_cx), game._sy(panel_cy), panel_w * s, MAP_PIXEL_HEIGHT * s), PANEL)
        arcade.draw_rect_outline(arcade.XYWH(game._sx(panel_cx), game._sy(panel_cy), panel_w * s, MAP_PIXEL_HEIGHT * s), PANEL_HIGHLIGHT, max(1, 2 * s))

        x = game._sx(panel_x + 22)
        y = MAP_ORIGIN_Y + MAP_PIXEL_HEIGHT - 38
        diff_label = DIFFICULTIES.get(game.difficulty, {}).get("label", "НОРМАЛЬНАЯ")

        self._draw_line(self.t_level, x, game._sy(y), int(22 * s), 10, f"УРОВЕНЬ {game.level_number}")
        y -= 26
        self._draw_line(self.t_diff, x, game._sy(y), int(11 * s), 8, f"Сложность: {diff_label} · x{game.point_multiplier:.2f}")
        y -= 42
        self._draw_line(self.t_points, x, game._sy(y), int(18 * s), 10, f"ОЧКИ: {game.currency.balance}")
        y -= 24
        self._draw_line(self.t_net, x, game._sy(y), int(11 * s), 8, f"Всего за забег: {game.currency.net_score}")
        y -= 38
        self._draw_line(self.t_lives, x, game._sy(y), int(15 * s), 9, f"ЖИЗНИ: {player.lives} / {player.max_lives}")
        y -= 26
        self._draw_line(self.t_charges, x, game._sy(y), int(13 * s), 8, f"ЩИТЫ: {player.shield_charges}   КРИО [E]: {int(player.stats['freeze_bombs'])}")
        y -= 34
        self._draw_line(self.t_goals, x, game._sy(y), int(13 * s), 8, f"ОСТАЛОСЬ ЦЕЛЕЙ: {collectibles.remaining_objectives}")
        y -= 38
        self._draw_line(self.t_stats_hdr, x, game._sy(y), int(11 * s), 8)
        y -= 22
        self._draw_line(self.t_speed, x, game._sy(y), int(12 * s), 8, f"Скорость: x{player.stats['speed_multiplier']:.2f}")
        y -= 20
        self._draw_line(self.t_magnet, x, game._sy(y), int(12 * s), 8, f"Радиус магнита: {player.magnet_radius}")
        y -= 20
        self._draw_line(self.t_mult, x, game._sy(y), int(12 * s), 8, f"Множитель очков: x{player.stats['points_multiplier']:.2f}")

        y -= 34
        if player.active_buffs["speed"] > 0:
            self._draw_line(self.t_buff_speed, x, game._sy(y), int(12 * s), 8, f"ТУРБО: {player.active_buffs['speed']:.1f}с")
            y -= 20
        if player.active_buffs["magnet"] > 0:
            self._draw_line(self.t_buff_magnet, x, game._sy(y), int(12 * s), 8, f"МАГНИТ: {player.active_buffs['magnet']:.1f}с")

        bottom_y = MAP_ORIGIN_Y + 20
        self._draw_line(self.t_ctrl_1, x, game._sy(bottom_y + 38), int(11 * s), 8)
        self._draw_line(self.t_ctrl_2, x, game._sy(bottom_y + 18), int(11 * s), 8)
        self._draw_line(self.t_ctrl_3, x, game._sy(bottom_y - 2), int(11 * s), 8)

    def draw_paused_overlay(self, game=None) -> None:
        s = game.scale_factor if game else 1.0
        sx = game._sx if game else (lambda v: v)
        sy = game._sy if game else (lambda v: v)
        win_w = game.window.width if game and game.window else WINDOW_WIDTH
        win_h = game.window.height if game and game.window else WINDOW_HEIGHT

        arcade.draw_rect_filled(arcade.XYWH(win_w / 2, win_h / 2, win_w, win_h), (3, 6, 18, 200))
        arcade.draw_rect_filled(arcade.XYWH(sx(WINDOW_WIDTH / 2), sy(WINDOW_HEIGHT / 2), 460 * s, 190 * s), PANEL)
        arcade.draw_rect_outline(arcade.XYWH(sx(WINDOW_WIDTH / 2), sy(WINDOW_HEIGHT / 2), 460 * s, 190 * s), CYAN, max(1, 2 * s))

        self._draw_line(self.p_title, sx(WINDOW_WIDTH / 2), sy(WINDOW_HEIGHT / 2 + 36), int(28 * s), 14)
        self._draw_line(self.p_resume, sx(WINDOW_WIDTH / 2), sy(WINDOW_HEIGHT / 2 - 12), int(14 * s), 9)
        self._draw_line(self.p_menu, sx(WINDOW_WIDTH / 2), sy(WINDOW_HEIGHT / 2 - 42), int(13 * s), 8)
