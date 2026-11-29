import arcade

BASE_WIDTH = 1280
BASE_HEIGHT = 720
BASE_SCALE = 4.0


class AnimatedButton(arcade.Sprite):
    """Универсальная кнопка-спрайт с плавной анимацией и адаптивным размером."""

    def __init__(self, tex_normal: str, tex_hover: str, tex_pressed: str, on_click, rel_x: float, rel_y: float):
        self.tex_normal = arcade.load_texture(tex_normal)
        self.tex_hover = arcade.load_texture(tex_hover)
        self.tex_pressed = arcade.load_texture(tex_pressed)
        super().__init__(self.tex_normal)

        self.on_click = on_click
        self.rel_x = rel_x
        self.rel_y = rel_y

        self.is_hovered = False
        self.is_clicked = False
        self.normal_scale = BASE_SCALE
        self.current_scale = BASE_SCALE
        self.target_scale = BASE_SCALE

    def update_layout(self, width: int, height: int):
        scale_factor = min(width / BASE_WIDTH, height / BASE_HEIGHT)
        self.normal_scale = BASE_SCALE * scale_factor
        self.target_scale = self.normal_scale * (1.1 if self.is_hovered and not self.is_clicked else 1.0)
        self.current_scale = self.target_scale
        self.scale = self.current_scale

        self.center_x = width * self.rel_x
        self.center_y = height * self.rel_y

    def update_animation(self, delta_time: float):
        factor = min(1.0, 15.0 * delta_time)
        self.current_scale += (self.target_scale - self.current_scale) * factor
        self.scale = self.current_scale

    def check_hover(self, x: float, y: float):
        self.is_hovered = self.collides_with_point((x, y))
        if self.is_clicked:
            return
        if self.is_hovered:
            self.texture = self.tex_hover
            self.target_scale = self.normal_scale * 1.1
        else:
            self.texture = self.tex_normal
            self.target_scale = self.normal_scale

    def check_press(self, x: float, y: float) -> bool:
        if not self.is_clicked and self.collides_with_point((x, y)):
            self.is_clicked = True
            self.texture = self.tex_pressed
            self.target_scale = self.normal_scale * 0.95

            arcade.schedule_once(self._reset_visuals, 0.15)
            arcade.schedule_once(self._trigger_click, 0.3)
            return True
        return False

    def _reset_visuals(self, delta_time: float):
        self.texture = self.tex_normal
        self.target_scale = self.normal_scale

    def _trigger_click(self, delta_time: float):
        self.is_clicked = False
        self.on_click(delta_time)


class SettingsPanel:
    """Выезжающее сверху окно настроек."""

    def __init__(self):
        self.is_open = False
        self.current_rel_y = 1.5
        self.target_rel_y = 1.5

        self.window_width = BASE_WIDTH
        self.window_height = BASE_HEIGHT
        self.scale_factor = 1.0

        self.panel_base_width = 600
        self.panel_base_height = 420

        self.title_text = arcade.Text(
            "НАСТРОЙКИ",
            self.window_width * 0.5,
            self.window_height * self.current_rel_y,
            arcade.color.WHITE,
            font_size=32,
            anchor_x="center",
            anchor_y="center",
        )

        self.buttons = arcade.SpriteList()
        self.close_btn = AnimatedButton(
            "sprites/exit_1.png", "sprites/exit_2.png", "sprites/exit_3.png",
            on_click=self.close, rel_x=0.5, rel_y=-0.18
        )
        self.buttons.append(self.close_btn)

    def open(self):
        self.is_open = True
        self.target_rel_y = 0.5

    def close(self, delta_time: float = 0.0):
        self.is_open = False
        self.target_rel_y = 1.5

    def update_layout(self, width: int, height: int):
        self.window_width = width
        self.window_height = height
        self.scale_factor = min(width / BASE_WIDTH, height / BASE_HEIGHT)

        self.title_text.font_size = max(1, int(32 * self.scale_factor))

        for btn in self.buttons:
            btn.update_layout(width, height)
        self._sync_positions()

    def _sync_positions(self):
        panel_cx = self.window_width * 0.5
        panel_cy = self.window_height * self.current_rel_y
        panel_h = self.panel_base_height * self.scale_factor

        self.title_text.x = panel_cx
        self.title_text.y = panel_cy + panel_h * 0.32

        for btn in self.buttons:
            btn.center_x = self.window_width * btn.rel_x
            btn.center_y = panel_cy + (self.window_height * btn.rel_y)

    def update(self, delta_time: float):
        factor = min(1.0, 10.0 * delta_time)
        self.current_rel_y += (self.target_rel_y - self.current_rel_y) * factor
        self._sync_positions()

        for btn in self.buttons:
            btn.update_animation(delta_time)

    def on_mouse_motion(self, x: float, y: float):
        if not self.is_open:
            return
        for btn in self.buttons:
            btn.check_hover(x, y)

    def on_mouse_press(self, x: float, y: float) -> bool:
        if not self.is_open:
            return False
        for btn in self.buttons:
            if btn.check_press(x, y):
                return True
        return True

    def draw(self):
        if not self.is_open and self.current_rel_y >= 1.48:
            return

        progress = max(0.0, min(1.0, (1.5 - self.current_rel_y)))
        alpha = int(160 * progress)
        arcade.draw_lbwh_rectangle_filled(
            0, 0, self.window_width, self.window_height, (0, 0, 0, alpha)
        )

        panel_w = self.panel_base_width * self.scale_factor
        panel_h = self.panel_base_height * self.scale_factor
        panel_cx = self.window_width * 0.5
        panel_cy = self.window_height * self.current_rel_y

        arcade.draw_rect_filled(
            arcade.XYWH(panel_cx, panel_cy, panel_w, panel_h),
            arcade.color.DARK_BLUE_GRAY
        )
        arcade.draw_rect_outline(
            arcade.XYWH(panel_cx, panel_cy, panel_w, panel_h),
            arcade.color.WHITE,
            border_width=max(2, int(4 * self.scale_factor))
        )

        self.title_text.draw()
        self.buttons.draw(filter=arcade.gl.NEAREST)


class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = arcade.color.DARK_SLATE_BLUE

        self.title_sprites = arcade.SpriteList()
        self.title_sprite = arcade.Sprite("sprites/title.png")
        self.title_base_scale = 3.8
        self.title_sprites.append(self.title_sprite)

        self.buttons = arcade.SpriteList()
        self.buttons.extend([
            AnimatedButton(
                "sprites/play_1.png", "sprites/play_2.png", "sprites/play_3.png",
                on_click=self.go_to_game, rel_x=0.5, rel_y=0.6
            ),
            AnimatedButton(
                "sprites/settings_1.png", "sprites/settings_2.png", "sprites/settings_3.png",
                on_click=self.open_settings, rel_x=0.5, rel_y=0.45
            ),
            AnimatedButton(
                "sprites/exit_1.png", "sprites/exit_2.png", "sprites/exit_3.png",
                on_click=self.exit_game, rel_x=0.5, rel_y=0.3
            )
        ])

        self.settings_panel = SettingsPanel()
        self.update_layout(self.window.width, self.window.height)

    def update_layout(self, width: int, height: int):
        scale_factor = min(width / BASE_WIDTH, height / BASE_HEIGHT)
        self.title_sprite.scale = self.title_base_scale * scale_factor
        self.title_sprite.center_x = width * 0.5
        self.title_sprite.center_y = height * 0.82

        for btn in self.buttons:
            btn.update_layout(width, height)
        self.settings_panel.update_layout(width, height)

    def on_update(self, delta_time: float):
        for btn in self.buttons:
            btn.update_animation(delta_time)
        self.settings_panel.update(delta_time)

    def on_resize(self, width: int, height: int):
        self.update_layout(width, height)

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        if self.settings_panel.is_open:
            self.settings_panel.on_mouse_motion(x, y)
            return

        for btn in self.buttons:
            btn.check_hover(x, y)

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        if button == arcade.MOUSE_BUTTON_LEFT:
            if self.settings_panel.on_mouse_press(x, y):
                return

            for btn in self.buttons:
                if btn.check_press(x, y):
                    break

    def go_to_game(self, delta_time: float):
        from game.game import GameView
        self.window.show_view(GameView())

    def open_settings(self, delta_time: float):
        self.settings_panel.open()

    def exit_game(self, delta_time: float):
        arcade.exit()

    def on_draw(self):
        self.clear()
        self.title_sprites.draw(filter=arcade.gl.NEAREST)
        self.buttons.draw(filter=arcade.gl.NEAREST)
        self.settings_panel.draw()