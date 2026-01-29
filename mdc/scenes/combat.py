"""Combat scene for turn-based battles.

This scene handles:
- Displaying combatants and health bars
- Turn-based action selection
- Combat animations and feedback
- Victory/defeat outcomes
"""

import logging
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

logger = logging.getLogger(__name__)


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
        player_combatant=None,  # Player character (Combatant)
        player_monsters: list = None,  # Player's monsters
        enemy_party: list = None,  # Enemy monsters (wild encounters)
        game_scene=None,  # Reference to GameScene for party updates
    ) -> None:
        """Initialize combat scene.

        Args:
            manager: The SceneManager
            screen: The pygame display surface
            player_combatant: Player character combatant (optional)
            player_monsters: Player's monsters (optional)
            enemy_party: Enemy monsters (wild encounters)
            game_scene: Reference to GameScene (optional)
        """
        super().__init__(manager, screen)

        # Store references
        self.player_combatant = player_combatant
        self.player_monsters = player_monsters or []
        self.enemy_monsters = enemy_party or []
        self.game_scene = game_scene

        # Build player party: player character + monsters
        player_party = []
        if player_combatant:
            player_party.append(player_combatant)
        if self.player_monsters:
            player_party.extend([m.to_combatant() for m in self.player_monsters])

        # Convert enemy monsters to combatants
        enemy_combatants = [m.to_combatant() for m in self.enemy_monsters]

        # Combat system
        self.combat = CombatSystem(player_party, enemy_combatants)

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
            attack_menu = self._create_target_menu(combatant, alive_enemies, "attack")
            self.menu.add.button("Attack", attack_menu)

            # Capture submenu - choose target
            capture_menu = self._create_target_menu(combatant, alive_enemies, "capture")
            self.menu.add.button("Capture", capture_menu)

        self.menu.add.button("Defend", lambda: self._select_action(ActionType.DEFEND, combatant))
        # self.menu.add.button("Item", lambda: self._select_action(ActionType.ITEM, combatant))
        # self.menu.add.button("Flee", lambda: self._select_action(ActionType.FLEE, combatant))

    def _create_target_menu(
        self, attacker: Combatant, targets: list[Combatant], action: str = "attack"
    ) -> pygame_menu.Menu:
        """Create target selection submenu.

        Args:
            attacker: The combatant acting
            targets: Available targets
            action: Type of action ("attack" or "capture")

        Returns:
            Target selection menu
        """
        theme = pygame_menu.themes.THEME_DARK.copy()
        theme.background_color = (0, 0, 0, 200)
        theme.widget_font_color = COLORS.UI_TEXT
        theme.selection_color = COLORS.PLAYER

        title = "Select Target" if action == "attack" else "Capture Target"
        menu = pygame_menu.Menu(
            title=title,
            width=DISPLAY.WIDTH * 0.4,
            height=DISPLAY.HEIGHT * 0.3,
            theme=theme,
        )

        for target in targets:
            hp_info = f"{target.stats.hp}/{target.stats.max_hp} HP"

            if action == "capture":
                # Show capture chance for capture menu
                hp_percent = target.stats.hp_percent
                menu.add.button(
                    f"{target.name} ({hp_info})",
                    lambda t=target: self._select_capture(attacker, t),
                )
            else:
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

    def _select_capture(self, attacker: Combatant, target: Combatant) -> None:
        """Handle capture action selection.

        Args:
            attacker: The attacking combatant (unused, but for consistency)
            target: The target enemy to capture
        """
        from mdc.systems.capture import CaptureSystem

        # Find the monster corresponding to this combatant
        target_monster = None
        for monster in self.enemy_monsters:
            if monster.display_name == target.name:
                target_monster = monster
                break

        if not target_monster:
            self.add_log("Cannot capture this target!")
            self.menu = None
            self.waiting_for_action = False
            return

        # Attempt capture
        hp_percent = target.stats.hp_percent
        success, chance = CaptureSystem.attempt_capture(target_monster, hp_percent)

        if success:
            # Successful capture!
            self.add_log(f"Captured {target_monster.display_name}! ({chance:.0%} chance)")

            logger.info("=== CAPTURE SUCCESS ===")
            logger.info(f"Captured: {target_monster.display_name} (ID: {target_monster.id}, HP: {target_monster.current_hp}/{target_monster.stats.max_hp})")

            # Heal captured monster to full HP (like Pokémon)
            target_monster.current_hp = target_monster.stats.max_hp
            logger.debug(f"After heal: {target_monster.display_name} (ID: {target_monster.id}, HP: {target_monster.current_hp}/{target_monster.stats.max_hp})")

            # Add to player party if there's room
            if self.game_scene and self.game_scene.party:
                logger.debug(f"Party before add: {len(self.game_scene.party)} monsters")
                logger.debug(f"Party contents: {[(m.display_name, m.id) for m in self.game_scene.party.monsters]}")

                if self.game_scene.party.is_full():
                    self.add_log(f"Party is full! {target_monster.display_name} sent to storage.")
                    logger.warning("Party is FULL!")
                else:
                    result = self.game_scene.party.add(target_monster)
                    logger.debug(f"Add returned: {result}")
                    logger.info(f"Party after add: {len(self.game_scene.party)} monsters")
                    logger.info(f"Party contents: {[(m.display_name, m.id) for m in self.game_scene.party.monsters]}")
                    self.add_log(f"{target_monster.display_name} joined your party!")
            else:
                logger.error("NO GAME SCENE OR PARTY!")
            logger.info("======================\n")

            # Remove captured monster from enemy list so it doesn't get HP synced to 0
            if target_monster in self.enemy_monsters:
                self.enemy_monsters.remove(target_monster)
                logger.debug(f"Removed {target_monster.display_name} (ID: {target_monster.id}) from enemy_monsters list")

            # Remove from battle (mark combatant as defeated)
            target.stats.hp = 0
        else:
            self.add_log(f"Failed to capture {target_monster.display_name}! ({chance:.0%} chance)")

        self.menu = None
        self.waiting_for_action = False

        # Create a fake combat result for display timing
        from mdc.systems.combat import CombatResult

        result = CombatResult(success=success, message="")
        self.current_result = result
        self.result_display_time = 0.0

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
        # Sync HP from combatants back to monsters
        self._sync_monster_hp()

        if winner == "player":
            self.add_log("Victory!")
            # Award EXP to player monsters
            self._award_exp()
        else:
            self.add_log("Defeat...")
            # Player died - trigger game over
            logger.warning("Player defeated! Triggering game over...")
            self._trigger_game_over()

    def _sync_monster_hp(self) -> None:
        """Sync HP from combatants back to monster objects."""
        # Sync player monsters
        # Skip first combatant if it's the player character
        offset = 1 if self.player_combatant else 0
        for i, combatant in enumerate(self.combat.player_party[offset:]):
            if i < len(self.player_monsters):
                self.player_monsters[i].current_hp = combatant.stats.hp

        # Sync enemy monsters (in case they weren't captured)
        for i, combatant in enumerate(self.combat.enemy_party):
            if i < len(self.enemy_monsters):
                self.enemy_monsters[i].current_hp = combatant.stats.hp

    def _trigger_game_over(self) -> None:
        """Trigger game over scene after player defeat."""
        from mdc.scenes.gameover import GameOverScene

        # Clear scene stack and show game over
        self.manager.scenes.clear()
        self.manager.push(GameOverScene(self.manager, self.screen, self.game_scene))

    def _award_exp(self) -> None:
        """Award experience points to player monsters (not player character)."""
        # Calculate total EXP from defeated enemies
        total_exp = 0
        for monster in self.enemy_monsters:
            # Award EXP based on enemy level
            total_exp += 10 * monster.level

        # Distribute to alive player monsters (not player character)
        alive_monsters = [m for m in self.player_monsters if m.is_alive]
        if alive_monsters:
            from mdc.config import PROGRESSION

            exp_per_monster = int((total_exp // len(alive_monsters)) * PROGRESSION.EXP_MULTIPLIER)

            if PROGRESSION.EXP_MULTIPLIER != 1.0:
                logger.debug(f"Applied {PROGRESSION.EXP_MULTIPLIER}x EXP multiplier")

            for monster in alive_monsters:
                leveled_up = monster.gain_exp(exp_per_monster)
                if leveled_up:
                    self.add_log(f"{monster.display_name} leveled up to Lv{monster.level}!")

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
            # Return to the existing game scene (preserves party state!)
            self.manager.pop()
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
        """Render the combat log on the right side with right-aligned text."""
        log_y = DISPLAY.HEIGHT - 200
        log_right = DISPLAY.WIDTH - 50  # Right edge position

        # Title (right-aligned)
        title = self.normal_font.render("Combat Log:", True, COLORS.UI_TEXT)
        title_rect = title.get_rect(right=log_right, top=log_y)
        self.screen.blit(title, title_rect)

        # Messages (right-aligned)
        message_y = log_y + 40
        for message in self.combat_log[-5:]:  # Show last 5 messages
            text = self.small_font.render(message, True, COLORS.UI_TEXT)
            text_rect = text.get_rect(right=log_right, top=message_y)
            self.screen.blit(text, text_rect)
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
