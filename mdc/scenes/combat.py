"""Combat scene for turn-based battles.

This scene handles:
- Displaying combatants and health bars
- Turn-based action selection
- Combat animations and feedback
- Victory/defeat outcomes
"""

import random
from typing import Optional

import pygame
import pygame_menu

from mdc.config import COLORS, DISPLAY
from mdc.scenes.base import Scene
from mdc.systems.combat import (
    ActionType,
    CombatAction,
    Combatant,
    CombatResult,
    CombatSystem,
)


class CombatScene(Scene):
    """Turn-based combat scene.

    Attributes:
        combat: The combat system managing the battle
        combat_log: List of recent combat messages
        waiting_for_action: Whether waiting for player input
        current_result: Result of the last action
        menu: Action selection menu
    """

    def __init__(
        self,
        manager,
        screen: pygame.Surface,
        player_party: list[Combatant],
        enemy_party: list[Combatant],
    ) -> None:
        """Initialize combat scene.

        Args:
            manager: The SceneManager
            screen: The pygame display surface
            player_party: Player's combatants
            enemy_party: Enemy combatants
        """
        super().__init__(manager, screen)

        # Combat system
        self.combat = CombatSystem(player_party, enemy_party)

        # UI state
        self.combat_log: list[str] = []
        self.waiting_for_action = False
        self.current_result: Optional[CombatResult] = None

        # Fonts
        self.title_font = pygame.font.Font(None, 48)
        self.normal_font = pygame.font.Font(None, 32)
        self.small_font = pygame.font.Font(None, 24)

        # Action menu (created when needed)
        self.menu: Optional[pygame_menu.Menu] = None

        # Animation state
        self.result_display_time = 0.0
        self.result_duration = 1.5  # seconds to show result before next turn

    def on_enter(self) -> None:
        """Called when combat begins."""
        self.add_log("Battle start!")
        self._start_turn()

    def _start_turn(self) -> None:
        """Start the current combatant's turn."""
        current = self.combat.current_combatant

        if not current:
            # Battle might be over
            is_over, winner = self.combat.is_battle_over()
            if is_over:
                self._end_battle(winner)
            return

        # Check if battle is over
        is_over, winner = self.combat.is_battle_over()
        if is_over:
            self._end_battle(winner)
            return

        # Check if current combatant is in player party
        if current in self.combat.player_party:
            self._player_turn(current)
        else:
            self._enemy_turn(current)

    def _player_turn(self, combatant: Combatant) -> None:
        """Handle player's turn.

        Args:
            combatant: The player combatant taking their turn
        """
        self.add_log(f"{combatant.name}'s turn!")
        self.waiting_for_action = True
        self._create_action_menu(combatant)

    def _enemy_turn(self, combatant: Combatant) -> None:
        """Handle enemy's turn (AI).

        Args:
            combatant: The enemy combatant taking their turn
        """
        self.add_log(f"{combatant.name}'s turn!")

        # Simple AI: random attack on random alive player
        alive_players = [p for p in self.combat.player_party if p.is_alive]

        if alive_players:
            target = random.choice(alive_players)
            action = CombatAction(
                action_type=ActionType.ATTACK,
                actor=combatant,
                target=target,
            )

            # Execute action
            result = self.combat.execute_action(action)
            self._handle_action_result(result)

    def _create_action_menu(self, combatant: Combatant) -> None:
        """Create action selection menu for player.

        Args:
            combatant: The combatant selecting an action
        """
        # Create menu theme
        theme = pygame_menu.themes.THEME_DARK.copy()
        theme.background_color = (0, 0, 0, 200)  # Semi-transparent
        theme.widget_font_color = COLORS.UI_TEXT
        theme.selection_color = COLORS.PLAYER

        # Create menu
        self.menu = pygame_menu.Menu(
            title=f"{combatant.name} - Choose Action",
            width=DISPLAY.WIDTH * 0.5,
            height=DISPLAY.HEIGHT * 0.4,
            theme=theme,
        )

        # Get alive enemies for targeting
        alive_enemies = [e for e in self.combat.enemy_party if e.is_alive]

        # Add action buttons
        if alive_enemies:
            # Attack submenu - choose target
            attack_menu = self._create_target_menu(combatant, alive_enemies)
            self.menu.add.button("Attack", attack_menu)

        self.menu.add.button("Defend", lambda: self._select_action(ActionType.DEFEND, combatant))
        # self.menu.add.button("Item", lambda: self._select_action(ActionType.ITEM, combatant))
        # self.menu.add.button("Flee", lambda: self._select_action(ActionType.FLEE, combatant))

    def _create_target_menu(
        self, attacker: Combatant, targets: list[Combatant]
    ) -> pygame_menu.Menu:
        """Create target selection submenu.

        Args:
            attacker: The combatant attacking
            targets: Available targets

        Returns:
            Target selection menu
        """
        theme = pygame_menu.themes.THEME_DARK.copy()
        theme.background_color = (0, 0, 0, 200)
        theme.widget_font_color = COLORS.UI_TEXT
        theme.selection_color = COLORS.PLAYER

        menu = pygame_menu.Menu(
            title="Select Target",
            width=DISPLAY.WIDTH * 0.4,
            height=DISPLAY.HEIGHT * 0.3,
            theme=theme,
        )

        for target in targets:
            hp_info = f"{target.stats.hp}/{target.stats.max_hp} HP"
            menu.add.button(
                f"{target.name} ({hp_info})",
                lambda t=target: self._select_attack(attacker, t),
            )

        return menu

    def _select_attack(self, attacker: Combatant, target: Combatant) -> None:
        """Handle attack action selection.

        Args:
            attacker: The attacking combatant
            target: The target combatant
        """
        action = CombatAction(
            action_type=ActionType.ATTACK,
            actor=attacker,
            target=target,
        )

        result = self.combat.execute_action(action)
        self._handle_action_result(result)
        self.menu = None  # Close menu
        self.waiting_for_action = False

    def _select_action(self, action_type: ActionType, actor: Combatant) -> None:
        """Handle non-attack action selection.

        Args:
            action_type: Type of action
            actor: The acting combatant
        """
        action = CombatAction(action_type=action_type, actor=actor)
        result = self.combat.execute_action(action)
        self._handle_action_result(result)
        self.menu = None
        self.waiting_for_action = False

    def _handle_action_result(self, result: CombatResult) -> None:
        """Handle the result of an action.

        Args:
            result: The combat result
        """
        self.add_log(result.message)
        self.current_result = result
        self.result_display_time = 0.0

    def add_log(self, message: str) -> None:
        """Add a message to the combat log.

        Args:
            message: Message to add
        """
        # Split multi-line messages
        for line in message.split("\n"):
            self.combat_log.append(line)

        # Keep only last 10 messages
        if len(self.combat_log) > 10:
            self.combat_log = self.combat_log[-10:]

    def _end_battle(self, winner: Optional[str]) -> None:
        """Handle battle end.

        Args:
            winner: "player" or "enemy"
        """
        if winner == "player":
            self.add_log("Victory!")
        else:
            self.add_log("Defeat...")

        # TODO: Add rewards, XP, return to game
        # For now, just return to game after a delay

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Handle combat scene events.

        Args:
            events: List of pygame events
        """
        # Let menu handle events if active
        if self.menu and self.menu.is_enabled():
            self.menu.update(events)

        for event in events:
            if event.type == pygame.QUIT:
                self.manager.quit()
            elif event.type == pygame.KEYDOWN:
                # Press space to continue after result
                if event.key == pygame.K_SPACE and self.current_result:
                    if self.result_display_time >= self.result_duration:
                        self._continue_after_result()

    def _continue_after_result(self) -> None:
        """Continue to next turn after showing result."""
        self.current_result = None
        self.result_display_time = 0.0

        # Check if battle is over
        is_over, winner = self.combat.is_battle_over()
        if is_over:
            self._end_battle(winner)
            # Return to game scene after delay
            # For now, just pop back to game
            from mdc.scenes.game import GameScene
            self.manager.replace(GameScene(self.manager, self.screen))
        else:
            # Next turn
            self.combat.next_turn()
            self._start_turn()

    def update(self, dt: float) -> None:
        """Update combat scene.

        Args:
            dt: Delta time in seconds
        """
        # Update result display timer
        if self.current_result:
            self.result_display_time += dt

            # Auto-continue after duration
            if self.result_display_time >= self.result_duration:
                if not self.waiting_for_action:
                    self._continue_after_result()

    def render(self) -> None:
        """Render the combat scene."""
        # Clear screen
        self.screen.fill(COLORS.UI_BG)

        # Render combatants
        self._render_combatants()

        # Render combat log
        self._render_combat_log()

        # Render action menu if active
        if self.menu and self.menu.is_enabled():
            self.menu.draw(self.screen)

        # Render continue prompt if waiting
        if self.current_result and self.result_display_time >= self.result_duration:
            self._render_continue_prompt()

    def _render_combatants(self) -> None:
        """Render all combatants and their health bars."""
        # Render enemies on the right side
        enemy_y = 150
        for i, enemy in enumerate(self.combat.enemy_party):
            if enemy.is_alive:
                self._render_combatant(enemy, DISPLAY.WIDTH - 250, enemy_y + i * 100, False)

        # Render players on the left side
        player_y = 150
        for i, player in enumerate(self.combat.player_party):
            if player.is_alive:
                self._render_combatant(player, 50, player_y + i * 100, True)

    def _render_combatant(
        self, combatant: Combatant, x: int, y: int, is_player: bool
    ) -> None:
        """Render a single combatant with health bar.

        Args:
            combatant: The combatant to render
            x: X position
            y: Y position
            is_player: Whether this is a player combatant
        """
        # Render name
        color = COLORS.PLAYER if is_player else COLORS.ENEMY
        name_text = self.normal_font.render(combatant.name, True, color)
        self.screen.blit(name_text, (x, y))

        # Render health bar
        bar_width = 150
        bar_height = 20
        bar_y = y + 35

        # Background (empty bar)
        pygame.draw.rect(
            self.screen,
            (60, 60, 60),
            (x, bar_y, bar_width, bar_height),
        )

        # Foreground (filled portion)
        fill_width = int(bar_width * combatant.stats.hp_percent)
        health_color = self._get_health_color(combatant.stats.hp_percent)
        pygame.draw.rect(
            self.screen,
            health_color,
            (x, bar_y, fill_width, bar_height),
        )

        # HP text
        hp_text = self.small_font.render(
            f"{combatant.stats.hp}/{combatant.stats.max_hp}",
            True,
            COLORS.WHITE,
        )
        self.screen.blit(hp_text, (x + 5, bar_y + 2))

    def _get_health_color(self, hp_percent: float) -> tuple[int, int, int]:
        """Get color for health bar based on HP percentage.

        Args:
            hp_percent: HP as percentage (0.0 to 1.0)

        Returns:
            RGB color tuple
        """
        if hp_percent > 0.5:
            return COLORS.GREEN
        elif hp_percent > 0.25:
            return (255, 255, 0)  # Yellow
        else:
            return COLORS.RED

    def _render_combat_log(self) -> None:
        """Render the combat log."""
        log_y = DISPLAY.HEIGHT - 200
        log_x = 50

        # Title
        title = self.normal_font.render("Combat Log:", True, COLORS.UI_TEXT)
        self.screen.blit(title, (log_x, log_y))

        # Messages
        message_y = log_y + 40
        for message in self.combat_log[-5:]:  # Show last 5 messages
            text = self.small_font.render(message, True, COLORS.UI_TEXT)
            self.screen.blit(text, (log_x, message_y))
            message_y += 25

    def _render_continue_prompt(self) -> None:
        """Render prompt to continue to next turn."""
        prompt = self.small_font.render(
            "Press SPACE to continue...",
            True,
            COLORS.WHITE,
        )
        prompt_rect = prompt.get_rect(
            center=(DISPLAY.WIDTH // 2, DISPLAY.HEIGHT - 30)
        )
        self.screen.blit(prompt, prompt_rect)
