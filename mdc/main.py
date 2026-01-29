"""Main entry point for the Monster Dungeon Crawler game.

This module initializes pygame and creates the game window.
Currently serves as a verification that pygame is installed correctly.
"""

import sys

import pygame

from mdc.config import COLORS, DEBUG, DISPLAY


def main() -> None:
    """Initialize pygame and run the main game loop.

    This is a minimal implementation for Phase 0 verification.
    It will be expanded in Phase 1 with proper game loop architecture.
    """
    # Initialize pygame
    pygame.init()

    # Create the game window
    screen = pygame.display.set_mode((DISPLAY.WIDTH, DISPLAY.HEIGHT))
    pygame.display.set_caption(DISPLAY.TITLE)

    # Create a clock for controlling frame rate
    clock = pygame.time.Clock()

    # Font for debug display
    font = pygame.font.Font(None, 36)

    # Main game loop
    running = True
    while running:
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        # Clear the screen
        screen.fill(COLORS.UI_BG)

        # Draw a placeholder message
        title_text = font.render("Monster Dungeon Crawler", True, COLORS.UI_TEXT)
        subtitle_text = font.render("Phase 0: Setup Complete!", True, COLORS.GREEN)
        instruction_text = font.render("Press ESC to exit", True, COLORS.UI_TEXT)

        # Center the text
        title_rect = title_text.get_rect(center=(DISPLAY.WIDTH // 2, DISPLAY.HEIGHT // 2 - 40))
        subtitle_rect = subtitle_text.get_rect(center=(DISPLAY.WIDTH // 2, DISPLAY.HEIGHT // 2))
        instruction_rect = instruction_text.get_rect(center=(DISPLAY.WIDTH // 2, DISPLAY.HEIGHT // 2 + 40))

        screen.blit(title_text, title_rect)
        screen.blit(subtitle_text, subtitle_rect)
        screen.blit(instruction_text, instruction_rect)

        # Draw FPS if debug enabled
        if DEBUG.SHOW_FPS:
            fps = clock.get_fps()
            fps_text = font.render(f"FPS: {fps:.1f}", True, COLORS.WHITE)
            screen.blit(fps_text, (10, 10))

        # Update the display
        pygame.display.flip()

        # Control the frame rate
        clock.tick(DISPLAY.FPS)

    # Clean up
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
