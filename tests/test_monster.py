"""Tests for the Monster class and monster system."""

import pytest

from mdc.entities.monster import Monster, MonsterData
from mdc.systems.combat import Stats


class TestMonsterData:
    """Test the MonsterData dataclass."""

    def test_monster_data_creation(self):
        """Test creating monster data."""
        data = MonsterData(
            id="goblin",
            name="Goblin",
            description="A mischievous creature",
            base_hp=30,
            base_atk=8,
            base_def=5,
            base_spd=12,
            skills=["scratch", "taunt"],
            capture_rate=0.4,
            rarity="common",
            growth_rate="medium",
        )
        assert data.id == "goblin"
        assert data.name == "Goblin"
        assert data.base_hp == 30
        assert data.capture_rate == 0.4


class TestMonster:
    """Test the Monster class."""

    @pytest.fixture
    def goblin_data(self):
        """Create test goblin data."""
        return MonsterData(
            id="goblin",
            name="Goblin",
            description="A test creature",
            base_hp=30,
            base_atk=8,
            base_def=5,
            base_spd=12,
            skills=["scratch"],
            capture_rate=0.4,
            rarity="common",
            growth_rate="medium",
        )

    def test_monster_creation_level_1(self, goblin_data):
        """Test creating a level 1 monster."""
        monster = Monster(goblin_data, level=1)
        assert monster.data == goblin_data
        assert monster.level == 1
        assert monster.exp == 0
        assert monster.nickname is None

    def test_monster_creation_with_nickname(self, goblin_data):
        """Test creating a monster with a nickname."""
        monster = Monster(goblin_data, nickname="Gob")
        assert monster.nickname == "Gob"
        assert monster.display_name == "Gob"

    def test_monster_display_name_without_nickname(self, goblin_data):
        """Test display name falls back to species name."""
        monster = Monster(goblin_data)
        assert monster.display_name == "Goblin"

    def test_monster_stats_at_level_1(self, goblin_data):
        """Test that level 1 stats match base stats."""
        monster = Monster(goblin_data, level=1)
        stats = monster.stats
        assert stats.max_hp == 30
        assert stats.atk == 8
        assert stats.defense == 5
        assert stats.spd == 12

    def test_monster_stats_scale_with_level(self, goblin_data):
        """Test that stats increase with level."""
        monster_lv1 = Monster(goblin_data, level=1)
        monster_lv10 = Monster(goblin_data, level=10)

        assert monster_lv10.stats.max_hp > monster_lv1.stats.max_hp
        assert monster_lv10.stats.atk > monster_lv1.stats.atk
        assert monster_lv10.stats.defense > monster_lv1.stats.defense
        assert monster_lv10.stats.spd > monster_lv1.stats.spd

    def test_monster_growth_rate_slow(self):
        """Test slow growth rate."""
        data = MonsterData(
            id="slow",
            name="Slow",
            description="Slow growth",
            base_hp=50,
            base_atk=10,
            base_def=5,
            base_spd=8,
            skills=[],
            capture_rate=0.3,
            rarity="common",
            growth_rate="slow",
        )
        monster_lv1 = Monster(data, level=1)
        monster_lv10 = Monster(data, level=10)

        # Slow growth should have smaller stat gains
        hp_gain = monster_lv10.stats.max_hp - monster_lv1.stats.max_hp
        assert hp_gain < 30  # Less than 60% increase

    def test_monster_growth_rate_fast(self):
        """Test fast growth rate."""
        data = MonsterData(
            id="fast",
            name="Fast",
            description="Fast growth",
            base_hp=50,
            base_atk=10,
            base_def=5,
            base_spd=8,
            skills=[],
            capture_rate=0.3,
            rarity="common",
            growth_rate="fast",
        )
        monster_lv1 = Monster(data, level=1)
        monster_lv10 = Monster(data, level=10)

        # Fast growth should have larger stat gains
        hp_gain = monster_lv10.stats.max_hp - monster_lv1.stats.max_hp
        assert hp_gain > 40  # More than 80% increase

    def test_monster_is_alive(self, goblin_data):
        """Test that monster is alive when HP > 0."""
        monster = Monster(goblin_data)
        assert monster.is_alive is True

    def test_monster_is_dead(self, goblin_data):
        """Test that monster is dead when HP = 0."""
        monster = Monster(goblin_data, current_hp=0)
        assert monster.is_alive is False

    def test_monster_take_damage(self, goblin_data):
        """Test monster taking damage."""
        monster = Monster(goblin_data)
        initial_hp = monster.current_hp
        actual = monster.take_damage(10)
        assert actual == 10
        assert monster.current_hp == initial_hp - 10

    def test_monster_take_lethal_damage(self, goblin_data):
        """Test monster taking lethal damage."""
        monster = Monster(goblin_data, current_hp=5)
        actual = monster.take_damage(20)
        assert actual == 5  # Only dealt 5 damage
        assert monster.current_hp == 0
        assert not monster.is_alive

    def test_monster_heal(self, goblin_data):
        """Test monster healing."""
        monster = Monster(goblin_data, current_hp=10)
        actual = monster.heal(15)
        assert actual == 15
        assert monster.current_hp == 25

    def test_monster_heal_overheal(self, goblin_data):
        """Test healing beyond max HP."""
        monster = Monster(goblin_data, current_hp=25)
        max_hp = monster.stats.max_hp
        actual = monster.heal(20)
        assert actual == (max_hp - 25)
        assert monster.current_hp == max_hp

    def test_monster_gain_exp(self, goblin_data):
        """Test gaining experience."""
        monster = Monster(goblin_data, level=1)
        # Give 5 EXP (need 10 to level up from level 1)
        leveled_up = monster.gain_exp(5)
        assert monster.exp == 5
        assert not leveled_up  # Not enough to level up

    def test_monster_level_up(self, goblin_data):
        """Test leveling up."""
        monster = Monster(goblin_data, level=1)
        old_max_hp = monster.stats.max_hp

        # Gain enough EXP to level up (10 * 1^3 = 10)
        leveled_up = monster.gain_exp(10)

        assert leveled_up is True
        assert monster.level == 2
        assert monster.exp == 0  # EXP reset
        assert monster.stats.max_hp > old_max_hp  # Stats increased
        assert monster.current_hp == monster.stats.max_hp  # Fully healed

    def test_monster_exp_for_next_level(self, goblin_data):
        """Test EXP calculation for next level."""
        monster = Monster(goblin_data, level=1)
        assert monster.exp_for_next_level() == 10  # 10 * 1^3

        monster.level = 2
        assert monster.exp_for_next_level() == 80  # 10 * 2^3

        monster.level = 5
        assert monster.exp_for_next_level() == 1250  # 10 * 5^3

    def test_monster_max_level(self, goblin_data):
        """Test that monsters don't level up beyond 100."""
        monster = Monster(goblin_data, level=100)
        leveled_up = monster.gain_exp(999999)
        assert not leveled_up
        assert monster.level == 100

    def test_monster_to_combatant(self, goblin_data):
        """Test converting monster to combatant."""
        monster = Monster(goblin_data, level=5, nickname="Gob")
        combatant = monster.to_combatant()

        assert combatant.name == "Gob"
        assert combatant.stats.max_hp == monster.stats.max_hp
        assert combatant.stats.atk == monster.stats.atk

    def test_monster_repr(self, goblin_data):
        """Test string representation."""
        monster = Monster(goblin_data, level=5, nickname="Gob")
        repr_str = repr(monster)
        assert "Gob" in repr_str
        assert "Lv5" in repr_str
        assert "HP:" in repr_str
