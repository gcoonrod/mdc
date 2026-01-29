"""Tests for the Party management system."""

import pytest

from mdc.entities.monster import Monster, MonsterData
from mdc.systems.party import Party


class TestParty:
    """Test the Party class."""

    @pytest.fixture
    def test_monsters(self):
        """Create test monsters for party testing."""
        data1 = MonsterData(
            id="m1",
            name="Monster1",
            description="Test",
            base_hp=30,
            base_atk=8,
            base_def=5,
            base_spd=10,
            skills=[],
            capture_rate=0.3,
            rarity="common",
        )
        data2 = MonsterData(
            id="m2",
            name="Monster2",
            description="Test",
            base_hp=40,
            base_atk=10,
            base_def=6,
            base_spd=12,
            skills=[],
            capture_rate=0.3,
            rarity="common",
        )
        data3 = MonsterData(
            id="m3",
            name="Monster3",
            description="Test",
            base_hp=50,
            base_atk=12,
            base_def=8,
            base_spd=14,
            skills=[],
            capture_rate=0.3,
            rarity="common",
        )
        return [
            Monster(data1, nickname="M1"),
            Monster(data2, nickname="M2"),
            Monster(data3, nickname="M3"),
        ]

    def test_party_creation(self):
        """Test creating an empty party."""
        party = Party(max_size=4)
        assert len(party) == 0
        assert party.max_size == 4
        assert party.is_empty()

    def test_party_add_monster(self, test_monsters):
        """Test adding a monster to party."""
        party = Party()
        success = party.add(test_monsters[0])
        assert success is True
        assert len(party) == 1
        assert party.monsters[0] == test_monsters[0]

    def test_party_add_multiple_monsters(self, test_monsters):
        """Test adding multiple monsters."""
        party = Party()
        for monster in test_monsters:
            party.add(monster)
        assert len(party) == 3
        assert party.monsters == test_monsters

    def test_party_full(self, test_monsters):
        """Test party becoming full."""
        party = Party(max_size=2)
        party.add(test_monsters[0])
        assert not party.is_full()
        party.add(test_monsters[1])
        assert party.is_full()

    def test_party_add_when_full(self, test_monsters):
        """Test that adding to full party fails."""
        party = Party(max_size=2)
        party.add(test_monsters[0])
        party.add(test_monsters[1])
        success = party.add(test_monsters[2])
        assert success is False
        assert len(party) == 2

    def test_party_remove_monster(self, test_monsters):
        """Test removing a monster from party."""
        party = Party()
        party.add(test_monsters[0])
        party.add(test_monsters[1])

        removed = party.remove(0)
        assert removed == test_monsters[0]
        assert len(party) == 1
        assert party.monsters[0] == test_monsters[1]

    def test_party_remove_invalid_index(self, test_monsters):
        """Test removing with invalid index."""
        party = Party()
        party.add(test_monsters[0])

        removed = party.remove(5)
        assert removed is None
        assert len(party) == 1

    def test_party_swap_positions(self, test_monsters):
        """Test swapping two monsters."""
        party = Party()
        party.add(test_monsters[0])
        party.add(test_monsters[1])
        party.add(test_monsters[2])

        success = party.swap(0, 2)
        assert success is True
        assert party.monsters[0] == test_monsters[2]
        assert party.monsters[2] == test_monsters[0]

    def test_party_swap_invalid_indices(self, test_monsters):
        """Test swapping with invalid indices."""
        party = Party()
        party.add(test_monsters[0])

        success = party.swap(0, 5)
        assert success is False

    def test_party_get_monster(self, test_monsters):
        """Test getting a monster by index."""
        party = Party()
        party.add(test_monsters[0])
        party.add(test_monsters[1])

        monster = party.get(1)
        assert monster == test_monsters[1]

    def test_party_get_invalid_index(self, test_monsters):
        """Test getting with invalid index."""
        party = Party()
        party.add(test_monsters[0])

        monster = party.get(5)
        assert monster is None

    def test_party_alive_count(self, test_monsters):
        """Test counting alive monsters."""
        party = Party()
        party.add(test_monsters[0])
        party.add(test_monsters[1])

        assert party.alive_count() == 2

        # Kill one
        test_monsters[0].current_hp = 0
        assert party.alive_count() == 1

    def test_party_has_alive_monsters(self, test_monsters):
        """Test checking if party has alive monsters."""
        party = Party()
        party.add(test_monsters[0])

        assert party.has_alive_monsters() is True

        # Kill it
        test_monsters[0].current_hp = 0
        assert party.has_alive_monsters() is False

    def test_party_get_alive_monsters(self, test_monsters):
        """Test getting list of alive monsters."""
        party = Party()
        party.add(test_monsters[0])
        party.add(test_monsters[1])
        party.add(test_monsters[2])

        # Kill middle one
        test_monsters[1].current_hp = 0

        alive = party.get_alive_monsters()
        assert len(alive) == 2
        assert test_monsters[1] not in alive
        assert test_monsters[0] in alive
        assert test_monsters[2] in alive

    def test_party_heal_all_partial(self, test_monsters):
        """Test partially healing all monsters."""
        party = Party()
        test_monsters[0].current_hp = 10
        test_monsters[1].current_hp = 15
        party.add(test_monsters[0])
        party.add(test_monsters[1])

        party.heal_all(5)
        assert test_monsters[0].current_hp == 15
        assert test_monsters[1].current_hp == 20

    def test_party_heal_all_full(self, test_monsters):
        """Test fully healing all monsters."""
        party = Party()
        test_monsters[0].current_hp = 10
        test_monsters[1].current_hp = 15
        party.add(test_monsters[0])
        party.add(test_monsters[1])

        party.heal_all()
        assert test_monsters[0].current_hp == test_monsters[0].stats.max_hp
        assert test_monsters[1].current_hp == test_monsters[1].stats.max_hp

    def test_party_repr(self, test_monsters):
        """Test string representation."""
        party = Party(max_size=4)
        party.add(test_monsters[0])
        party.add(test_monsters[1])

        repr_str = repr(party)
        assert "2/4" in repr_str
        assert "M1" in repr_str
        assert "M2" in repr_str
