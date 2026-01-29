"""Tests for the monster capture system."""

import random

import pytest

from mdc.entities.monster import Monster, MonsterData
from mdc.systems.capture import CaptureResult, CaptureSystem


class TestCaptureSystem:
    """Test the CaptureSystem class."""

    @pytest.fixture
    def test_monster_data(self):
        """Create test monster data with known capture rate."""
        return MonsterData(
            id="test",
            name="Test Monster",
            description="For testing",
            base_hp=50,
            base_atk=10,
            base_def=5,
            base_spd=8,
            skills=[],
            capture_rate=0.4,  # 40% base rate
            rarity="common",
        )

    def test_calculate_capture_chance_full_hp(self, test_monster_data):
        """Test capture chance at full HP."""
        monster = Monster(test_monster_data)
        chance = CaptureSystem.calculate_capture_chance(monster, 1.0)

        # At 100% HP: chance = 0.4 * (1 - 1.0 * 0.5) = 0.4 * 0.5 = 0.2
        assert chance == pytest.approx(0.2, abs=0.01)

    def test_calculate_capture_chance_half_hp(self, test_monster_data):
        """Test capture chance at half HP."""
        monster = Monster(test_monster_data)
        chance = CaptureSystem.calculate_capture_chance(monster, 0.5)

        # At 50% HP: chance = 0.4 * (1 - 0.5 * 0.5) = 0.4 * 0.75 = 0.3
        assert chance == pytest.approx(0.3, abs=0.01)

    def test_calculate_capture_chance_low_hp(self, test_monster_data):
        """Test capture chance at low HP."""
        monster = Monster(test_monster_data)
        chance = CaptureSystem.calculate_capture_chance(monster, 0.1)

        # At 10% HP: chance = 0.4 * (1 - 0.1 * 0.5) = 0.4 * 0.95 = 0.38
        assert chance == pytest.approx(0.38, abs=0.01)

    def test_calculate_capture_chance_zero_hp(self, test_monster_data):
        """Test capture chance at 0 HP."""
        monster = Monster(test_monster_data)
        chance = CaptureSystem.calculate_capture_chance(monster, 0.0)

        # At 0% HP: chance = 0.4 * 1.0 = 0.4
        assert chance == pytest.approx(0.4, abs=0.01)

    def test_capture_chance_capped_at_100_percent(self):
        """Test that capture chance never exceeds 100%."""
        data = MonsterData(
            id="easy",
            name="Easy Capture",
            description="Very easy to catch",
            base_hp=50,
            base_atk=10,
            base_def=5,
            base_spd=8,
            skills=[],
            capture_rate=0.9,  # 90% base rate
            rarity="common",
        )
        monster = Monster(data)
        chance = CaptureSystem.calculate_capture_chance(monster, 0.0)

        # Should be capped at 1.0
        assert chance <= 1.0

    def test_attempt_capture_returns_success_and_chance(self, test_monster_data):
        """Test that attempt_capture returns (success, chance) tuple."""
        monster = Monster(test_monster_data)
        success, chance = CaptureSystem.attempt_capture(monster, 0.5)

        assert isinstance(success, bool)
        assert isinstance(chance, float)
        assert 0.0 <= chance <= 1.0

    def test_attempt_capture_deterministic_success(self, test_monster_data):
        """Test capture succeeds with deterministic random."""
        monster = Monster(test_monster_data)

        # Set random seed for deterministic test
        random.seed(42)

        # Run multiple attempts and check some succeed
        successes = 0
        for _ in range(100):
            success, _ = CaptureSystem.attempt_capture(monster, 0.0)
            if success:
                successes += 1

        # With 40% chance and 100 attempts, expect roughly 40 successes
        # Allow wide margin for randomness
        assert 20 < successes < 60

    def test_get_capture_difficulty_easy(self):
        """Test difficulty rating for easy captures."""
        difficulty = CaptureSystem.get_capture_difficulty(0.5)
        assert difficulty == "Easy"

    def test_get_capture_difficulty_medium(self):
        """Test difficulty rating for medium captures."""
        difficulty = CaptureSystem.get_capture_difficulty(0.3)
        assert difficulty == "Medium"

    def test_get_capture_difficulty_hard(self):
        """Test difficulty rating for hard captures."""
        difficulty = CaptureSystem.get_capture_difficulty(0.2)
        assert difficulty == "Hard"

    def test_get_capture_difficulty_very_hard(self):
        """Test difficulty rating for very hard captures."""
        difficulty = CaptureSystem.get_capture_difficulty(0.05)
        assert difficulty == "Very Hard"


class TestCaptureResult:
    """Test the CaptureResult class."""

    def test_capture_result_success(self):
        """Test creating a successful capture result."""
        data = MonsterData(
            id="test",
            name="Test",
            description="Test",
            base_hp=50,
            base_atk=10,
            base_def=5,
            base_spd=8,
            skills=[],
            capture_rate=0.3,
            rarity="common",
        )
        monster = Monster(data)
        result = CaptureResult(
            success=True,
            monster=monster,
            chance=0.3,
            message="Captured!",
        )

        assert result.success is True
        assert result.monster == monster
        assert result.chance == 0.3
        assert result.message == "Captured!"

    def test_capture_result_failure(self):
        """Test creating a failed capture result."""
        result = CaptureResult(
            success=False,
            monster=None,
            chance=0.2,
            message="Failed to capture!",
        )

        assert result.success is False
        assert result.monster is None
        assert result.chance == 0.2

    def test_capture_result_repr(self):
        """Test string representation."""
        result = CaptureResult(
            success=True,
            monster=None,
            chance=0.35,
            message="Test",
        )

        repr_str = repr(result)
        assert "Success" in repr_str
        assert "35" in repr_str  # 35% chance
