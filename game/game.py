"""Main Arcade view: integrates core gameplay, enemies, economy and UI."""
from __future__ import annotations

import random

import arcade

from settings import (
    ASSETS_DIR, BACKGROUND, CYAN, DIFFICULTIES, GOLD, MAP_COLUMNS,
    MAP_ORIGIN_X, MAP_ORIGIN_Y, MAP_PIXEL_HEIGHT, MAP_PIXEL_WIDTH,
    MAP_ROWS, TILE_SIZE, WINDOW_HEIGHT, WINDOW_WIDTH,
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
from ui.menu import MenuView
from ui.shop import ShopUI
from game.audio import AudioManager


class GameView(arcade.View):
    """Full game view with SpriteList rendering and adaptive scaling."""

    def __init__(self, difficulty: str = "normal") -> None:
        super().__init__()
        self.background_color = BACKGROUND
        self.scale_factor = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0

        self.assets = AssetManager()
        self.audio = AudioManager()
        self.difficulty = difficulty if difficulty in DIFFICULTIES else "normal"
        self.hud = HUD()
        self.shop_ui = ShopUI()
        self.game_over_ui = GameOverUI()
        self.currency = CurrencyManager()
        self.upgrade_manager = UpgradeManager()
        self.save_manager = SaveManager(ASSETS_DIR.parent / "saves" / "profile.json")
        self.ghost_manager: GhostManager | None = None

        self.wall_sprites = arcade.SpriteList(use_spatial_hash=False)
        self.item_sprites = arcade.SpriteList(use_spatial_hash=False)

        self.state = "playing"
        self.level_number = 1
        self.run_seed = 0
        self.level: Level | None = None
        self.player: Player | None = None
        self.collectibles: CollectibleManager | None = None
        self.shop_offers = []
        self.message = ""
        self.message_timer = 0.0
        self.message_text = arcade.Text(
            "", WINDOW_WIDTH / 2, 20, GOLD, font_size=12, anchor_x="center", bold=True
        )
        self.magnet_tick = 0.0
        self.total_run_time = 0.0

    def on_show_view(self) -> None:
        self._update_layout(self.window.width, self.window.height)
        self.start_new_run(self.difficulty)

    def on_resize(self, width: int, height: int) -> None:
        super().on_resize(width, height)
        self._update_layout(width, height)

    def _update_layout(self, width: int, height: int) -> None:
        self.scale_factor = min(width / WINDOW_WIDTH, height / WINDOW_HEIGHT)
        self.offset_x = (width - WINDOW_WIDTH * self.scale_factor) / 2
        self.offset_y = (height - WINDOW_HEIGHT * self.scale_factor) / 2
        self._rebuild_world_sprites()

    def _sx(self, x: float) -> float:
        return self.offset_x + x * self.scale_factor

    def _sy(self, y: float) -> float:
        return self.offset_y + y * self.scale_factor

    @property
    def point_multiplier(self) -> float:
        return self.level.point_multiplier if self.level else 1.0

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
        self.audio.play_music("game_music", volume=0.25)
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
        if self.ghost_manager is None:
            self.ghost_manager = GhostManager(self.level, difficulty=self.difficulty, seed=self.level.seed)
        else:
            self.ghost_manager.set_level(self.level)
        self.magnet_tick = 0.0
        self._rebuild_world_sprites()

    def _rebuild_world_sprites(self) -> None:
        self.wall_sprites.clear()
        self.item_sprites.clear()
        if self.level is None or self.collectibles is None:
            return

        s = self.scale_factor
        tile_s = TILE_SIZE * s
        floor_tex = self.assets.get("tiles/floor")
        wall_tex = self.assets.get("tiles/wall")

        for row in range(self.level.rows):
            for col in range(self.level.columns):
                cell = (col, row)
                bx, by = self.level.cell_to_world(cell)
                x, y = self._sx(bx), self._sy(by)

                floor = arcade.Sprite(floor_tex)
                floor.position = (x, y)
                floor.width = tile_s
                floor.height = tile_s
                self.wall_sprites.append(floor)

                if not self.level.is_walkable(cell):
                    wall = arcade.Sprite(wall_tex)
                    wall.position = (x, y)
                    wall.width = tile_s
                    wall.height = tile_s
                    self.wall_sprites.append(wall)

        self._rebuild_item_sprites()

    def _rebuild_item_sprites(self) -> None:
        self.item_sprites.clear()
        if self.level is None or self.collectibles is None:
            return
        s = self.scale_factor

        for cell in self.collectibles.dots:
            bx, by = self.level.cell_to_world(cell)
            sp = arcade.Sprite(self.assets.get("collectibles/dot"))
            sp.position = (self._sx(bx), self._sy(by))
            sp.width, sp.height = 7 * s, 7 * s
            self.item_sprites.append(sp)

        for cell in self.collectibles.coins:
            bx, by = self.level.cell_to_world(cell)
            sp = arcade.Sprite(self.assets.get("collectibles/coin"))
            sp.position = (self._sx(bx), self._sy(by))
            sp.width, sp.height = 17 * s, 17 * s
            self.item_sprites.append(sp)

        for cell, buff_type in self.collectibles.powerups.items():
            bx, by = self.level.cell_to_world(cell)
            sp = arcade.Sprite(self.assets.get(f"powerups/{buff_type}"))
            sp.position = (self._sx(bx), self._sy(by))
            sp.width, sp.height = 19 * s, 19 * s
            self.item_sprites.append(sp)

    def _set_message(self, message: str, duration: float = 2.2) -> None:
        self.message = message
        self.message_timer = duration

    def _process_pickups(self, events) -> None:
        if self.player is None or self.ghost_manager is None or not events:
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
        self._rebuild_item_sprites()

    def _handle_entered_cell(self) -> None:
        if self.player is None or self.collectibles is None:
            return
        events = self.collectibles.collect_at(self.player.cell, self.point_multiplier)
        self._process_pickups(events)

    def _update_playing(self, delta_time: float) -> None:
        if self.player is None or self.level is None or self.collectibles is None or self.ghost_manager is None:
            return
        self.total_run_time += delta_time
        entered = self.player.update(delta_time, self.level)
        if entered is not None:
            self._handle_entered_cell()

        self.magnet_tick += delta_time
        if self.magnet_tick >= 0.28:
            self.magnet_tick = 0.0
            magnet_radius = self.player.magnet_radius
            if magnet_radius > 0:
                self._process_pickups(
                    self.collectibles.collect_with_magnet(self.player.cell, magnet_radius, self.point_multiplier, self.level)
                )

        self.ghost_manager.update(delta_time, self.level, self.player)
        collisions = self.ghost_manager.check_collisions(self.player)
        for event in collisions:
            if event in ("ghost_eaten", "boss_hit"):
                reward = round(60 * self.point_multiplier * self.player.stats["points_multiplier"])
                self.currency.add_points(reward)
                self._set_message(f"Призрак повержен: +{reward} очков")
            elif event == "damage":
                self.audio.play("damage", 0.4)
                if self.player.lives <= 0:
                    self._finish_run()
                else:
                    self._set_message("Осторожно! Ты потерял жизнь", 1.8)

        self.message_timer = max(0.0, self.message_timer - delta_time)
        if self.collectibles.remaining_objectives <= 0 and self.state == "playing":
            self._enter_shop()

    def _enter_shop(self) -> None:
        self.state = "shop"
        self.audio.play_music("shop_music", volume=0.25)
        self.shop_offers = self.upgrade_manager.get_shop_offers(self.level_number)

        self._set_message(f"Уровень {self.level_number} пройден!")

    def _finish_run(self) -> None:
        self.save_manager.record_run(self.currency.net_score, self.level_number)
        self.state = "game_over"
        self.audio.play_music("gameover_music", volume=0.25)

    def _start_next_level(self) -> None:
        self.level_number += 1
        self._load_level()
        self.state = "playing"
        self.audio.play_music("game_music", volume=0.25)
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
        if self.state == "game_over":
            if symbol == arcade.key.R:
                self.start_new_run(self.difficulty)
            elif symbol in (arcade.key.ENTER, arcade.key.ESCAPE):
                self.audio.stop_music()
                self.window.show_view(MenuView())
            return

        if self.state == "shop":
            if arcade.key.KEY_1 <= symbol <= arcade.key.KEY_7:
                self._buy_upgrade(symbol - arcade.key.KEY_1)
            elif symbol in (arcade.key.ENTER, arcade.key.SPACE, arcade.key.ESCAPE):
                self._start_next_level()
            return

        if self.state == "paused":
            if symbol == arcade.key.SPACE:
                self.state = "playing"
            elif symbol == arcade.key.ESCAPE:
                self.audio.stop_music()
                self.window.show_view(MenuView())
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
            elif symbol in (arcade.key.SPACE, arcade.key.ESCAPE):
                self.state = "paused"
            elif symbol == arcade.key.E and self.player and self.ghost_manager and self.player.use_freeze_bomb():
                self.ghost_manager.freeze_all(self.player.stats["power_duration"] * 0.65)
                self._set_message("КРИОЗАРЯД АКТИВИРОВАН")

    def on_draw(self) -> None:
        self.clear()
        if self.level is not None and self.player is not None and self.collectibles is not None:
            self._draw_game_world()
            self.hud.draw(self)

        if self.state == "shop":
            self.shop_ui.draw(self)
        elif self.state == "paused":
            self.hud.draw_paused_overlay(self)
        elif self.state == "game_over":
            arcade.draw_rect_filled(
                arcade.XYWH(self.window.width / 2, self.window.height / 2, self.window.width, self.window.height),
                (2, 4, 15, 225),
            )
            self.game_over_ui.draw(self)

        if self.message_timer > 0 and self.message:
            s = self.scale_factor
            arcade.draw_rect_filled(arcade.XYWH(self._sx(WINDOW_WIDTH / 2), self._sy(28), 590 * s, 34 * s), (11, 23, 49, 235))
            self.message_text.text = self.message
            self.message_text.x = self._sx(WINDOW_WIDTH / 2)
            self.message_text.y = self._sy(20)
            self.message_text.font_size = max(8, int(12 * s))
            self.message_text.draw()

    def _draw_game_world(self) -> None:
        assert self.level is not None and self.player is not None and self.ghost_manager is not None
        s = self.scale_factor

        self.wall_sprites.draw(filter=arcade.gl.NEAREST)
        self.item_sprites.draw(filter=arcade.gl.NEAREST)

        for ghost in self.ghost_manager.ghosts:
            if ghost.is_eaten:
                continue
            bx, by = ghost.world_position(self.level)
            scared = ghost.frightened or ghost.frozen
            flash = ghost.frightened_timer < 1.8 and int(self.total_run_time * 8) % 2 == 0
            frightened = scared and not flash
            frame = int(ghost.animation_timer * 8) % 2
            texture = self.assets.ghost_texture(ghost.ghost_type, frightened=frightened, frame=frame)
            arcade.draw_texture_rect(texture, arcade.XYWH(self._sx(bx), self._sy(by), 25 * s, 25 * s), pixelated=True)

        pbx, pby = self.player.world_position(self.level)
        px, py = self._sx(pbx), self._sy(pby)
        blinking = self.player.invulnerability_timer > 0 and int(self.total_run_time * 12) % 2 == 0
        if not blinking:
            frame = self.player.get_animation_frame()
            texture = self.assets.player_texture(self.player.direction, frame)
            arcade.draw_texture_rect(texture, arcade.XYWH(px, py, 26 * s, 26 * s), pixelated=True)
        if self.player.invulnerability_timer > 0:
            arcade.draw_circle_outline(px, py, 17 * s, CYAN, max(1, 2 * s))

        arcade.draw_rect_outline(
            arcade.XYWH(
                self._sx(MAP_ORIGIN_X + MAP_PIXEL_WIDTH / 2),
                self._sy(MAP_ORIGIN_Y + MAP_PIXEL_HEIGHT / 2),
                (MAP_PIXEL_WIDTH + 4) * s,
                (MAP_PIXEL_HEIGHT + 4) * s,
            ),
            (45, 93, 164),
            max(1, 2 * s),
        )
