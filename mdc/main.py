"""Main entry point for the Monster Dungeon Crawler game.

This module provides the entry point that initializes and runs the game.
The actual game logic is encapsulated in the Game class.
"""

import sys

from mdc.core.game import Game


def main() -> None:
    """Initialize and run the game.

    Creates a Game instance and starts the main loop.
    The Game class handles all initialization and cleanup.
    """
    game = Game()
    game.run()

    # Explicitly exit to ensure clean shutdown
    sys.exit(0)


if __name__ == "__main__":
    main()
