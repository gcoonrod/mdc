"""Monster entity - capturable creatures used in combat.

Monsters are the primary combatants in battle. They have:
- Base stats that scale with level
- Skills they can use in combat
- Type/element for strengths/weaknesses (future)
- Experience and leveling system
"""

import uuid
from dataclasses import dataclass
from typing import Optional

from mdc.systems.combat import Combatant, Stats


@dataclass
class MonsterData:
    """Static data loaded from JSON defining a monster species.

    Attributes:
        id: Unique identifier (e.g., "goblin")
        name: Display name (e.g., "Goblin")
        description: Flavor text
        base_stats: Base stats at level 1
        skills: List of skill IDs this monster can learn
        capture_rate: Base capture chance (0.0 to 1.0)
        rarity: Common, uncommon, rare, legendary
        growth_rate: How quickly stats scale with level
    """

    id: str
    name: str
    description: str
    base_hp: int
    base_atk: int
    base_def: int
    base_spd: int
    skills: list[str]
    capture_rate: float
    rarity: str
    growth_rate: str = "medium"


class Monster:
    """A monster instance - a specific captured creature.

    This represents an individual monster in the player's party,
    with its own level, current HP, etc.

    Attributes:
        id: Unique identifier for this specific monster instance
        data: Static species data
        level: Current level (1-100)
        current_hp: Current hit points
        exp: Experience points toward next level
        nickname: Optional custom name
        max_level: Maximum level a monster can reach (100)
    """

    max_level = 100  # Class constant for maximum level

    def __init__(
        self,
        data: MonsterData,
        level: int = 1,
        current_hp: Optional[int] = None,
        exp: int = 0,
        nickname: Optional[str] = None,
        monster_id: Optional[str] = None,
    ) -> None:
        """Initialize a monster instance.

        Args:
            data: The monster species data
            level: Starting level (default 1)
            current_hp: Current HP (defaults to max HP)
            exp: Starting experience (default 0)
            nickname: Custom name (defaults to species name)
            monster_id: Unique ID (auto-generated if not provided)
        """
        # Generate unique ID for this monster instance
        self.id = monster_id if monster_id else str(uuid.uuid4())[:8]

        self.data = data
        self.level = level
        self.exp = exp
        self.nickname = nickname

        # Calculate level-scaled stats
        self._stats = self._calculate_stats()

        # Set current HP (default to max if not specified)
        self.current_hp = current_hp if current_hp is not None else self._stats.max_hp

    def _calculate_stats(self) -> Stats:
        """Calculate stats based on level and growth rate.

        Uses a simple linear scaling formula:
        stat = base_stat + (base_stat * growth_modifier * (level - 1))

        Returns:
            Stats object with level-scaled values
        """
        # Growth rate multipliers
        growth_rates = {
            "slow": 0.05,
            "medium": 0.08,
            "fast": 0.12,
        }

        modifier = growth_rates.get(self.data.growth_rate, 0.08)
        level_bonus = modifier * (self.level - 1)

        # Calculate scaled stats
        max_hp = int(self.data.base_hp * (1 + level_bonus))
        atk = int(self.data.base_atk * (1 + level_bonus))
        defense = int(self.data.base_def * (1 + level_bonus))
        spd = int(self.data.base_spd * (1 + level_bonus))

        return Stats(
            hp=self.current_hp if hasattr(self, "current_hp") else max_hp,
            max_hp=max_hp,
            atk=atk,
            defense=defense,
            spd=spd,
        )

    @property
    def stats(self) -> Stats:
        """Get current combat stats.

        Returns:
            Stats object with current HP and level-scaled stats
        """
        stats = self._calculate_stats()
        stats.hp = self.current_hp
        return stats

    @property
    def display_name(self) -> str:
        """Get the display name (nickname or species name).

        Returns:
            Nickname if set, otherwise species name
        """
        return self.nickname if self.nickname else self.data.name

    @property
    def is_alive(self) -> bool:
        """Check if monster is alive.

        Returns:
            True if current HP > 0
        """
        return self.current_hp > 0

    def to_combatant(self) -> Combatant:
        """Convert monster to a Combatant for use in combat.

        Returns:
            Combatant instance with this monster's stats
        """
        return Combatant(self.display_name, self.stats)

    def take_damage(self, amount: int) -> int:
        """Apply damage to this monster.

        Args:
            amount: Damage to apply

        Returns:
            Actual damage dealt (clamped to current HP)
        """
        actual_damage = min(amount, self.current_hp)
        self.current_hp = max(0, self.current_hp - amount)
        return actual_damage

    def heal(self, amount: int) -> int:
        """Heal this monster.

        Args:
            amount: Healing to apply

        Returns:
            Actual healing done (clamped to max HP)
        """
        max_hp = self.stats.max_hp
        actual_healing = min(amount, max_hp - self.current_hp)
        self.current_hp = min(max_hp, self.current_hp + amount)
        return actual_healing

    def gain_exp(self, amount: int) -> bool:
        """Gain experience points.

        Args:
            amount: EXP to gain

        Returns:
            True if leveled up, False otherwise
        """
        self.exp += amount
        exp_needed = self.exp_for_next_level()

        if self.exp >= exp_needed and self.level < self.max_level:
            self.level_up()
            return True

        return False

    def exp_for_next_level(self) -> int:
        """Calculate EXP needed for next level.

        Uses a cubic formula: 10 * level^3
        This creates an exponential curve where later levels
        require significantly more EXP.

        Returns:
            EXP needed to reach next level
        """
        return 10 * (self.level**3)

    def level_up(self) -> None:
        """Level up the monster.

        Increases level, recalculates stats, and fully heals.
        """
        self.level += 1
        self.exp = 0  # Reset EXP for new level

        # Recalculate stats
        self._stats = self._calculate_stats()

        # Fully heal on level up
        self.current_hp = self._stats.max_hp

    def __repr__(self) -> str:
        """String representation for debugging.

        Returns:
            Debug string with ID, name, level, and HP
        """
        return f"Monster(id={self.id}, {self.display_name}, Lv{self.level}, HP:{self.current_hp}/{self.stats.max_hp})"
