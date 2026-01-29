"""Main menu scene.

The entry point of the game. Provides options to:
- Start a new game
- Continue (load save)
- Settings
- Quit

Uses pygame-menu for easy menu creation.
"""

import pygame
import pygame_menu

from mdc.config import COLORS, DISPLAY
from mdc.scenes.base import Scene


class MenuScene(Scene):
    """The main menu scene.

    Displays the game title and menu options using pygame-menu.

    Attributes:
        menu: The pygame_menu Menu object
    """

    def __init__(self, manager, screen: pygame.Surface) -> None:
        """Initialize the menu scene.

        Args:
            manager: The SceneManager
            screen: The pygame display surface
        """
        super().__init__(manager, screen)

        # Create the menu
        self.menu = self._create_menu()

    def _create_menu(self) -> pygame_menu.Menu:
        """Create and configure the pygame-menu.

        Returns:
            The configured menu
        """
        # Create menu theme
        theme = pygame_menu.themes.THEME_DARK.copy()
        theme.title_background_color = COLORS.UI_ACCENT
        theme.title_font_color = COLORS.WHITE
        theme.widget_font_color = COLORS.UI_TEXT
        theme.selection_color = COLORS.PLAYER

        # Create the menu
        menu = pygame_menu.Menu(
            title="Monster Dungeon Crawler",
            width=DISPLAY.WIDTH * 0.6,
            height=DISPLAY.HEIGHT * 0.7,
            theme=theme,
        )

        # Add menu items
        menu.add.button("Start Game", self._start_game)
        menu.add.button("Continue", self._continue_game)
        menu.add.button("Settings", self._open_settings)
        menu.add.button("Quit", self._quit_game)

        return menu

    def _start_game(self) -> None:
        """Start a new game."""
        # Import here to avoid circular imports
        from mdc.scenes.game import GameScene

        # Replace menu with game scene
        self.manager.replace(GameScene(self.manager, self.screen))

    def _continue_game(self) -> None:
        """Continue from save (Phase 6: save/load system)."""
        # For now, just start a new game
        # TODO: Implement save/load in Phase 6
        self._start_game()

    def _open_settings(self) -> None:
        """Open settings menu (Phase 8: UI/UX polish)."""
        # TODO: Implement settings menu in Phase 8
        pass

    def _quit_game(self) -> None:
        """Quit the game."""
        self.manager.quit()

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Handle menu events.

        Args:
            events: List of pygame events
        """
        # pygame-menu handles its own events
        if self.menu.is_enabled():
            self.menu.update(events)

        # Also check for window close
        for event in events:
            if event.type == pygame.QUIT:
                self.manager.quit()

    def update(self, dt: float) -> None:
        """Update menu logic.

        Args:
            dt: Delta time in seconds
        """
        # Menu doesn't need delta time updates
        pass

    def render(self) -> None:
        """Render the menu."""
        # Clear screen with background color
        self.screen.fill(COLORS.UI_BG)

        # Draw the menu
        self.menu.draw(self.screen)
