"""Tests for room detection and tracking."""

import pytest

from mdc.dungeon.dungeon import ProceduralDungeon
from mdc.dungeon.door import DoorState, DoorType
from mdc.dungeon.generator import TileType
from mdc.utils.monster_loader import MonsterDatabase


class TestRoomDetection:
    """Test room position detection and tracking."""

    @pytest.fixture
    def monster_db(self):
        """Create MonsterDatabase for testing."""
        return MonsterDatabase()

    def test_update_current_room_in_room(self, monster_db):
        """Test detecting when player enters a room."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=2222, monster_db=monster_db
        )

        # Get center of room 1 in pixel coords
        room = dungeon.rooms[1]
        center_x, center_y = room.center()
        pixel_x, pixel_y = center_x * 32, center_y * 32

        # Update current room
        room_idx = dungeon.update_current_room((pixel_x, pixel_y))

        assert room_idx == 1

    def test_update_current_room_in_corridor(self, monster_db):
        """Test detecting when player is in corridor."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=3333, monster_db=monster_db
        )

        # Find a corridor tile (floor but not in any room)
        corridor_pos = None
        for y in range(dungeon.height):
            for x in range(dungeon.width):
                if dungeon.tiles[y][x] == TileType.FLOOR:
                    # Check if in any room
                    in_room = any(room.contains_point(x, y) for room in dungeon.rooms)
                    if not in_room:
                        corridor_pos = (x * 32, y * 32)
                        break
            if corridor_pos:
                break

        if corridor_pos:
            room_idx = dungeon.update_current_room(corridor_pos)
            assert room_idx is None

    def test_on_room_entry_marks_discovered(self, monster_db):
        """Test that entering room marks it as discovered."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=4444, monster_db=monster_db
        )

        # Room 1 should not be discovered initially
        assert not dungeon.room_states[1].discovered
        assert 1 not in dungeon.discovered_rooms

        # Enter room 1
        dungeon.on_room_entry(1)

        # Should now be discovered
        assert dungeon.room_states[1].discovered
        assert 1 in dungeon.discovered_rooms
        assert dungeon.current_room == 1

    def test_on_room_entry_locks_if_monsters(self, monster_db):
        """Test that entering room with monsters locks doors."""
        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=5, seed=5555, monster_db=monster_db
        )

        # Find a room with monsters (not boss room)
        room_with_monsters = None
        for idx, state in enumerate(dungeon.room_states):
            if state.active_monster_count > 0 and not state.has_boss:
                room_with_monsters = idx
                break

        if room_with_monsters is not None:
            # Get doors to this room
            room_doors = [d for d in dungeon.doors if d.room_index == room_with_monsters]

            # Doors should start CLOSED
            for door in room_doors:
                assert door.state == DoorState.CLOSED

            # Enter room
            dungeon.on_room_entry(room_with_monsters)

            # Doors should now be LOCKED
            for door in room_doors:
                assert door.state == DoorState.LOCKED

    def test_unlock_room_doors(self, monster_db):
        """Test unlocking room doors."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=6666, monster_db=monster_db
        )

        # Lock doors to room 0
        dungeon._lock_room_doors(0)

        # Verify locked
        room_doors = [d for d in dungeon.doors if d.room_index == 0]
        for door in room_doors:
            if door.door_type != DoorType.BOSS:
                assert door.state == DoorState.LOCKED

        # Unlock doors
        dungeon._unlock_room_doors(0)

        # Verify unlocked
        for door in room_doors:
            if door.door_type != DoorType.BOSS:
                assert door.state == DoorState.OPEN

    def test_boss_doors_not_affected_by_lock_unlock(self, monster_db):
        """Test that boss doors remain locked when using lock/unlock helpers."""
        dungeon = ProceduralDungeon(
            width=50, height=40, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=7777, monster_db=monster_db
        )

        # Get boss room index
        boss_room_idx = len(dungeon.rooms) - 1

        # Boss doors should be locked initially
        boss_doors = [d for d in dungeon.doors if d.room_index == boss_room_idx]
        for door in boss_doors:
            assert door.state == DoorState.LOCKED

        # Try to unlock - should have no effect
        dungeon._unlock_room_doors(boss_room_idx)

        # Boss doors should still be locked
        for door in boss_doors:
            assert door.state == DoorState.LOCKED
