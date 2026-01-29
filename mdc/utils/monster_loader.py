"""Monster data loading from JSON files."""

import json
from pathlib import Path
from typing import Optional

from mdc.config import ASSETS_DIR
from mdc.entities.monster import Monster, MonsterData


class MonsterDatabase:
    """Database of all monster species loaded from JSON.

    Loads monster data from assets/data/monsters.json and provides
    methods to create Monster instances.

    Attributes:
        monsters: Dictionary mapping monster ID to MonsterData
    """

    def __init__(self, data_file: Optional[Path] = None) -> None:
        """Initialize the monster database.

        Args:
            data_file: Path to monsters.json (defaults to assets/data/monsters.json)
        """
        if data_file is None:
            data_file = ASSETS_DIR / "data" / "monsters.json"

        self.monsters: dict[str, MonsterData] = {}
        self._load_data(data_file)

    def _load_data(self, data_file: Path) -> None:
        """Load monster data from JSON file.

        Args:
            data_file: Path to JSON file

        Raises:
            FileNotFoundError: If data file doesn't exist
            json.JSONDecodeError: If JSON is invalid
            KeyError: If required fields are missing
        """
        with open(data_file, "r") as f:
            data = json.load(f)

        for monster_dict in data["monsters"]:
            monster_data = MonsterData(
                id=monster_dict["id"],
                name=monster_dict["name"],
                description=monster_dict["description"],
                base_hp=monster_dict["base_hp"],
                base_atk=monster_dict["base_atk"],
                base_def=monster_dict["base_def"],
                base_spd=monster_dict["base_spd"],
                skills=monster_dict["skills"],
                capture_rate=monster_dict["capture_rate"],
                rarity=monster_dict["rarity"],
                growth_rate=monster_dict.get("growth_rate", "medium"),
            )
            self.monsters[monster_data.id] = monster_data

    def get(self, monster_id: str) -> Optional[MonsterData]:
        """Get monster data by ID.

        Args:
            monster_id: Monster ID (e.g., "goblin")

        Returns:
            MonsterData if found, None otherwise
        """
        return self.monsters.get(monster_id)

    def create_monster(
        self,
        monster_id: str,
        level: int = 1,
        nickname: Optional[str] = None,
    ) -> Optional[Monster]:
        """Create a new Monster instance.

        Args:
            monster_id: Monster species ID
            level: Starting level (default 1)
            nickname: Optional custom name

        Returns:
            Monster instance if species exists, None otherwise
        """
        data = self.get(monster_id)
        if data is None:
            return None

        return Monster(data=data, level=level, nickname=nickname)

    def get_all_ids(self) -> list[str]:
        """Get list of all monster IDs.

        Returns:
            List of monster IDs
        """
        return list(self.monsters.keys())

    def get_by_rarity(self, rarity: str) -> list[MonsterData]:
        """Get all monsters of a specific rarity.

        Args:
            rarity: Rarity tier (common, uncommon, rare, legendary)

        Returns:
            List of MonsterData matching the rarity
        """
        return [m for m in self.monsters.values() if m.rarity == rarity]

    def __len__(self) -> int:
        """Get number of monster species.

        Returns:
            Number of loaded monster species
        """
        return len(self.monsters)

    def __repr__(self) -> str:
        """String representation for debugging.

        Returns:
            Debug string with monster count
        """
        return f"MonsterDatabase({len(self)} species)"
