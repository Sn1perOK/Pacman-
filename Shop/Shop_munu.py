import arcade


BASE_WIDTH = 1280
BASE_HEIGHT = 720
BASE_SCALE = 4.0

class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = arcade.color.DARK_SLATE_BLUE

        # Три состояния кнопки
        self.tex_normal = arcade.load_texture("../sprites/Shop_1.png")
        self.tex_hover = arcade.load_texture("../sprites/Shop_2.png")
        self.tex_pressed = arcade.load_texture("../sprites/Shop_3.png")

        # Создание кнопки
        self.ui_sprites = arcade.SpriteList()
        self.button = arcade.Sprite(self.tex_normal)
        self.ui_sprites.append(self.button)

        self.is_hovered = False  # Наведена ли сейчас мышь
        self.normal_scale = BASE_SCALE  # Обычный размер кнопки
        self.current_scale = BASE_SCALE  # Размер прямо в этот кадр
        self.target_scale = BASE_SCALE  # Размер, к которому кнопка плавно идёт

        self.is_clicked = False  # Защита от повторного нажатия

        # Выставляет позицию и масштаб при запуске
        self.update_layout(self.window.width, self.window.height)

    def update_layout(self, width, height):
        scale_factor = min(width / BASE_WIDTH, height / BASE_HEIGHT)

        # Плавное увеличение кнопки
        self.normal_scale = BASE_SCALE * scale_factor
        self.target_scale = self.normal_scale * (1.1 if self.is_hovered and not self.is_clicked else 1.0)
        self.current_scale = self.target_scale
        self.button.scale = self.current_scale

        # Расположение кнопки
        self.button.center_x = width / 2
        self.button.center_y = height / 2

    def on_update(self, delta_time: float):
        speed = 15.0  # Скорость анимации
        factor = min(1.0, speed * delta_time)

        # Формула плавного приближения
        self.current_scale += (self.target_scale - self.current_scale) * factor
        self.button.scale = self.current_scale

    # Изменение размера окна
    def on_resize(self, width, height):
        self.update_layout(width,height)

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        # Если кнопку уже нажали, не меняем её картинку при движении мыши
        if self.is_clicked:
            return

        if self.button.collides_with_point((x, y)):
            self.is_hovered = True
            self.button.texture = self.tex_hover
            self.target_scale = self.normal_scale * 1.1
        else:
            self.is_hovered = False
            self.button.texture = self.tex_normal
            self.target_scale = self.normal_scale

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        if button == arcade.MOUSE_BUTTON_LEFT and not self.is_clicked:
            if self.button.collides_with_point((x, y)):
                self.is_clicked = True
                self.button.texture = self.tex_pressed  # Ставим картинку нажатия
                arcade.schedule_once(self.go_to_game, 0.3)

    def go_to_game(self, delta_time):
        self.window.show_view(GameView())

    def on_draw(self):
        self.clear()
        self.ui_sprites.draw(filter=arcade.gl.NEAREST)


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