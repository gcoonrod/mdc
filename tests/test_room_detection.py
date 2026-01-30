"""Tests for room detection and tracking."""

import pytest

from mdc.dungeon.dungeon import ProceduralDungeon
from mdc.dungeon.generator import Room
from mdc.utils.monster_loader import MonsterDatabase


class TestRoomDetection:
    """Test room position detection."""

    @pytest.fixture
    def monster_db(self):
        """Create MonsterDatabase for testing."""
        return MonsterDatabase()

    def test_get_room_at_position_inside_room(self, monster_db):
        """Test get_room_at_position returns room when inside."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # Get first room center
        room = dungeon.rooms[0]
        center_x, center_y = room.center()

        # Convert to pixel coordinates
        pixel_x = center_x * 32  # Assuming TILE.SCALED_SIZE = 32
        pixel_y = center_y * 32

        # Should return room index 0
        result = dungeon.get_room_at_position(pixel_x, pixel_y)
        assert result == 0

    def test_get_room_at_position_outside_rooms(self, monster_db):
        """Test get_room_at_position returns None when in corridor."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # Position in top-left corner (should be wall/corridor, not room)
        pixel_x, pixel_y = 32, 32  # Tile (1, 1)

        result = dungeon.get_room_at_position(pixel_x, pixel_y)
        assert result is None

    def test_get_room_at_position_multiple_rooms(self, monster_db):
        """Test get_room_at_position distinguishes between rooms."""
        dungeon = ProceduralDungeon(
            width=50, height=40, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=123, monster_db=monster_db
        )

        # Check centers of first 3 rooms
        for i in range(min(3, len(dungeon.rooms))):
            room = dungeon.rooms[i]
            center_x, center_y = room.center()
            pixel_x = center_x * 32
            pixel_y = center_y * 32

            result = dungeon.get_room_at_position(pixel_x, pixel_y)
            assert result == i, f"Center of room {i} should return room index {i}"

    def test_get_room_at_position_edge_cases(self, monster_db):
        """Test get_room_at_position at room boundaries."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=999, monster_db=monster_db
        )

        room = dungeon.rooms[0]

        # Top-left corner of room (should be inside)
        tl_x = room.x * 32
        tl_y = room.y * 32
        assert dungeon.get_room_at_position(tl_x, tl_y) == 0

        # Just outside top-left (should be outside)
        outside_x = (room.x - 1) * 32
        outside_y = (room.y - 1) * 32
        assert dungeon.get_room_at_position(outside_x, outside_y) is None

    def test_room_starts_undiscovered(self, monster_db):
        """Test that all rooms start undiscovered."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # All rooms should start undiscovered
        for room_state in dungeon.room_states:
            assert room_state.discovered is False

    def test_discover_room(self, monster_db):
        """Test marking a room as discovered."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # Discover room 0
        dungeon.discover_room(0)

        # Room 0 should be discovered
        assert dungeon.room_states[0].discovered is True

        # Other rooms should remain undiscovered
        for i in range(1, len(dungeon.room_states)):
            assert dungeon.room_states[i].discovered is False

    def test_discover_room_updates_door_state(self, monster_db):
        """Test that discovering room locks its doors if it has monsters."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # Find a non-boss room with doors
        from mdc.dungeon.door import DoorState, DoorType
        room_idx = 0
        room_doors = [d for d in dungeon.doors if d.room_index == room_idx and d.door_type == DoorType.NORMAL]

        # Initially, doors should be CLOSED
        for door in room_doors:
            assert door.state == DoorState.CLOSED

        # Discover the room
        dungeon.discover_room(room_idx)

        # If room has monsters, doors should now be LOCKED
        # (We'll set active_monster_count > 0 manually for this test)
        dungeon.room_states[room_idx].active_monster_count = 2
        dungeon.discover_room(room_idx)  # Call again to update door states

        # Check if doors are locked when room has monsters
        for door in room_doors:
            if dungeon.room_states[room_idx].is_locked():
                assert door.state == DoorState.LOCKED

    def test_discover_invalid_room(self, monster_db):
        """Test discovering invalid room index."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # Should not crash with invalid index
        dungeon.discover_room(-1)  # Negative index
        dungeon.discover_room(999)  # Out of bounds

        # All rooms should remain undiscovered
        for room_state in dungeon.room_states:
            assert room_state.discovered is False
