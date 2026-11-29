import arcade

from settings import WINDOW_HEIGHT, WINDOW_TITLE, WINDOW_WIDTH
from ui.menu import MenuView

def main() -> None:
    window = arcade.Window(
        WINDOW_WIDTH,
        WINDOW_HEIGHT,
        WINDOW_TITLE,
        update_rate=1 / 60,
        draw_rate=1 / 60,
        vsync=True,
        resizable=True
    )
    window.show_view(MenuView())
    arcade.run()


if __name__ == "__main__":
    main()
