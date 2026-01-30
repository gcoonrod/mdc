"""Tests for monster defeat and room clearing logic."""

import pytest

from mdc.dungeon.dungeon import ProceduralDungeon
from mdc.utils.monster_loader import MonsterDatabase


class TestMonsterDefeat:
    """Test monster defeat tracking and room clearing."""

    @pytest.fixture
    def monster_db(self):
        """Create MonsterDatabase for testing."""
        return MonsterDatabase()

    def test_monsters_assigned_to_rooms(self, monster_db):
        """Test that monsters are assigned to specific rooms."""
        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=8,
            min_room_size=5, max_room_size=10,
            floor_num=5, seed=42, monster_db=monster_db
        )

        # Should have monster_room_map
        assert hasattr(dungeon, 'monster_room_map')
        assert isinstance(dungeon.monster_room_map, dict)

        # Each monster should be assigned to a room
        for monster in dungeon.monsters:
            monster_id = id(monster)  # Use object id as unique identifier
            assert monster_id in dungeon.monster_room_map
            room_idx = dungeon.monster_room_map[monster_id]
            assert 0 <= room_idx < len(dungeon.rooms)

    def test_room_active_monster_count(self, monster_db):
        """Test that room_states have correct active_monster_count."""
        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=8,
            min_room_size=5, max_room_size=10,
            floor_num=5, seed=123, monster_db=monster_db
        )

        # Count monsters per room
        monsters_per_room = {}
        for monster in dungeon.monsters:
            monster_id = id(monster)
            room_idx = dungeon.monster_room_map[monster_id]
            monsters_per_room[room_idx] = monsters_per_room.get(room_idx, 0) + 1

        # Verify room_states have correct counts
        for room_idx, count in monsters_per_room.items():
            assert dungeon.room_states[room_idx].active_monster_count == count

    def test_on_monster_defeated_decrements_count(self, monster_db):
        """Test that defeating a monster decrements room's active count."""
        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=5, seed=456, monster_db=monster_db
        )

        # Find a room with monsters
        room_with_monsters = None
        for idx, state in enumerate(dungeon.room_states):
            if state.active_monster_count > 0:
                room_with_monsters = idx
                initial_count = state.active_monster_count
                break

        assert room_with_monsters is not None, "Test needs a room with monsters"

        # Find a monster in that room
        monster_in_room = None
        for monster in dungeon.monsters:
            if dungeon.monster_room_map[id(monster)] == room_with_monsters:
                monster_in_room = monster
                break

        assert monster_in_room is not None

        # Defeat the monster
        dungeon.on_monster_defeated(monster_in_room)

        # Count should be decremented
        assert dungeon.room_states[room_with_monsters].active_monster_count == initial_count - 1

    def test_on_monster_defeated_unlocks_when_cleared(self, monster_db):
        """Test that defeating last monster unlocks doors."""
        from mdc.dungeon.door import DoorState, DoorType

        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=3, seed=789, monster_db=monster_db
        )

        # Find a room with exactly 1 monster
        room_with_one_monster = None
        for idx, state in enumerate(dungeon.room_states):
            if state.active_monster_count == 1 and not state.has_boss:
                room_with_one_monster = idx
                break

        if room_with_one_monster is not None:
            # Discover the room (locks doors)
            dungeon.on_room_entry(room_with_one_monster)

            # Doors should be locked
            room_doors = [d for d in dungeon.doors if d.room_index == room_with_one_monster and d.door_type == DoorType.NORMAL]
            for door in room_doors:
                assert door.state == DoorState.LOCKED

            # Find the monster in that room
            monster_in_room = None
            for monster in dungeon.monsters:
                if dungeon.monster_room_map[id(monster)] == room_with_one_monster:
                    monster_in_room = monster
                    break

            # Defeat the monster
            dungeon.on_monster_defeated(monster_in_room)

            # Room should be cleared
            assert dungeon.room_states[room_with_one_monster].cleared
            assert dungeon.room_states[room_with_one_monster].active_monster_count == 0

            # Doors should be unlocked
            for door in room_doors:
                assert door.state == DoorState.OPEN

    def test_on_monster_defeated_marks_room_cleared(self, monster_db):
        """Test that clearing all monsters marks room as cleared."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=8,
            floor_num=2, seed=999, monster_db=monster_db
        )

        # Find a room with monsters
        room_with_monsters = None
        for idx, state in enumerate(dungeon.room_states):
            if state.active_monster_count > 0 and not state.has_boss:
                room_with_monsters = idx
                break

        if room_with_monsters is not None:
            # Defeat all monsters in the room
            monsters_in_room = [
                m for m in dungeon.monsters
                if dungeon.monster_room_map[id(m)] == room_with_monsters
            ]

            for monster in monsters_in_room:
                dungeon.on_monster_defeated(monster)

            # Room should be cleared
            assert dungeon.room_states[room_with_monsters].cleared
            assert dungeon.room_states[room_with_monsters].active_monster_count == 0

    def test_boss_door_unlocks_when_all_rooms_cleared(self, monster_db):
        """Test that boss door unlocks when all non-boss rooms are cleared."""
        from mdc.dungeon.door import DoorState, DoorType

        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=2, seed=12345, monster_db=monster_db
        )

        # Get boss room index and doors
        boss_room_idx = len(dungeon.rooms) - 1
        boss_doors = [d for d in dungeon.doors if d.room_index == boss_room_idx]

        # Boss doors should be locked initially
        for door in boss_doors:
            assert door.door_type == DoorType.BOSS
            assert door.state == DoorState.LOCKED

        # Clear all non-boss rooms by defeating their monsters
        for room_idx in range(len(dungeon.rooms) - 1):  # Exclude boss room
            monsters_in_room = [
                m for m in dungeon.monsters
                if dungeon.monster_room_map.get(id(m)) == room_idx
            ]

            for monster in monsters_in_room:
                dungeon.on_monster_defeated(monster)

        # Now boss doors should be unlocked
        for door in boss_doors:
            assert door.state == DoorState.OPEN
