"""Party management scene for viewing and organizing monsters.

This scene allows players to:
- View detailed stats for all party monsters
- Reorder monsters by swapping positions
- See EXP progress and level information
"""

import logging

import pygame

from mdc.config import COLORS, DISPLAY

logger = logging.getLogger(__name__)


class PartyScene:
    """Scene for managing the player's monster party.

    Attributes:
        manager: The SceneManager
        screen: The pygame display surface
        game_scene: Reference to GameScene for party access
        selected_index: Currently selected monster index
        swap_mode: Whether we're in swap mode (selecting second monster)
        swap_first: Index of first monster to swap (when in swap mode)
    """

    def __init__(self, manager, screen: pygame.Surface, game_scene) -> None:
        """Initialize the party scene.

        Args:
            manager: The SceneManager
            screen: The pygame display surface
            game_scene: Reference to GameScene for party access
        """
        self.manager = manager
        self.screen = screen
        self.game_scene = game_scene

        # Selection state
        self.selected_index = 0
        self.swap_mode = False
        self.swap_first = None

        # Fonts
        self.title_font = pygame.font.Font(None, 72)
        self.normal_font = pygame.font.Font(None, 48)
        self.small_font = pygame.font.Font(None, 36)

    def on_enter(self) -> None:
        """Called when entering the scene."""
        logger.info("Entered party management scene")
        self.selected_index = 0
        self.swap_mode = False
        self.swap_first = None

    def on_exit(self) -> None:
        """Called when exiting the scene."""
        logger.info("Exited party management scene")

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Handle party scene events.

        Args:
            events: List of pygame events
        """
        for event in events:
            if event.type == pygame.QUIT:
                self.manager.quit()

            elif event.type == pygame.KEYDOWN:
                # Escape or P to close party menu
                if event.key in (pygame.K_ESCAPE, pygame.K_p):
                    if self.swap_mode:
                        # Cancel swap mode
                        self.swap_mode = False
                        self.swap_first = None
                    else:
                        # Close party menu
                        self.manager.pop()

                # Navigation
                elif event.key == pygame.K_UP:
                    self._move_selection(-1)
                elif event.key == pygame.K_DOWN:
                    self._move_selection(1)

                # Swap monsters
                elif event.key == pygame.K_s:
                    self._toggle_swap()

                # Confirm action
                elif event.key == pygame.K_RETURN:
                    self._confirm_action()

    def _move_selection(self, delta: int) -> None:
        """Move the selection cursor.

        Args:
            delta: Direction to move (-1 for up, 1 for down)
        """
        if not self.game_scene.party or self.game_scene.party.is_empty():
            return

        party_size = len(self.game_scene.party)
        self.selected_index = (self.selected_index + delta) % party_size

    def _toggle_swap(self) -> None:
        """Toggle swap mode for reordering monsters."""
        if not self.game_scene.party or self.game_scene.party.is_empty():
            return

        if not self.swap_mode:
            # Enter swap mode - select first monster
            self.swap_mode = True
            self.swap_first = self.selected_index
            logger.debug(f"Swap mode: selected first monster at index {self.swap_first}")
        else:
            # Already in swap mode - perform swap
            if self.swap_first != self.selected_index:
                success = self.game_scene.party.swap(self.swap_first, self.selected_index)
                if success:
                    logger.info(f"Swapped monsters at positions {self.swap_first} and {self.selected_index}")

            # Exit swap mode
            self.swap_mode = False
            self.swap_first = None

    def _confirm_action(self) -> None:
        """Confirm current action (currently just selects monster for swap)."""
        if self.swap_mode:
            # In swap mode, Enter confirms the swap
            self._toggle_swap()

    def update(self, dt: float) -> None:
        """Update party scene.

        Args:
            dt: Delta time in seconds
        """
        # Party scene is static, no updates needed
        pass

    def render(self) -> None:
        """Render the party scene."""
        # Dark semi-transparent background
        overlay = pygame.Surface((DISPLAY.WIDTH, DISPLAY.HEIGHT))
        overlay.set_alpha(220)
        overlay.fill((20, 20, 30))
        self.screen.blit(overlay, (0, 0))

        # Title
        self._render_title()

        # Party list
        self._render_party_list()

        # Instructions
        self._render_instructions()

    def _render_title(self) -> None:
        """Render the scene title."""
        title = self.title_font.render("Party", True, COLORS.UI_TEXT)
        title_rect = title.get_rect(center=(DISPLAY.WIDTH // 2, 60))
        self.screen.blit(title, title_rect)

    def _render_party_list(self) -> None:
        """Render the list of monsters in the party."""
        if not self.game_scene.party or self.game_scene.party.is_empty():
            # Empty party message
            empty_text = self.normal_font.render(
                "No monsters in party!",
                True,
                COLORS.UI_TEXT
            )
            empty_rect = empty_text.get_rect(center=(DISPLAY.WIDTH // 2, DISPLAY.HEIGHT // 2))
            self.screen.blit(empty_text, empty_rect)
            return

        # Render each monster
        start_y = 150
        spacing = 120

        for i, monster in enumerate(self.game_scene.party.monsters):
            y = start_y + i * spacing
            is_selected = (i == self.selected_index)
            is_swap_first = (self.swap_mode and i == self.swap_first)

            self._render_monster_entry(monster, y, is_selected, is_swap_first)

    def _render_monster_entry(
        self,
        monster,
        y: int,
        is_selected: bool,
        is_swap_first: bool
    ) -> None:
        """Render a single monster entry.

        Args:
            monster: The monster to render
            y: Y position to render at
            is_selected: Whether this monster is currently selected
            is_swap_first: Whether this is the first monster in a swap
        """
        x = 100

        # Selection highlight
        if is_selected or is_swap_first:
            highlight_color = COLORS.GREEN if is_swap_first else COLORS.UI_TEXT
            pygame.draw.rect(
                self.screen,
                highlight_color,
                (x - 10, y - 10, DISPLAY.WIDTH - 180, 100),
                3
            )

        # Monster name and level
        name_color = COLORS.GREEN if monster.is_alive else COLORS.RED
        name_text = self.normal_font.render(
            f"{monster.display_name} - Lv{monster.level}",
            True,
            name_color
        )
        self.screen.blit(name_text, (x, y))

        # HP bar
        hp_bar_y = y + 40
        self._render_hp_bar(monster, x, hp_bar_y)

        # Stats (ATK/DEF/SPD)
        stats_text = self.small_font.render(
            f"ATK:{monster.stats.atk} DEF:{monster.stats.defense} SPD:{monster.stats.spd}",
            True,
            COLORS.UI_TEXT
        )
        self.screen.blit(stats_text, (x, y + 70))

        # EXP progress
        if monster.level < monster.max_level:
            exp_text = self.small_font.render(
                f"EXP: {monster.exp}/{monster.exp_for_next_level()}",
                True,
                COLORS.UI_TEXT
            )
            self.screen.blit(exp_text, (x + 400, y + 70))

    def _render_hp_bar(self, monster, x: int, y: int) -> None:
        """Render HP bar for a monster.

        Args:
            monster: The monster
            x: X position
            y: Y position
        """
        bar_width = 300
        bar_height = 20

        # Background
        pygame.draw.rect(
            self.screen,
            (60, 60, 60),
            (x, y, bar_width, bar_height)
        )

        # Foreground (filled portion)
        hp_percent = monster.current_hp / monster.stats.max_hp
        fill_width = int(bar_width * hp_percent)

        # Color based on HP
        if hp_percent > 0.5:
            color = COLORS.GREEN
        elif hp_percent > 0.25:
            color = (255, 255, 0)  # Yellow
        else:
            color = COLORS.RED

        pygame.draw.rect(
            self.screen,
            color,
            (x, y, fill_width, bar_height)
        )

        # HP text
        hp_text = self.small_font.render(
            f"{monster.current_hp}/{monster.stats.max_hp}",
            True,
            COLORS.WHITE
        )
        self.screen.blit(hp_text, (x + 5, y))

    def _render_instructions(self) -> None:
        """Render control instructions at the bottom."""
        instructions_y = DISPLAY.HEIGHT - 100

        if self.swap_mode:
            instructions = [
                "SWAP MODE: Select second monster to swap",
                "↑/↓: Navigate | ENTER/S: Confirm Swap | ESC: Cancel"
            ]
        else:
            instructions = [
                "↑/↓: Navigate | S: Swap Positions | ESC/P: Close"
            ]

        for i, text in enumerate(instructions):
            rendered = self.small_font.render(text, True, COLORS.UI_TEXT)
            rect = rendered.get_rect(center=(DISPLAY.WIDTH // 2, instructions_y + i * 30))
            self.screen.blit(rendered, rect)
