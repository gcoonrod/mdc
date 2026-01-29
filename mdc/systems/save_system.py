"""Save/load system for game state persistence.

Handles serialization and deserialization of:
- Player progress (level, stats)
- Monster party
- Roguelite meta-progression

Save files are stored as JSON for human-readability and easy debugging.
"""

import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class SaveSystem:
    """Manages game state persistence.

    Attributes:
        save_dir: Directory where save files are stored
        save_file: Path to the current save file
    """

    def __init__(self, save_dir: Optional[Path] = None) -> None:
        """Initialize the save system.

        Args:
            save_dir: Custom save directory (defaults to user data dir)
        """
        if save_dir is None:
            # Use project root / saves for now
            # In production, would use platform-specific user data dir
            from mdc.config import PROJECT_ROOT

            save_dir = PROJECT_ROOT / "saves"

        self.save_dir = save_dir
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.save_file = self.save_dir / "save_game.json"

        logger.info(f"SaveSystem initialized with save dir: {self.save_dir}")

    def save_game(
        self,
        party,  # Party object
        player_level: int = 1,
        player_stats: Optional[dict] = None,
        current_floor: int = 1,
        runs_completed: int = 0,
    ) -> bool:
        """Save current game state.

        Args:
            party: The player's monster party
            player_level: Player character level
            player_stats: Player character stats dict
            current_floor: Current dungeon floor
            runs_completed: Number of completed runs

        Returns:
            True if save successful, False otherwise
        """
        try:
            # Serialize party monsters
            monsters_data = []
            for monster in party.monsters:
                monster_data = {
                    "id": monster.id,
                    "species_id": monster.data.id,
                    "nickname": monster.nickname,
                    "level": monster.level,
                    "exp": monster.exp,
                    "current_hp": monster.current_hp,
                }
                monsters_data.append(monster_data)

            # Build save data
            save_data = {
                "version": "1.0",
                "player": {
                    "level": player_level,
                    "stats": player_stats or {},
                },
                "party": monsters_data,
                "progress": {
                    "current_floor": current_floor,
                    "runs_completed": runs_completed,
                },
            }

            # Write to file
            with open(self.save_file, "w") as f:
                json.dump(save_data, f, indent=2)

            logger.info(f"Game saved successfully to {self.save_file}")
            logger.debug(f"Saved {len(monsters_data)} monsters")
            return True

        except Exception as e:
            logger.error(f"Failed to save game: {e}")
            return False

    def load_game(self) -> Optional[dict]:
        """Load saved game state.

        Returns:
            Dict with game state, or None if no save exists
        """
        if not self.save_file.exists():
            logger.info("No save file found")
            return None

        try:
            with open(self.save_file, "r") as f:
                save_data = json.load(f)

            logger.info(f"Game loaded from {self.save_file}")
            logger.debug(f"Save version: {save_data.get('version')}")
            logger.debug(f"Party size: {len(save_data.get('party', []))}")

            return save_data

        except Exception as e:
            logger.error(f"Failed to load game: {e}")
            return None

    def delete_save(self) -> bool:
        """Delete the save file.

        Returns:
            True if deleted, False if file didn't exist
        """
        if self.save_file.exists():
            self.save_file.unlink()
            logger.info(f"Save file deleted: {self.save_file}")
            return True
        return False

    def save_exists(self) -> bool:
        """Check if a save file exists.

        Returns:
            True if save file exists
        """
        return self.save_file.exists()

    def restore_party(self, save_data: dict, party, monster_db) -> bool:
        """Restore party from save data.

        Args:
            save_data: Loaded save data dict
            party: Empty Party object to populate
            monster_db: MonsterDatabase for creating monsters

        Returns:
            True if restored successfully
        """
        try:
            monsters_data = save_data.get("party", [])

            for monster_data in monsters_data:
                # Recreate monster from saved data
                monster = monster_db.create_monster(
                    monster_data["species_id"],
                    level=monster_data["level"],
                    nickname=monster_data.get("nickname"),
                )

                if monster:
                    # Restore unique ID (preserve original ID across saves)
                    monster.id = monster_data["id"]

                    # Restore EXP and HP
                    monster.exp = monster_data.get("exp", 0)
                    monster.current_hp = monster_data["current_hp"]

                    # Add to party
                    party.add(monster)
                else:
                    logger.warning(
                        f"Failed to create monster: {monster_data['species_id']}"
                    )

            logger.info(f"Restored party with {len(party)} monsters")
            return True

        except Exception as e:
            logger.error(f"Failed to restore party: {e}")
            return False
