from Shop.Shop_munu import *
import arcade

WIDTH = 1280
HEIGHT = 720
TITLE = "Testic"

if __name__ == "__main__":
    window = arcade.Window(WIDTH, HEIGHT, TITLE)
    window.show_view(MenuView())
    arcade.run()

