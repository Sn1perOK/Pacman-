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

        self.on_click = on_click  # Функция, которая вызовется после нажатия
        self.rel_x = rel_x        # Позиция X в долях от ширины окна (0.5 = центр)
        self.rel_y = rel_y        # Позиция Y в долях от высоты окна (0.5 = центр)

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

        # Ставит кнопку в нужную точку экрана
        self.center_x = width * self.rel_x
        self.center_y = height * self.rel_y

    def update_animation(self, delta_time: float):
        factor = min(1.0, 15.0 * delta_time)
        self.current_scale += (self.target_scale - self.current_scale) * factor
        self.scale = self.current_scale

    def check_hover(self, x: float, y: float):
        if self.is_clicked:
            return
        if self.collides_with_point((x, y)):
            self.is_hovered = True
            self.texture = self.tex_hover
            self.target_scale = self.normal_scale * 1.1
        else:
            self.is_hovered = False
            self.texture = self.tex_normal
            self.target_scale = self.normal_scale

    def check_press(self, x: float, y: float) -> bool:
        if not self.is_clicked and self.collides_with_point((x, y)):
            self.is_clicked = True
            self.texture = self.tex_pressed
            self.target_scale = self.normal_scale * 0.95

            # Через 0.15 сек возвращаем кнопке обычный вид
            arcade.schedule_once(self._reset_visuals,0.15)
            # Через 0.3 сек запускаем основное действие
            arcade.schedule_once(self.on_click, 0.3)
            return True
        return False

    def _reset_visuals(self, delta_time: float):
        """Возвращает исходную картинку и размер, но оставляет кнопку заблокированной."""
        self.texture = self.tex_normal
        self.target_scale = self.normal_scale



class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = arcade.color.DARK_SLATE_BLUE

        # Создание кнопок
        self.buttons = arcade.SpriteList()
        self.buttons.extend([
            AnimatedButton(
                "../sprites/play_1.png", "../sprites/play_2.png", "../sprites/play_3.png",
                on_click=self.go_to_game, rel_x=0.5, rel_y=0.6
            ),
            AnimatedButton(
                "../sprites/settings_1.png","../sprites/settings_2.png","../sprites/settings_3.png",
                on_click=self.open_settings, rel_x=0.5, rel_y=0.45
            ),
            AnimatedButton(
                "../sprites/exit_1.png", "../sprites/exit_2.png", "../sprites/exit_3.png",
                on_click=self.exit_game, rel_x=0.5, rel_y=0.3
            )
        ])

        # Выставляет позицию и масштаб при запуске
        self.update_layout(self.window.width, self.window.height)

    def update_layout(self, width: int, height: int):
        for btn in self.buttons:
            btn.update_layout(width, height)

    def on_update(self, delta_time: float):
        for btn in self.buttons:
            btn.update_animation(delta_time)

    def on_resize(self, width: int, height: int):
        self.update_layout(width, height)

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        for btn in self.buttons:
            btn.check_hover(x, y)

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        if button == arcade.MOUSE_BUTTON_LEFT:
            for btn in self.buttons:
                if btn.check_press(x, y):
                    break  # Останавливаемся, чтобы не нажать две кнопки сразу

    def go_to_game(self, delta_time: float):
        self.window.show_view(GameView())

    def open_settings(self, delta_time: float):
        print("Открыли настройки!")

    def exit_game(self, delta_time: float):
        arcade.exit()

    def on_draw(self):
        self.clear()
        self.buttons.draw(filter=arcade.gl.NEAREST)


class GameView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = arcade.color.PASTEL_VIOLET

        self.all_sprites = arcade.SpriteList()
        self.sprite = arcade.Sprite("../sprites/Screenshot_17.png")
        self.sprite.center_x = 270
        self.sprite.center_y = 200
        self.all_sprites.append(self.sprite)

    def on_draw(self):
        self.clear()
        self.all_sprites.draw(filter=arcade.gl.NEAREST)