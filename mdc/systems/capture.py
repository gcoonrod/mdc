"""Monster capture mechanics."""

import logging
import random
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from mdc.entities.monster import Monster

logger = logging.getLogger(__name__)


class CaptureSystem:
    """Handles monster capture calculations.

    Capture chance is based on:
    - Enemy current HP percentage (lower = easier)
    - Monster's base capture rate
    - Random chance
    """

    @staticmethod
    def calculate_capture_chance(monster: "Monster", hp_percent: float) -> float:
        """Calculate the chance to successfully capture a monster.

        Formula:
        chance = base_capture_rate * (1 - hp_percent * 0.5)

        This means:
        - At 100% HP: chance = base_rate * 0.5 (half as likely)
        - At 50% HP: chance = base_rate * 0.75
        - At 0% HP: chance = base_rate * 1.0 (full rate)

        Args:
            monster: The monster being captured
            hp_percent: Enemy HP as percentage (0.0 to 1.0)

        Returns:
            Capture chance as percentage (0.0 to 1.0)
        """
        base_rate = monster.data.capture_rate
        hp_modifier = 1.0 - (hp_percent * 0.5)
        chance = min(1.0, base_rate * hp_modifier)

        logger.debug(f"Capture chance calculation for {monster.display_name}:")
        logger.debug(f"  Base capture rate: {base_rate:.2%}")
        logger.debug(f"  Current HP: {hp_percent:.1%}")
        logger.debug(f"  HP modifier: {hp_modifier:.2f}")
        logger.debug(f"  Final chance: {chance:.2%}")

        return chance

    @staticmethod
    def attempt_capture(monster: "Monster", hp_percent: float) -> tuple[bool, float]:
        """Attempt to capture a monster.

        Args:
            monster: The monster being captured
            hp_percent: Enemy HP as percentage (0.0 to 1.0)

        Returns:
            Tuple of (success, capture_chance)
            - success: True if capture succeeded
            - capture_chance: The calculated chance that was used
        """
        from mdc.config import COMBAT

        logger.info("=== CAPTURE ATTEMPT ===")
        logger.info(f"Attempting to capture {monster.display_name} (Lv{monster.level})")

        # Check for debug auto-capture
        if COMBAT.DEBUG_AUTO_CAPTURE:
            logger.warning("DEBUG: Auto-capture enabled - capture guaranteed!")
            return (True, 1.0)

        chance = CaptureSystem.calculate_capture_chance(monster, hp_percent)

        # Apply capture rate multiplier from config
        if COMBAT.CAPTURE_RATE_MULTIPLIER != 1.0:
            original_chance = chance
            chance = min(1.0, chance * COMBAT.CAPTURE_RATE_MULTIPLIER)
            logger.debug(f"Applied {COMBAT.CAPTURE_RATE_MULTIPLIER}x multiplier: {original_chance:.2%} -> {chance:.2%}")

        roll = random.random()
        success = roll <= chance

        logger.debug(f"Capture roll: {roll:.4f} (needed <= {chance:.4f})")
        if success:
            logger.info(f"✓ CAPTURE SUCCESS! {monster.display_name} was caught!")
        else:
            logger.info(f"✗ CAPTURE FAILED! {monster.display_name} broke free! (roll: {roll:.2%} > chance: {chance:.2%})")
        logger.info("======================\n")

        return (success, chance)

    @staticmethod
    def get_capture_difficulty(capture_rate: float) -> str:
        """Get a text description of capture difficulty.

        Args:
            capture_rate: Base capture rate (0.0 to 1.0)

        Returns:
            Difficulty description
        """
        if capture_rate >= 0.4:
            return "Easy"
        elif capture_rate >= 0.25:
            return "Medium"
        elif capture_rate >= 0.15:
            return "Hard"
        else:
            return "Very Hard"


class CaptureResult:
    """Result of a capture attempt.

    Attributes:
        success: Whether the capture succeeded
        monster: The monster that was captured (if successful)
        chance: The calculated capture chance
        message: Description of what happened
    """

    def __init__(
        self,
        success: bool,
        monster: Optional["Monster"],
        chance: float,
        message: str,
    ) -> None:
        """Initialize a capture result.

        Args:
            success: Whether capture succeeded
            monster: Captured monster (None if failed)
            chance: Calculated capture chance
            message: Result message
        """
        self.success = success
        self.monster = monster
        self.chance = chance
        self.message = message

    def __repr__(self) -> str:
        """String representation for debugging.

        Returns:
            Debug string
        """
        status = "Success" if self.success else "Failed"
        return f"CaptureResult({status}, {self.chance:.1%} chance)"
