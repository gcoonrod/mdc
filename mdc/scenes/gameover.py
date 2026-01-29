"""Game Over scene - death screen with monster selection.

When the player dies, they can select one monster from their party
to keep for the next run (roguelite persistence). Other progress
like player level may also persist based on game design.
"""

import logging

import pygame

from mdc.config import COLORS, DISPLAY

logger = logging.getLogger(__name__)


class GameOverScene:
    """Scene shown when player dies.

    Allows selecting one monster to keep for next run,
    implementing roguelite meta-progression.

    Attributes:
        manager: The SceneManager
        screen: The pygame display surface
        game_scene: Reference to GameScene for party access
        selected_index: Currently selected monster index
        party: Copy of player's party at death
    """

    def __init__(self, manager, screen: pygame.Surface, game_scene) -> None:
        """Initialize the game over scene.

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

        # Copy party (in case it gets modified)
        self.party = game_scene.party if game_scene else None

        # Fonts
        self.title_font = pygame.font.Font(None, 96)
        self.normal_font = pygame.font.Font(None, 48)
        self.small_font = pygame.font.Font(None, 36)

        logger.info("Game Over scene initialized")

    def on_enter(self) -> None:
        """Called when entering the scene."""
        logger.info("=== GAME OVER ===")
        if self.party:
            logger.info(f"Party at death: {len(self.party)} monsters")
            logger.info(
                f"Monsters: {[(m.display_name, m.id) for m in self.party.monsters]}"
            )

    def on_exit(self) -> None:
        """Called when exiting the scene."""
        logger.info("Exited game over scene")

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Handle game over scene events.

        Args:
            events: List of pygame events
        """
        for event in events:
            if event.type == pygame.QUIT:
                self.manager.quit()

            elif event.type == pygame.KEYDOWN:
                # Navigation
                if event.key == pygame.K_UP:
                    self._move_selection(-1)
                elif event.key == pygame.K_DOWN:
                    self._move_selection(1)

                # Confirm selection
                elif event.key == pygame.K_RETURN:
                    self._confirm_selection()

                # Skip (keep no monsters - hardcore mode)
                elif event.key == pygame.K_ESCAPE:
                    self._skip_selection()

    def _move_selection(self, delta: int) -> None:
        """Move the selection cursor.

        Args:
            delta: Direction to move (-1 for up, 1 for down)
        """
        if not self.party or self.party.is_empty():
            return

        party_size = len(self.party)
        self.selected_index = (self.selected_index + delta) % party_size

    def _confirm_selection(self) -> None:
        """Confirm monster selection and prepare for new run."""
        if not self.party or self.party.is_empty():
            logger.warning("No monsters to keep!")
            self._start_new_run(None)
            return

        # Get selected monster
        selected_monster = self.party.get(self.selected_index)

        if selected_monster:
            logger.info(
                f"Player chose to keep: {selected_monster.display_name} (ID: {selected_monster.id})"
            )
            self._start_new_run(selected_monster)
        else:
            logger.error(f"Invalid selection index: {self.selected_index}")
            self._start_new_run(None)

    def _skip_selection(self) -> None:
        """Skip monster selection (hardcore mode - keep nothing)."""
        logger.info("Player chose to keep no monsters (hardcore mode)")
        self._start_new_run(None)

    def _start_new_run(self, kept_monster) -> None:
        """Start a new run with meta-progression.

        Args:
            kept_monster: Monster to keep (or None for hardcore)
        """
        from mdc.systems.save_system import SaveSystem
        from mdc.systems.party import Party
        from mdc.utils.monster_loader import MonsterDatabase

        # Save meta-progression
        save_system = SaveSystem()

        # Create meta-progression party (just the kept monster)
        meta_party = Party(max_size=4)
        if kept_monster:
            # Fully heal the kept monster for new run
            kept_monster.current_hp = kept_monster.stats.max_hp
            meta_party.add(kept_monster)

        # Save with incremented run counter
        # TODO: Track runs_completed properly (need to load previous save)
        save_system.save_game(
            meta_party,
            player_level=1,  # Reset player level (or keep based on design)
            current_floor=1,  # Reset floor
            runs_completed=1,  # Increment this
        )

        logger.info("Meta-progression saved. Returning to menu.")

        # Return to main menu
        from mdc.scenes.menu import MenuScene

        # Clear scene stack and return to menu
        self.manager.scenes.clear()
        self.manager.push(MenuScene(self.manager, self.screen))

    def update(self, dt: float) -> None:
        """Update game over scene.

        Args:
            dt: Delta time in seconds
        """
        # Static scene, no updates needed
        pass

    def render(self) -> None:
        """Render the game over scene."""
        # Dark red background
        self.screen.fill((40, 20, 20))

        # Game Over title
        self._render_title()

        # Instructions
        self._render_instructions()

        # Monster selection if party exists
        if self.party and not self.party.is_empty():
            self._render_monster_selection()
        else:
            self._render_no_monsters()

    def _render_title(self) -> None:
        """Render the GAME OVER title."""
        title = self.title_font.render("GAME OVER", True, COLORS.RED)
        title_rect = title.get_rect(center=(DISPLAY.WIDTH // 2, 80))
        self.screen.blit(title, title_rect)

        # Subtitle
        subtitle = self.normal_font.render(
            "Select one monster to keep for your next run", True, COLORS.UI_TEXT
        )
        subtitle_rect = subtitle.get_rect(center=(DISPLAY.WIDTH // 2, 150))
        self.screen.blit(subtitle, subtitle_rect)

    def _render_instructions(self) -> None:
        """Render control instructions."""
        instructions_y = DISPLAY.HEIGHT - 80

        instructions = "↑/↓: Navigate | ENTER: Confirm | ESC: Keep Nothing"

        text = self.small_font.render(instructions, True, COLORS.UI_TEXT)
        rect = text.get_rect(center=(DISPLAY.WIDTH // 2, instructions_y))
        self.screen.blit(text, rect)

    def _render_monster_selection(self) -> None:
        """Render the list of monsters to choose from."""
        start_y = 220
        spacing = 100

        for i, monster in enumerate(self.party.monsters):
            y = start_y + i * spacing
            is_selected = i == self.selected_index

            self._render_monster_entry(monster, y, is_selected)

    def _render_monster_entry(self, monster, y: int, is_selected: bool) -> None:
        """Render a single monster entry.

        Args:
            monster: The monster to render
            y: Y position
            is_selected: Whether this monster is selected
        """
        x = DISPLAY.WIDTH // 2 - 300

        # Selection highlight
        if is_selected:
            pygame.draw.rect(
                self.screen, COLORS.GREEN, (x - 10, y - 10, 600, 80), 3
            )

        # Monster name and level
        name_text = self.normal_font.render(
            f"{monster.display_name} - Lv{monster.level}", True, COLORS.WHITE
        )
        self.screen.blit(name_text, (x, y))

        # Stats
        stats_text = self.small_font.render(
            f"HP:{monster.stats.max_hp} ATK:{monster.stats.atk} DEF:{monster.stats.defense} SPD:{monster.stats.spd}",
            True,
            COLORS.UI_TEXT,
        )
        self.screen.blit(stats_text, (x, y + 40))

    def _render_no_monsters(self) -> None:
        """Render message when no monsters available."""
        message = self.normal_font.render(
            "No monsters to keep. Starting fresh!", True, COLORS.UI_TEXT
        )
        message_rect = message.get_rect(center=(DISPLAY.WIDTH // 2, 300))
        self.screen.blit(message, message_rect)

        continue_text = self.small_font.render(
            "Press ENTER to continue", True, COLORS.UI_TEXT
        )
        continue_rect = continue_text.get_rect(
            center=(DISPLAY.WIDTH // 2, DISPLAY.HEIGHT // 2)
        )
        self.screen.blit(continue_text, continue_rect)
