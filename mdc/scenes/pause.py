"""Pause menu scene.

Overlays the game when paused. Shows the game dimmed underneath
with a pause menu on top.
"""

import pygame
import pygame_menu

from mdc.config import COLORS, DISPLAY
from mdc.scenes.base import Scene


class PauseScene(Scene):
    """The pause menu scene.

    Overlays the game with a semi-transparent background and menu.

    Attributes:
        menu: The pygame_menu Menu object
        overlay: Semi-transparent surface for dimming effect
    """

    def __init__(self, manager, screen: pygame.Surface) -> None:
        """Initialize the pause scene.

        Args:
            manager: The SceneManager
            screen: The pygame display surface
        """
        super().__init__(manager, screen)

        # Create semi-transparent overlay
        self.overlay = pygame.Surface((DISPLAY.WIDTH, DISPLAY.HEIGHT))
        self.overlay.set_alpha(128)  # 50% transparent
        self.overlay.fill((0, 0, 0))  # Black

        # Create the menu
        self.menu = self._create_menu()

    def _create_menu(self) -> pygame_menu.Menu:
        """Create and configure the pygame-menu.

        Returns:
            The configured menu
        """
        # Create menu theme
        theme = pygame_menu.themes.THEME_DARK.copy()
        theme.background_color = (0, 0, 0, 0)  # Transparent background
        theme.title_background_color = COLORS.UI_ACCENT
        theme.title_font_color = COLORS.WHITE
        theme.widget_font_color = COLORS.UI_TEXT
        theme.selection_color = COLORS.PLAYER

        # Create the menu
        menu = pygame_menu.Menu(
            title="Paused",
            width=DISPLAY.WIDTH * 0.4,
            height=DISPLAY.HEIGHT * 0.5,
            theme=theme,
        )

        # Add menu items
        menu.add.button("Resume", self._resume_game)
        menu.add.button("Settings", self._open_settings)
        menu.add.button("Return to Menu", self._return_to_menu)
        menu.add.button("Quit", self._quit_game)

        return menu

    def _resume_game(self) -> None:
        """Resume the game."""
        # Pop this pause scene, returning to game
        self.manager.pop()

    def _open_settings(self) -> None:
        """Open settings menu (Phase 8: UI/UX polish)."""
        # TODO: Implement settings menu in Phase 8
        pass

    def _return_to_menu(self) -> None:
        """Return to main menu (abandoning current game)."""
        # Import here to avoid circular imports
        from mdc.scenes.menu import MenuScene

        # Pop pause scene and game scene, then push menu
        # This requires popping twice, then replacing with menu
        self.manager.pop()  # Pop pause
        self.manager.replace(MenuScene(self.manager, self.screen))  # Replace game with menu

    def _quit_game(self) -> None:
        """Quit the game."""
        self.manager.quit()

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Handle pause menu events.

        Args:
            events: List of pygame events
        """
        # pygame-menu handles its own events
        if self.menu.is_enabled():
            self.menu.update(events)

        # Check for escape to resume
        for event in events:
            if event.type == pygame.QUIT:
                self.manager.quit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self._resume_game()

    def update(self, dt: float) -> None:
        """Update pause menu logic.

        Args:
            dt: Delta time in seconds
        """
        # Menu doesn't need delta time updates
        pass

    def render(self) -> None:
        """Render the pause menu over the game."""
        # Note: The SceneManager should render the game scene first
        # We just add the overlay and menu on top

        # Draw semi-transparent overlay
        self.screen.blit(self.overlay, (0, 0))

        # Draw the menu
        self.menu.draw(self.screen)
