"""Combat system for turn-based battles.

This module implements the core combat mechanics:
- Turn queue based on speed
- Damage calculation
- Action processing
- Victory/defeat conditions

Combat follows a classic turn-based pattern:
1. Build turn queue (sorted by SPD, high to low)
2. Current combatant selects action
3. Execute action, apply effects
4. Check victory/defeat conditions
5. Next turn (loop to step 2)
"""

import logging
from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional

logger = logging.getLogger(__name__)


class ActionType(Enum):
    """Types of actions available in combat."""

    ATTACK = auto()
    DEFEND = auto()
    ITEM = auto()
    FLEE = auto()
    CAPTURE = auto()


@dataclass
class Stats:
    """Combat statistics for a combatant.

    Attributes:
        hp: Current hit points
        max_hp: Maximum hit points
        atk: Attack power (affects damage dealt)
        defense: Defense power (reduces damage taken)
        spd: Speed (determines turn order)
    """

    hp: int
    max_hp: int
    atk: int
    defense: int
    spd: int

    @property
    def is_alive(self) -> bool:
        """Check if combatant is still alive."""
        return self.hp > 0

    @property
    def hp_percent(self) -> float:
        """Get HP as a percentage (0.0 to 1.0)."""
        return self.hp / self.max_hp if self.max_hp > 0 else 0.0

    def take_damage(self, amount: int) -> int:
        """Apply damage and return actual damage dealt.

        Args:
            amount: Damage to apply

        Returns:
            Actual damage dealt (clamped to current HP)
        """
        actual_damage = min(amount, self.hp)
        self.hp = max(0, self.hp - amount)
        return actual_damage

    def heal(self, amount: int) -> int:
        """Heal HP and return actual healing done.

        Args:
            amount: Healing to apply

        Returns:
            Actual healing done (clamped to max HP)
        """
        actual_healing = min(amount, self.max_hp - self.hp)
        self.hp = min(self.max_hp, self.hp + amount)
        return actual_healing


@dataclass
class CombatAction:
    """An action taken in combat.

    Attributes:
        action_type: Type of action (attack, defend, etc.)
        actor: The combatant performing the action
        target: The target of the action (if applicable)
    """

    action_type: ActionType
    actor: "Combatant"
    target: Optional["Combatant"] = None


@dataclass
class CombatResult:
    """Result of a combat action.

    Attributes:
        success: Whether the action succeeded
        damage: Damage dealt (if applicable)
        healing: Healing done (if applicable)
        message: Text description of what happened
    """

    success: bool
    damage: int = 0
    healing: int = 0
    message: str = ""


class Combatant:
    """A participant in combat (player, monster, etc.).

    Attributes:
        name: Display name
        stats: Combat statistics
        is_defending: Whether currently defending (halves damage)
    """

    def __init__(self, name: str, stats: Stats) -> None:
        """Initialize a combatant.

        Args:
            name: Display name
            stats: Combat statistics
        """
        self.name = name
        self.stats = stats
        self.is_defending = False

    @property
    def is_alive(self) -> bool:
        """Check if combatant is alive."""
        return self.stats.is_alive

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"Combatant({self.name}, HP:{self.stats.hp}/{self.stats.max_hp}, SPD:{self.stats.spd})"


class CombatSystem:
    """Combat system that manages turn-based battles.

    Handles:
    - Turn queue management
    - Action execution
    - Damage calculation
    - Victory/defeat checking
    """

    def __init__(self, player_party: list[Combatant], enemy_party: list[Combatant]) -> None:
        """Initialize combat.

        Args:
            player_party: List of player combatants
            enemy_party: List of enemy combatants
        """
        self.player_party = player_party
        self.enemy_party = enemy_party

        # Build initial turn queue
        self.turn_queue = self._build_turn_queue()
        self.current_turn_index = 0

    def _build_turn_queue(self) -> list[Combatant]:
        """Build turn queue sorted by speed (high to low).

        Returns:
            List of combatants in turn order
        """
        all_combatants = self.player_party + self.enemy_party
        # Filter out dead combatants and sort by speed (descending)
        alive = [c for c in all_combatants if c.is_alive]
        return sorted(alive, key=lambda c: c.stats.spd, reverse=True)

    @property
    def current_combatant(self) -> Optional[Combatant]:
        """Get the combatant whose turn it is.

        Returns:
            Current combatant, or None if queue is empty
        """
        if self.turn_queue and self.current_turn_index < len(self.turn_queue):
            return self.turn_queue[self.current_turn_index]
        return None

    def next_turn(self) -> None:
        """Advance to the next turn."""
        self.current_turn_index += 1

        # If we've gone through everyone, rebuild queue for next round
        if self.current_turn_index >= len(self.turn_queue):
            self.turn_queue = self._build_turn_queue()
            self.current_turn_index = 0

            # Clear defend status at end of round
            for combatant in self.turn_queue:
                combatant.is_defending = False

    def execute_action(self, action: CombatAction) -> CombatResult:
        """Execute a combat action and return the result.

        Args:
            action: The action to execute

        Returns:
            Result of the action
        """
        if action.action_type == ActionType.ATTACK:
            return self._execute_attack(action.actor, action.target)
        elif action.action_type == ActionType.DEFEND:
            return self._execute_defend(action.actor)
        elif action.action_type == ActionType.FLEE:
            return CombatResult(success=True, message=f"{action.actor.name} fled!")
        else:
            return CombatResult(success=False, message="Unknown action!")

    def _execute_attack(self, attacker: Combatant, target: Optional[Combatant]) -> CombatResult:
        """Execute an attack action.

        Args:
            attacker: The attacking combatant
            target: The target of the attack

        Returns:
            Result of the attack
        """
        logger.debug("=== ATTACK ACTION ===")
        logger.debug(f"Attacker: {attacker.name} (ATK: {attacker.stats.atk})")

        if not target or not target.is_alive:
            logger.warning(f"Invalid target for attack from {attacker.name}")
            return CombatResult(success=False, message="Invalid target!")

        logger.debug(f"Target: {target.name} (HP: {target.stats.hp}/{target.stats.max_hp}, DEF: {target.stats.defense}, Defending: {target.is_defending})")

        # Calculate damage
        damage = self.calculate_damage(attacker, target)
        logger.debug(f"Calculated damage: {damage}")

        # Check for god mode (player never takes damage)
        from mdc.config import COMBAT

        if COMBAT.DEBUG_GOD_MODE and target.name == "Hero":
            logger.warning("DEBUG: God mode active - Hero takes no damage!")
            actual_damage = 0
        else:
            # Apply damage
            actual_damage = target.stats.take_damage(damage)
        logger.info(f"{attacker.name} attacks {target.name} for {actual_damage} damage!")
        logger.debug(f"Target HP after damage: {target.stats.hp}/{target.stats.max_hp}")

        # Create result message
        message = f"{attacker.name} attacks {target.name} for {actual_damage} damage!"
        if not target.is_alive:
            logger.warning(f"{target.name} was DEFEATED!")
            message += f"\n{target.name} was defeated!"

        logger.debug("===================\n")
        return CombatResult(success=True, damage=actual_damage, message=message)

    def _execute_defend(self, defender: Combatant) -> CombatResult:
        """Execute a defend action.

        Args:
            defender: The defending combatant

        Returns:
            Result of the defense
        """
        logger.debug("=== DEFEND ACTION ===")
        logger.info(f"{defender.name} takes a defensive stance! (DEF: {defender.stats.defense}, will halve incoming damage)")
        logger.debug("====================\n")

        defender.is_defending = True
        return CombatResult(
            success=True,
            message=f"{defender.name} takes a defensive stance!"
        )

    def calculate_damage(self, attacker: Combatant, defender: Combatant) -> int:
        """Calculate damage from an attack.

        Formula: max(MIN_DAMAGE, ATK - DEF)
        If defender is defending, damage is halved.

        Args:
            attacker: The attacking combatant
            defender: The defending combatant

        Returns:
            Damage amount
        """
        from mdc.config import COMBAT

        # Base damage
        base_damage = attacker.stats.atk - defender.stats.defense
        logger.debug(f"Damage calculation: {attacker.stats.atk} ATK - {defender.stats.defense} DEF = {base_damage} base damage")

        # Ensure minimum damage
        damage = max(COMBAT.MIN_DAMAGE, base_damage)
        if damage == COMBAT.MIN_DAMAGE and base_damage < COMBAT.MIN_DAMAGE:
            logger.debug(f"Base damage too low, using MIN_DAMAGE: {COMBAT.MIN_DAMAGE}")

        # Halve damage if defending
        if defender.is_defending:
            original_damage = damage
            damage = damage // 2
            logger.debug(f"Target is defending! Damage halved: {original_damage} -> {damage}")

        return damage

    def is_battle_over(self) -> tuple[bool, Optional[str]]:
        """Check if the battle is over.

        Returns:
            Tuple of (is_over, winner)
            winner is "player", "enemy", or None if not over
        """
        player_alive = any(c.is_alive for c in self.player_party)
        enemy_alive = any(c.is_alive for c in self.enemy_party)

        if not player_alive:
            return (True, "enemy")
        elif not enemy_alive:
            return (True, "player")
        else:
            return (False, None)
