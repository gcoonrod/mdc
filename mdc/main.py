"""Main entry point for the Monster Dungeon Crawler game.

This module initializes pygame, creates the SceneManager, and runs
the main game loop with scene-based state management.
"""

import logging
import sys

import pygame

from mdc.config import DISPLAY
from mdc.scenes import MenuScene, SceneManager

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mdc_debug.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def main() -> None:
    """Initialize pygame and run the game with scene management.

    The game uses a scene-based architecture where different game states
    (menu, gameplay, pause, combat) are handled by separate Scene classes.
    The SceneManager handles transitions between scenes using a stack.
    """
    # Initialize pygame
    pygame.init()

    # Create the display
    screen = pygame.display.set_mode((DISPLAY.WIDTH, DISPLAY.HEIGHT))
    pygame.display.set_caption(DISPLAY.TITLE)

    # Create the scene manager
    manager = SceneManager(screen)

    # Start with the main menu
    initial_scene = MenuScene(manager, screen)
    manager.push(initial_scene)

    # Process the initial scene transition before entering loop
    manager._process_transitions()

    # Game loop
    clock = pygame.time.Clock()

    while manager.running and manager.active_scene:
        # Get delta time
        dt = clock.tick(DISPLAY.FPS) / 1000.0

        # Get all events
        events = pygame.event.get()

        # Pass events to the active scene
        manager.handle_events(events)

        # Update the active scene
        manager.update(dt)

        # Render scene(s)
        # For pause menu to show game underneath, render with underlay
        if len(manager.scenes) > 1:
            manager.render_with_underlay(2)
        else:
            manager.render()

        # Flip the display
        pygame.display.flip()

    # Clean up
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
