"""Tests for the combat system."""

import pytest

from mdc.systems.combat import (
    ActionType,
    CombatAction,
    CombatResult,
    Combatant,
    CombatSystem,
    Stats,
)


class TestStats:
    """Test the Stats dataclass."""

    def test_stats_creation(self):
        """Test creating stats with valid values."""
        stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        assert stats.hp == 100
        assert stats.max_hp == 100
        assert stats.atk == 15
        assert stats.defense == 5
        assert stats.spd == 10

    def test_is_alive_when_hp_positive(self):
        """Test that combatant is alive when HP > 0."""
        stats = Stats(hp=50, max_hp=100, atk=10, defense=5, spd=10)
        assert stats.is_alive is True

    def test_is_alive_when_hp_zero(self):
        """Test that combatant is dead when HP = 0."""
        stats = Stats(hp=0, max_hp=100, atk=10, defense=5, spd=10)
        assert stats.is_alive is False

    def test_is_alive_when_hp_negative(self):
        """Test that combatant is dead when HP < 0."""
        stats = Stats(hp=-10, max_hp=100, atk=10, defense=5, spd=10)
        assert stats.is_alive is False

    def test_hp_percent_full(self):
        """Test HP percentage when at full health."""
        stats = Stats(hp=100, max_hp=100, atk=10, defense=5, spd=10)
        assert stats.hp_percent == 1.0

    def test_hp_percent_half(self):
        """Test HP percentage when at half health."""
        stats = Stats(hp=50, max_hp=100, atk=10, defense=5, spd=10)
        assert stats.hp_percent == 0.5

    def test_hp_percent_zero(self):
        """Test HP percentage when at zero health."""
        stats = Stats(hp=0, max_hp=100, atk=10, defense=5, spd=10)
        assert stats.hp_percent == 0.0

    def test_take_damage_normal(self):
        """Test taking damage normally."""
        stats = Stats(hp=100, max_hp=100, atk=10, defense=5, spd=10)
        actual = stats.take_damage(30)
        assert actual == 30
        assert stats.hp == 70

    def test_take_damage_lethal(self):
        """Test taking lethal damage (more than current HP)."""
        stats = Stats(hp=20, max_hp=100, atk=10, defense=5, spd=10)
        actual = stats.take_damage(50)
        assert actual == 20  # Only dealt 20 damage (current HP)
        assert stats.hp == 0  # HP clamped to 0

    def test_take_damage_overkill(self):
        """Test that HP doesn't go below 0."""
        stats = Stats(hp=10, max_hp=100, atk=10, defense=5, spd=10)
        stats.take_damage(100)
        assert stats.hp == 0

    def test_heal_normal(self):
        """Test healing normally."""
        stats = Stats(hp=50, max_hp=100, atk=10, defense=5, spd=10)
        actual = stats.heal(30)
        assert actual == 30
        assert stats.hp == 80

    def test_heal_overheal(self):
        """Test healing beyond max HP."""
        stats = Stats(hp=90, max_hp=100, atk=10, defense=5, spd=10)
        actual = stats.heal(50)
        assert actual == 10  # Only healed 10 (to max)
        assert stats.hp == 100  # HP clamped to max

    def test_heal_at_full(self):
        """Test healing when already at full HP."""
        stats = Stats(hp=100, max_hp=100, atk=10, defense=5, spd=10)
        actual = stats.heal(20)
        assert actual == 0
        assert stats.hp == 100


class TestCombatant:
    """Test the Combatant class."""

    def test_combatant_creation(self):
        """Test creating a combatant."""
        stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        combatant = Combatant("Hero", stats)
        assert combatant.name == "Hero"
        assert combatant.stats == stats
        assert combatant.is_defending is False

    def test_combatant_is_alive(self):
        """Test that combatant is alive when stats HP > 0."""
        stats = Stats(hp=50, max_hp=100, atk=15, defense=5, spd=10)
        combatant = Combatant("Hero", stats)
        assert combatant.is_alive is True

    def test_combatant_is_dead(self):
        """Test that combatant is dead when stats HP = 0."""
        stats = Stats(hp=0, max_hp=100, atk=15, defense=5, spd=10)
        combatant = Combatant("Hero", stats)
        assert combatant.is_alive is False

    def test_combatant_repr(self):
        """Test string representation of combatant."""
        stats = Stats(hp=75, max_hp=100, atk=15, defense=5, spd=10)
        combatant = Combatant("Hero", stats)
        assert "Hero" in repr(combatant)
        assert "75/100" in repr(combatant)
        assert "SPD:10" in repr(combatant)


class TestCombatSystem:
    """Test the CombatSystem class."""

    def test_combat_system_creation(self):
        """Test creating a combat system."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])
        assert len(combat.player_party) == 1
        assert len(combat.enemy_party) == 1
        assert len(combat.turn_queue) == 2

    def test_turn_queue_sorted_by_speed(self):
        """Test that turn queue is sorted by speed (high to low)."""
        fast_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=15)
        fast = Combatant("Fast", fast_stats)

        slow_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=5)
        slow = Combatant("Slow", slow_stats)

        combat = CombatSystem([slow], [fast])
        assert combat.turn_queue[0] == fast  # Fast goes first
        assert combat.turn_queue[1] == slow

    def test_current_combatant_first_turn(self):
        """Test getting the current combatant on first turn."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])
        # Player has higher speed, so goes first
        assert combat.current_combatant == player

    def test_next_turn_advances(self):
        """Test that next_turn advances to next combatant."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])
        assert combat.current_combatant == player
        combat.next_turn()
        assert combat.current_combatant == enemy

    def test_next_turn_rebuilds_queue(self):
        """Test that next_turn rebuilds queue after everyone acts."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])
        # Go through both turns
        combat.next_turn()  # Hero -> Goblin
        combat.next_turn()  # Goblin -> rebuild -> Hero again
        assert combat.current_turn_index == 0
        assert combat.current_combatant == player

    def test_next_turn_clears_defend_status(self):
        """Test that defend status is cleared when queue rebuilds."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])

        # Set defend status
        player.is_defending = True
        enemy.is_defending = True

        # Go through full round
        combat.next_turn()  # Hero -> Goblin
        combat.next_turn()  # Goblin -> rebuild

        # Defend status should be cleared
        assert player.is_defending is False
        assert enemy.is_defending is False

    def test_calculate_damage_basic(self):
        """Test basic damage calculation (ATK - DEF)."""
        attacker_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        attacker = Combatant("Hero", attacker_stats)

        defender_stats = Stats(hp=50, max_hp=50, atk=10, defense=5, spd=8)
        defender = Combatant("Goblin", defender_stats)

        combat = CombatSystem([attacker], [defender])
        damage = combat.calculate_damage(attacker, defender)
        assert damage == 10  # 15 ATK - 5 DEF = 10

    def test_calculate_damage_minimum(self):
        """Test that damage has a minimum value."""
        # Attacker with low attack vs high defense
        attacker_stats = Stats(hp=100, max_hp=100, atk=5, defense=5, spd=10)
        attacker = Combatant("Weak", attacker_stats)

        defender_stats = Stats(hp=50, max_hp=50, atk=10, defense=20, spd=8)
        defender = Combatant("Tank", defender_stats)

        combat = CombatSystem([attacker], [defender])
        damage = combat.calculate_damage(attacker, defender)
        # 5 ATK - 20 DEF = -15, but minimum damage should apply
        from mdc.config import COMBAT

        assert damage == COMBAT.MIN_DAMAGE

    def test_calculate_damage_defending(self):
        """Test that defending halves damage."""
        attacker_stats = Stats(hp=100, max_hp=100, atk=20, defense=5, spd=10)
        attacker = Combatant("Hero", attacker_stats)

        defender_stats = Stats(hp=50, max_hp=50, atk=10, defense=5, spd=8)
        defender = Combatant("Goblin", defender_stats)
        defender.is_defending = True

        combat = CombatSystem([attacker], [defender])
        damage = combat.calculate_damage(attacker, defender)
        # 20 ATK - 5 DEF = 15, halved = 7 (integer division)
        assert damage == 7

    def test_execute_attack_success(self):
        """Test executing an attack action successfully."""
        attacker_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        attacker = Combatant("Hero", attacker_stats)

        defender_stats = Stats(hp=50, max_hp=50, atk=10, defense=5, spd=8)
        defender = Combatant("Goblin", defender_stats)

        combat = CombatSystem([attacker], [defender])

        action = CombatAction(ActionType.ATTACK, attacker, defender)
        result = combat.execute_action(action)

        assert result.success is True
        assert result.damage == 10  # 15 ATK - 5 DEF
        assert defender.stats.hp == 40  # 50 - 10
        assert "attacks" in result.message.lower()

    def test_execute_attack_lethal(self):
        """Test executing a lethal attack."""
        attacker_stats = Stats(hp=100, max_hp=100, atk=100, defense=5, spd=10)
        attacker = Combatant("Hero", attacker_stats)

        defender_stats = Stats(hp=10, max_hp=50, atk=10, defense=5, spd=8)
        defender = Combatant("Goblin", defender_stats)

        combat = CombatSystem([attacker], [defender])

        action = CombatAction(ActionType.ATTACK, attacker, defender)
        result = combat.execute_action(action)

        assert result.success is True
        assert defender.stats.hp == 0
        assert not defender.is_alive
        assert "defeated" in result.message.lower()

    def test_execute_attack_invalid_target(self):
        """Test executing attack with invalid target."""
        attacker_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        attacker = Combatant("Hero", attacker_stats)

        combat = CombatSystem([attacker], [])

        action = CombatAction(ActionType.ATTACK, attacker, None)
        result = combat.execute_action(action)

        assert result.success is False
        assert "invalid target" in result.message.lower()

    def test_execute_defend(self):
        """Test executing a defend action."""
        defender_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        defender = Combatant("Hero", defender_stats)

        combat = CombatSystem([defender], [])

        action = CombatAction(ActionType.DEFEND, defender)
        result = combat.execute_action(action)

        assert result.success is True
        assert defender.is_defending is True
        assert "defensive" in result.message.lower()

    def test_is_battle_over_player_victory(self):
        """Test battle over detection when all enemies defeated."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=0, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])
        is_over, winner = combat.is_battle_over()

        assert is_over is True
        assert winner == "player"

    def test_is_battle_over_enemy_victory(self):
        """Test battle over detection when all players defeated."""
        player_stats = Stats(hp=0, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])
        is_over, winner = combat.is_battle_over()

        assert is_over is True
        assert winner == "enemy"

    def test_is_battle_over_ongoing(self):
        """Test battle over detection when battle is still ongoing."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        combat = CombatSystem([player], [enemy])
        is_over, winner = combat.is_battle_over()

        assert is_over is False
        assert winner is None

    def test_dead_combatants_excluded_from_queue(self):
        """Test that dead combatants are excluded from turn queue."""
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        enemy1_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=12)
        enemy1 = Combatant("Goblin1", enemy1_stats)

        enemy2_stats = Stats(hp=0, max_hp=50, atk=10, defense=3, spd=15)
        enemy2 = Combatant("DeadGoblin", enemy2_stats)

        combat = CombatSystem([player], [enemy1, enemy2])

        # Dead enemy should not be in queue
        assert len(combat.turn_queue) == 2  # Only alive combatants
        assert enemy2 not in combat.turn_queue
        assert enemy1 in combat.turn_queue
        assert player in combat.turn_queue
