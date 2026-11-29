"""Main Arcade window: integrates core gameplay, enemies, economy and UI."""
from __future__ import annotations

import random

import arcade

from settings import (
    ASSETS_DIR, BACKGROUND, CYAN, DIFFICULTIES, GOLD, MAP_COLUMNS,
    MAP_ORIGIN_X, MAP_ORIGIN_Y, MAP_PIXEL_HEIGHT, MAP_PIXEL_WIDTH,
    MAP_ROWS, PANEL, RED, TILE_SIZE, WINDOW_HEIGHT, WINDOW_TITLE, WINDOW_WIDTH,
)
from game.assets import AssetManager
from game.audio import AudioManager
from game.collectibles import CollectibleManager
from game.level import Level
from game.player import Player
from enemies.ghost_manager import GhostManager
from progression.currency import CurrencyManager
from progression.save_manager import SaveManager
from progression.upgrades import UpgradeManager
from ui.game_over import GameOverUI
from ui.hud import HUD
from ui.menu import MenuUI
from ui.shop import ShopUI


class PacmanGame(arcade.Window):
    """Full game window. Keyboard input is translated into model commands."""

    def __init__(self) -> None:
        super().__init__(WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE, update_rate=1 / 60, draw_rate=1 / 60, vsync=True)
        self.background_color = BACKGROUND
        self.assets = AssetManager()
        self.audio = AudioManager()
        self.menu_ui = MenuUI()
        self.hud = HUD()
        self.shop_ui = ShopUI()
        self.game_over_ui = GameOverUI()
        self.currency = CurrencyManager()
        self.upgrade_manager = UpgradeManager()
        self.save_manager = SaveManager(ASSETS_DIR.parent / "saves" / "profile.json")
        self.ghost_manager = GhostManager()

        self.state = "menu"
        self.difficulty = "normal"
        self.level_number = 1
        self.run_seed = 0
        self.level: Level | None = None
        self.player: Player | None = None
        self.collectibles: CollectibleManager | None = None
        self.shop_offers = []
        self.message = ""
        self.message_timer = 0.0
        self.magnet_tick = 0.0
        self.total_run_time = 0.0

    @property
    def point_multiplier(self) -> float:
        if self.level is None:
            return 1.0
        return self.level.point_multiplier

    def start_new_run(self, difficulty: str = "normal") -> None:
        self.difficulty = difficulty if difficulty in DIFFICULTIES else "normal"
        self.level_number = 1
        self.run_seed = random.randint(1, 2_000_000_000)
        self.currency.reset_run()
        self.upgrade_manager.reset_run()
        starting_lives = DIFFICULTIES[self.difficulty]["starting_lives"]
        self.player = Player((1, 1), starting_lives)
        self.total_run_time = 0.0
        self._load_level()
        self.state = "playing"
        self._set_message("Собирай очки и избегай призраков!")

    def _load_level(self) -> None:
        ghost_count = min(6, self.level_number + 1)
        self.level = Level(
            self.level_number,
            ghost_count=ghost_count,
            seed=self.run_seed + self.level_number * 104729,
            columns=MAP_COLUMNS,
            rows=MAP_ROWS,
        )
        if self.player is None:
            self.player = Player(self.level.player_spawn, DIFFICULTIES[self.difficulty]["starting_lives"])
        else:
            self.player.spawn_position = self.level.player_spawn
            self.player.reset_position()
        self.collectibles = CollectibleManager(self.level)
        self.ghost_manager.spawn_for_level(self.level, self.difficulty)
        self.magnet_tick = 0.0

    def _set_message(self, message: str, duration: float = 2.2) -> None:
        self.message = message
        self.message_timer = duration

    def _process_pickups(self, events) -> None:
        if self.player is None:
            return
        for event in events:
            if event.points:
                awarded = max(1, round(event.points * self.player.stats["points_multiplier"]))
                self.currency.add_points(awarded)
                self.audio.play("point", 0.16 if event.kind == "dot" else 0.28)
                self._set_message(f"+{awarded} очков")
            if event.buff_type:
                buff = event.buff_type
                self.audio.play("pickup", 0.35)
                if buff == "freeze":
                    self.ghost_manager.freeze_all(self.player.stats["power_duration"] * 0.65)
                    self._set_message("КРИО-ВОЛНА! Призраки заморожены")
                elif buff == "fright":
                    self.ghost_manager.activate_frightened(self.player.stats["power_duration"])
                    self._set_message("ЭНЕРГОВОЛНА! Призраков можно съесть")
                elif self.player.activate_pickup(buff):
                    labels = {
                        "speed": "ТУРБО: скорость увеличена",
                        "magnet": "МАГНИТ: собирай очки поблизости",
                        "shield": "ЩИТ: поглоти одно столкновение",
                        "heart": "+1 ЖИЗНЬ",
                    }
                    self._set_message(labels.get(buff, "Бонус получен"))

    def _handle_entered_cell(self) -> None:
        if self.player is None or self.collectibles is None:
            return
        events = self.collectibles.collect_at(self.player.cell, self.point_multiplier)
        self._process_pickups(events)

    def _update_playing(self, delta_time: float) -> None:
        if self.player is None or self.level is None or self.collectibles is None:
            return
        self.total_run_time += delta_time
        entered = self.player.update(delta_time, self.level)
        if entered is not None:
            self._handle_entered_cell()

        # Magnet collects one nearby point on a short cadence, not every frame.
        self.magnet_tick += delta_time
        if self.magnet_tick >= 0.28:
            self.magnet_tick = 0.0
            magnet_radius = self.player.magnet_radius
            if magnet_radius > 0:
                self._process_pickups(
                    self.collectibles.collect_with_magnet(self.player.cell, magnet_radius, self.point_multiplier, self.level)
                )

        self.ghost_manager.update(delta_time, self.player, self.level)
        collisions = self.ghost_manager.check_collisions(self.player)
        for event in collisions:
            if event == "eaten":
                reward = round(60 * self.point_multiplier * self.player.stats["points_multiplier"])
                self.currency.add_points(reward)
                self._set_message(f"Призрак съеден: +{reward} очков")
            elif event == "hit":
                self.audio.play("damage", 0.4)
                if self.player.lives <= 0:
                    self._finish_run()
                else:
                    self._set_message("Осторожно! Ты потерял жизнь", 1.8)
            elif event == "shielded":
                self._set_message("ЩИТ поглотил столкновение", 1.5)

        self.message_timer = max(0.0, self.message_timer - delta_time)
        if self.collectibles.remaining_objectives <= 0 and self.state == "playing":
            self._enter_shop()

    def _enter_shop(self) -> None:
        self.state = "shop"
        self.shop_offers = self.upgrade_manager.get_shop_offers(self.level_number)
        self._set_message(f"Уровень {self.level_number} пройден!")

    def _finish_run(self) -> None:
        self.save_manager.record_run(self.currency.net_score, self.level_number)
        self.state = "game_over"

    def _start_next_level(self) -> None:
        self.level_number += 1
        self._load_level()
        self.state = "playing"
        self._set_message(f"УРОВЕНЬ {self.level_number} · множитель x{self.point_multiplier:.2f}")

    def _buy_upgrade(self, index: int) -> None:
        if not (0 <= index < len(self.shop_offers)) or self.player is None:
            return
        offer = self.shop_offers[index]
        if self.upgrade_manager.buy(offer.upgrade_id, self.level_number, self.currency, self.player):
            self.audio.play("purchase", 0.35)
            self._set_message(f"Куплено: {offer.name}")
            self.shop_offers = self.upgrade_manager.get_shop_offers(self.level_number)
        else:
            self._set_message("Недостаточно очков или улучшение недоступно")

    def on_update(self, delta_time: float) -> None:
        if self.state == "playing":
            self._update_playing(delta_time)
        elif self.message_timer > 0:
            self.message_timer = max(0.0, self.message_timer - delta_time)

    def on_key_press(self, symbol: int, modifiers: int) -> None:
        if self.state == "menu":
            selected = self.menu_ui.handle_key(symbol)
            if selected:
                self.start_new_run(selected)
            return

        if self.state == "game_over":
            if symbol == arcade.key.R:
                self.start_new_run(self.difficulty)
            elif symbol in (arcade.key.ENTER, arcade.key.ESCAPE):
                self.state = "menu"
            return

        if self.state == "shop":
            if arcade.key.KEY_1 <= symbol <= arcade.key.KEY_7:
                self._buy_upgrade(symbol - arcade.key.KEY_1)
            elif symbol in (arcade.key.ENTER, arcade.key.SPACE):
                self._start_next_level()
            elif symbol == arcade.key.ESCAPE:
                self._start_next_level()
            return

        if self.state == "paused":
            if symbol == arcade.key.SPACE:
                self.state = "playing"
            elif symbol == arcade.key.ESCAPE:
                self.state = "menu"
            return

        if self.state == "playing":
            direction_keys = {
                arcade.key.UP: "UP", arcade.key.W: "UP",
                arcade.key.DOWN: "DOWN", arcade.key.S: "DOWN",
                arcade.key.LEFT: "LEFT", arcade.key.A: "LEFT",
                arcade.key.RIGHT: "RIGHT", arcade.key.D: "RIGHT",
            }
            if symbol in direction_keys and self.player and self.level:
                self.player.set_direction(direction_keys[symbol], self.level)
            elif symbol == arcade.key.SPACE:
                self.state = "paused"
            elif symbol == arcade.key.ESCAPE:
                self.state = "paused"
            elif symbol == arcade.key.E and self.player and self.player.use_freeze_bomb():
                self.ghost_manager.freeze_all(self.player.stats["power_duration"] * 0.65)
                self._set_message("КРИОЗАРЯД АКТИВИРОВАН")

    def on_draw(self) -> None:
        self.clear()
        if self.state == "menu":
            self._draw_menu_backdrop()
            self.menu_ui.draw(
                self.save_manager.data["best_run_score"],
                self.save_manager.data["best_level"],
                self.save_manager.data["total_runs"],
            )
            return

        if self.level is not None and self.player is not None and self.collectibles is not None:
            self._draw_game_world()
            self.hud.draw(self)

        if self.state == "shop":
            self.shop_ui.draw(self)
        elif self.state == "paused":
            self.hud.draw_paused_overlay()
        elif self.state == "game_over":
            arcade.draw_rect_filled(arcade.XYWH(WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2,
                                                WINDOW_WIDTH, WINDOW_HEIGHT), (2, 4, 15, 225))
            self.game_over_ui.draw(self)

        if self.message_timer > 0 and self.message:
            arcade.draw_rect_filled(arcade.XYWH(WINDOW_WIDTH / 2, 28, 590, 34), (11, 23, 49, 235))
            arcade.draw_text(self.message, WINDOW_WIDTH / 2, 20, GOLD, 12,
                             anchor_x="center", bold=True)

    def _draw_menu_backdrop(self) -> None:
        # Subtle neon grid and sample characters make the menu feel alive.
        for x in range(0, WINDOW_WIDTH, 40):
            arcade.draw_line(x, 0, x, WINDOW_HEIGHT, (14, 23, 49), 1)
        for y in range(0, WINDOW_HEIGHT, 40):
            arcade.draw_line(0, y, WINDOW_WIDTH, y, (14, 23, 49), 1)
        for index, ghost_type in enumerate(("hunter", "ambusher", "flanker", "trickster")):
            x = 270 + index * 215
            arcade.draw_texture_rect(self.assets.get(f"ghosts/{ghost_type}"),
                                     arcade.XYWH(x, 90 + (index % 2) * 12, 42, 42), pixelated=True)
        arcade.draw_texture_rect(self.assets.player_texture("RIGHT", 0),
                                 arcade.XYWH(WINDOW_WIDTH / 2, 90, 42, 42), pixelated=True)

    def _draw_game_world(self) -> None:
        assert self.level is not None and self.player is not None and self.collectibles is not None
        # Maze: floor tile underneath every cell, wall texture on solid cells.
        floor_texture = self.assets.get("tiles/floor")
        wall_texture = self.assets.get("tiles/wall")
        for row in range(self.level.rows):
            for col in range(self.level.columns):
                cell = (col, row)
                x, y = self.level.cell_to_world(cell)
                arcade.draw_texture_rect(floor_texture, arcade.XYWH(x, y, TILE_SIZE, TILE_SIZE), pixelated=True)
                if not self.level.is_walkable(cell):
                    arcade.draw_texture_rect(wall_texture, arcade.XYWH(x, y, TILE_SIZE, TILE_SIZE), pixelated=True)

        for cell in self.collectibles.dots:
            x, y = self.level.cell_to_world(cell)
            arcade.draw_texture_rect(self.assets.get("collectibles/dot"), arcade.XYWH(x, y, 7, 7), pixelated=True)
        for cell in self.collectibles.coins:
            x, y = self.level.cell_to_world(cell)
            arcade.draw_texture_rect(self.assets.get("collectibles/coin"), arcade.XYWH(x, y, 17, 17), pixelated=True)
        for cell, buff_type in self.collectibles.powerups.items():
            x, y = self.level.cell_to_world(cell)
            arcade.draw_texture_rect(self.assets.get(f"powerups/{buff_type}"),
                                     arcade.XYWH(x, y, 19, 19), pixelated=True)

        # Ghosts use a shared scared texture while frozen or frightened.
        scared = self.ghost_manager.frightened_timer > 0 or self.ghost_manager.freeze_timer > 0
        flash = self.ghost_manager.frightened_timer < 1.8 and int(self.total_run_time * 8) % 2 == 0
        for ghost in self.ghost_manager.ghosts:
            x, y = ghost.world_position(self.level)
            frightened = scared and not flash
            texture = self.assets.ghost_texture(ghost.ghost_type, frightened=frightened)
            arcade.draw_texture_rect(texture, arcade.XYWH(x, y, 25, 25), pixelated=True)

        px, py = self.player.world_position(self.level)
        blinking = self.player.invulnerability_timer > 0 and int(self.total_run_time * 12) % 2 == 0
        if not blinking:
            frame = self.player.get_animation_frame()
            texture = self.assets.player_texture(self.player.direction, frame)
            arcade.draw_texture_rect(texture, arcade.XYWH(px, py, 26, 26), pixelated=True)
        if self.player.invulnerability_timer > 0:
            arcade.draw_circle_outline(px, py, 17, CYAN, 2)

        # Soft border around the maze area.
        arcade.draw_rect_outline(arcade.XYWH(MAP_ORIGIN_X + MAP_PIXEL_WIDTH / 2,
                                             MAP_ORIGIN_Y + MAP_PIXEL_HEIGHT / 2,
                                             MAP_PIXEL_WIDTH + 4, MAP_PIXEL_HEIGHT + 4),
                                 (45, 93, 164), 2)
