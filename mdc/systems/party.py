"""Party management system for monster teams."""

import logging
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from mdc.entities.monster import Monster

logger = logging.getLogger(__name__)


class Party:
    """Manages a team of monsters.

    Attributes:
        monsters: List of monsters in the party
        max_size: Maximum party size (default 4)
    """

    def __init__(self, max_size: int = 4) -> None:
        """Initialize an empty party.

        Args:
            max_size: Maximum number of monsters (default 4)
        """
        self.monsters: list["Monster"] = []
        self.max_size = max_size

    def add(self, monster: "Monster") -> bool:
        """Add a monster to the party.

        Args:
            monster: Monster to add

        Returns:
            True if added successfully, False if party is full
        """
        monster_id = getattr(monster, 'id', 'NO_ID')
        monster_name = getattr(monster, 'display_name', 'Unknown')
        logger.debug(f"Party.add() called with {monster_name} (ID: {monster_id})")
        logger.debug(f"Current party size: {len(self.monsters)}/{self.max_size}")

        if len(self.monsters) >= self.max_size:
            logger.warning(f"Party is full! Cannot add {monster_name} (ID: {monster_id})")
            return False

        self.monsters.append(monster)
        logger.info(f"Added {monster_name} (ID: {monster_id}) to party. New size: {len(self.monsters)}")
        return True

    def remove(self, index: int) -> Optional["Monster"]:
        """Remove a monster from the party by index.

        Args:
            index: Position in party (0-based)

        Returns:
            Removed monster if successful, None if index invalid
        """
        if 0 <= index < len(self.monsters):
            return self.monsters.pop(index)
        return None

    def swap(self, index1: int, index2: int) -> bool:
        """Swap positions of two monsters in the party.

        Args:
            index1: First monster position
            index2: Second monster position

        Returns:
            True if swapped successfully, False if indices invalid
        """
        if (
            0 <= index1 < len(self.monsters)
            and 0 <= index2 < len(self.monsters)
        ):
            self.monsters[index1], self.monsters[index2] = (
                self.monsters[index2],
                self.monsters[index1],
            )
            return True
        return False

    def get(self, index: int) -> Optional["Monster"]:
        """Get a monster from the party by index.

        Args:
            index: Position in party (0-based)

        Returns:
            Monster at that position, or None if index invalid
        """
        if 0 <= index < len(self.monsters):
            return self.monsters[index]
        return None

    def is_full(self) -> bool:
        """Check if party is full.

        Returns:
            True if party is at max size
        """
        return len(self.monsters) >= self.max_size

    def is_empty(self) -> bool:
        """Check if party is empty.

        Returns:
            True if party has no monsters
        """
        return len(self.monsters) == 0

    def alive_count(self) -> int:
        """Count how many monsters in the party are alive.

        Returns:
            Number of alive monsters
        """
        return sum(1 for m in self.monsters if m.is_alive)

    def has_alive_monsters(self) -> bool:
        """Check if party has any alive monsters.

        Returns:
            True if at least one monster is alive
        """
        return any(m.is_alive for m in self.monsters)

    def get_alive_monsters(self) -> list["Monster"]:
        """Get all alive monsters in the party.

        Returns:
            List of alive monsters
        """
        return [m for m in self.monsters if m.is_alive]

    def heal_all(self, amount: Optional[int] = None) -> None:
        """Heal all monsters in the party.

        Args:
            amount: HP to heal (None = full heal)
        """
        for monster in self.monsters:
            if amount is None:
                monster.current_hp = monster.stats.max_hp
            else:
                monster.heal(amount)

    def __len__(self) -> int:
        """Get number of monsters in party.

        Returns:
            Party size
        """
        return len(self.monsters)

    def __repr__(self) -> str:
        """String representation for debugging.

        Returns:
            Debug string with party size and monster names
        """
        names = [m.display_name for m in self.monsters]
        return f"Party({len(self)}/{self.max_size}: {names})"
