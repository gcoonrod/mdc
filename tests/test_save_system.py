"""Tests for the save/load system."""

import json
import pytest
from pathlib import Path

from mdc.systems.save_system import SaveSystem
from mdc.systems.party import Party
from mdc.utils.monster_loader import MonsterDatabase


class TestSaveSystem:
    """Test save/load functionality."""

    @pytest.fixture
    def temp_save_dir(self, tmp_path):
        """Create a temporary save directory."""
        save_dir = tmp_path / "saves"
        save_dir.mkdir()
        return save_dir

    @pytest.fixture
    def save_system(self, temp_save_dir):
        """Create a SaveSystem with temp directory."""
        return SaveSystem(save_dir=temp_save_dir)

    @pytest.fixture
    def monster_db(self):
        """Create a MonsterDatabase."""
        return MonsterDatabase()

    @pytest.fixture
    def party_with_monsters(self, monster_db):
        """Create a party with some monsters."""
        party = Party(max_size=4)

        # Add some monsters
        goblin = monster_db.create_monster("goblin", level=5, nickname="Gobbo")
        slime = monster_db.create_monster("slime", level=3)

        party.add(goblin)
        party.add(slime)

        return party

    def test_save_system_initialization(self, temp_save_dir):
        """Test SaveSystem initializes correctly."""
        save_system = SaveSystem(save_dir=temp_save_dir)

        assert save_system.save_dir == temp_save_dir
        assert save_system.save_file == temp_save_dir / "save_game.json"
        assert save_system.save_dir.exists()

    def test_save_game_creates_file(self, save_system, party_with_monsters):
        """Test that saving creates a file."""
        result = save_system.save_game(party_with_monsters)

        assert result is True
        assert save_system.save_file.exists()

    def test_save_game_content(self, save_system, party_with_monsters):
        """Test save file content is correct."""
        save_system.save_game(
            party_with_monsters, player_level=5, current_floor=3, runs_completed=2
        )

        # Read and verify save data
        with open(save_system.save_file) as f:
            data = json.load(f)

        assert data["version"] == "1.0"
        assert data["player"]["level"] == 5
        assert data["progress"]["current_floor"] == 3
        assert data["progress"]["runs_completed"] == 2
        assert len(data["party"]) == 2

        # Check first monster
        monster1 = data["party"][0]
        assert monster1["species_id"] == "goblin"
        assert monster1["nickname"] == "Gobbo"
        assert monster1["level"] == 5
        assert "id" in monster1  # Has unique ID

    def test_load_nonexistent_save(self, save_system):
        """Test loading when no save file exists."""
        result = save_system.load_game()
        assert result is None

    def test_load_existing_save(self, save_system, party_with_monsters):
        """Test loading an existing save."""
        # Save first
        save_system.save_game(party_with_monsters, player_level=10)

        # Load
        data = save_system.load_game()

        assert data is not None
        assert data["player"]["level"] == 10
        assert len(data["party"]) == 2

    def test_save_exists(self, save_system, party_with_monsters):
        """Test checking if save exists."""
        assert save_system.save_exists() is False

        save_system.save_game(party_with_monsters)

        assert save_system.save_exists() is True

    def test_delete_save(self, save_system, party_with_monsters):
        """Test deleting save file."""
        # Create save
        save_system.save_game(party_with_monsters)
        assert save_system.save_exists()

        # Delete
        result = save_system.delete_save()
        assert result is True
        assert not save_system.save_exists()

        # Delete again (should return False)
        result = save_system.delete_save()
        assert result is False

    def test_restore_party(self, save_system, party_with_monsters, monster_db):
        """Test restoring party from save data."""
        # Save party
        save_system.save_game(party_with_monsters)

        # Load save data
        save_data = save_system.load_game()

        # Restore into new empty party
        new_party = Party(max_size=4)
        result = save_system.restore_party(save_data, new_party, monster_db)

        assert result is True
        assert len(new_party) == 2

        # Check restored monsters
        goblin = new_party.get(0)
        assert goblin.display_name == "Gobbo"
        assert goblin.level == 5
        assert goblin.data.id == "goblin"

        slime = new_party.get(1)
        assert slime.display_name == "Slime"
        assert slime.level == 3

    def test_restore_preserves_monster_ids(
        self, save_system, party_with_monsters, monster_db
    ):
        """Test that restoring preserves unique monster IDs."""
        # Get original IDs
        original_ids = [m.id for m in party_with_monsters.monsters]

        # Save and restore
        save_system.save_game(party_with_monsters)
        save_data = save_system.load_game()

        new_party = Party(max_size=4)
        save_system.restore_party(save_data, new_party, monster_db)

        # Check IDs match
        restored_ids = [m.id for m in new_party.monsters]
        assert restored_ids == original_ids

    def test_restore_preserves_exp_and_hp(
        self, save_system, party_with_monsters, monster_db
    ):
        """Test that exp and current HP are preserved."""
        # Modify monsters
        goblin = party_with_monsters.get(0)
        goblin.gain_exp(50)
        goblin.take_damage(10)

        original_exp = goblin.exp
        original_hp = goblin.current_hp

        # Save and restore
        save_system.save_game(party_with_monsters)
        save_data = save_system.load_game()

        new_party = Party(max_size=4)
        save_system.restore_party(save_data, new_party, monster_db)

        # Check values preserved
        restored_goblin = new_party.get(0)
        assert restored_goblin.exp == original_exp
        assert restored_goblin.current_hp == original_hp
