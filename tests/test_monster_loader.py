"""Tests for the monster database loader."""

import json
import tempfile
from pathlib import Path

import pytest

from mdc.utils.monster_loader import MonsterDatabase


class TestMonsterDatabase:
    """Test the MonsterDatabase class."""

    @pytest.fixture
    def test_data_file(self):
        """Create a temporary test monsters.json file."""
        data = {
            "monsters": [
                {
                    "id": "goblin",
                    "name": "Goblin",
                    "description": "A test creature",
                    "base_hp": 30,
                    "base_atk": 8,
                    "base_def": 5,
                    "base_spd": 12,
                    "skills": ["scratch", "taunt"],
                    "capture_rate": 0.4,
                    "rarity": "common",
                    "growth_rate": "medium",
                },
                {
                    "id": "dragon",
                    "name": "Dragon",
                    "description": "A powerful beast",
                    "base_hp": 100,
                    "base_atk": 20,
                    "base_def": 15,
                    "base_spd": 10,
                    "skills": ["fire_breath", "claw"],
                    "capture_rate": 0.05,
                    "rarity": "legendary",
                    "growth_rate": "fast",
                },
                {
                    "id": "slime",
                    "name": "Slime",
                    "description": "A gelatinous blob",
                    "base_hp": 50,
                    "base_atk": 5,
                    "base_def": 3,
                    "base_spd": 6,
                    "skills": ["tackle"],
                    "capture_rate": 0.5,
                    "rarity": "common",
                    "growth_rate": "slow",
                },
            ]
        }

        # Create temporary file
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            json.dump(data, f)
            temp_path = Path(f.name)

        yield temp_path

        # Cleanup
        temp_path.unlink()

    def test_database_loads_monsters(self, test_data_file):
        """Test that database loads monsters from JSON."""
        db = MonsterDatabase(test_data_file)
        assert len(db) == 3
        assert "goblin" in db.monsters
        assert "dragon" in db.monsters
        assert "slime" in db.monsters

    def test_database_get_monster(self, test_data_file):
        """Test getting monster data by ID."""
        db = MonsterDatabase(test_data_file)
        goblin = db.get("goblin")

        assert goblin is not None
        assert goblin.id == "goblin"
        assert goblin.name == "Goblin"
        assert goblin.base_hp == 30
        assert goblin.capture_rate == 0.4

    def test_database_get_nonexistent_monster(self, test_data_file):
        """Test getting a monster that doesn't exist."""
        db = MonsterDatabase(test_data_file)
        result = db.get("nonexistent")
        assert result is None

    def test_database_create_monster(self, test_data_file):
        """Test creating a monster instance."""
        db = MonsterDatabase(test_data_file)
        monster = db.create_monster("goblin", level=5)

        assert monster is not None
        assert monster.data.id == "goblin"
        assert monster.level == 5
        assert monster.display_name == "Goblin"

    def test_database_create_monster_with_nickname(self, test_data_file):
        """Test creating a monster with nickname."""
        db = MonsterDatabase(test_data_file)
        monster = db.create_monster("goblin", level=3, nickname="Gob")

        assert monster is not None
        assert monster.nickname == "Gob"
        assert monster.display_name == "Gob"

    def test_database_create_nonexistent_monster(self, test_data_file):
        """Test creating a monster that doesn't exist."""
        db = MonsterDatabase(test_data_file)
        monster = db.create_monster("nonexistent")
        assert monster is None

    def test_database_get_all_ids(self, test_data_file):
        """Test getting all monster IDs."""
        db = MonsterDatabase(test_data_file)
        ids = db.get_all_ids()

        assert len(ids) == 3
        assert "goblin" in ids
        assert "dragon" in ids
        assert "slime" in ids

    def test_database_get_by_rarity_common(self, test_data_file):
        """Test getting monsters by rarity."""
        db = MonsterDatabase(test_data_file)
        common = db.get_by_rarity("common")

        assert len(common) == 2
        ids = [m.id for m in common]
        assert "goblin" in ids
        assert "slime" in ids

    def test_database_get_by_rarity_legendary(self, test_data_file):
        """Test getting legendary monsters."""
        db = MonsterDatabase(test_data_file)
        legendary = db.get_by_rarity("legendary")

        assert len(legendary) == 1
        assert legendary[0].id == "dragon"

    def test_database_get_by_nonexistent_rarity(self, test_data_file):
        """Test getting monsters with nonexistent rarity."""
        db = MonsterDatabase(test_data_file)
        result = db.get_by_rarity("ultra_rare")
        assert result == []

    def test_database_default_growth_rate(self):
        """Test that missing growth_rate defaults to 'medium'."""
        data = {
            "monsters": [
                {
                    "id": "test",
                    "name": "Test",
                    "description": "Test",
                    "base_hp": 30,
                    "base_atk": 8,
                    "base_def": 5,
                    "base_spd": 12,
                    "skills": [],
                    "capture_rate": 0.3,
                    "rarity": "common",
                    # No growth_rate specified
                }
            ]
        }

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            json.dump(data, f)
            temp_path = Path(f.name)

        try:
            db = MonsterDatabase(temp_path)
            test_data = db.get("test")
            assert test_data.growth_rate == "medium"
        finally:
            temp_path.unlink()

    def test_database_repr(self, test_data_file):
        """Test string representation."""
        db = MonsterDatabase(test_data_file)
        repr_str = repr(db)
        assert "3 species" in repr_str

    def test_database_loads_actual_monsters_json(self):
        """Test loading the actual game monsters.json file."""
        # This tests the real data file
        db = MonsterDatabase()  # Uses default path

        # Should have loaded monsters
        assert len(db) > 0

        # Check that goblin exists (from our monsters.json)
        goblin = db.get("goblin")
        assert goblin is not None
        assert goblin.name == "Goblin"
