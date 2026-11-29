"""Application entry point for PAC-MAN."""
import arcade

from game.game import PacmanGame


def main() -> None:
    PacmanGame()
    arcade.run()


if __name__ == "__main__":
    main()
