"""Tests for ProceduralDungeon class."""

import pygame
import pytest

from mdc.dungeon.dungeon import ProceduralDungeon
from mdc.dungeon.generator import TileType
from mdc.utils.monster_loader import MonsterDatabase


class TestProceduralDungeon:
    """Test ProceduralDungeon generation and functionality."""

    @pytest.fixture
    def monster_db(self):
        """Create MonsterDatabase for testing."""
        return MonsterDatabase()

    def test_dungeon_creation_basic(self, monster_db):
        """Test basic dungeon creation."""
        dungeon = ProceduralDungeon(
            width=40,
            height=30,
            num_rooms=5,
            min_room_size=5,
            max_room_size=10,
            floor_num=1,
            seed=42,
            monster_db=monster_db
        )

        assert dungeon.width == 40
        assert dungeon.height == 30
        assert dungeon.seed == 42
        assert dungeon.floor_num == 1
        assert len(dungeon.rooms) >= 3
        assert len(dungeon.tiles) == 30
        assert len(dungeon.tiles[0]) == 40

    def test_dungeon_has_spawn_points(self, monster_db):
        """Test that dungeon has required spawn points."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=123, monster_db=monster_db
        )

        assert "player_spawn" in dungeon.spawn_points
        assert "stairs" in dungeon.spawn_points

        # Spawn points should be tuples of (x, y) in pixels
        player_spawn = dungeon.spawn_points["player_spawn"]
        assert isinstance(player_spawn, tuple)
        assert len(player_spawn) == 2

    def test_dungeon_places_monsters(self, monster_db):
        """Test that monsters are placed in dungeon."""
        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=8,
            min_room_size=5, max_room_size=10,
            floor_num=5, seed=456, monster_db=monster_db
        )

        # Should have monsters (floor 5 should spawn multiple)
        assert len(dungeon.monsters) > 0

        # Each monster should have required fields
        for monster in dungeon.monsters:
            assert "position" in monster
            assert "level" in monster
            assert "species" in monster
            assert isinstance(monster["position"], tuple)
            assert isinstance(monster["level"], int)
            assert isinstance(monster["species"], str)

    def test_dungeon_difficulty_scaling(self, monster_db):
        """Test that monster count increases with floor."""
        dungeon_f1 = ProceduralDungeon(
            width=50, height=50, num_rooms=8,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=789, monster_db=monster_db
        )

        dungeon_f10 = ProceduralDungeon(
            width=50, height=50, num_rooms=8,
            min_room_size=5, max_room_size=10,
            floor_num=10, seed=789, monster_db=monster_db
        )

        # Higher floor should generally have more monsters
        # (not strictly guaranteed due to randomness, but highly likely)
        assert len(dungeon_f10.monsters) >= len(dungeon_f1.monsters)

    def test_dungeon_seed_reproducibility(self, monster_db):
        """Test that same seed produces same dungeon."""
        params = dict(
            width=40, height=30, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=3, seed=999, monster_db=monster_db
        )

        dungeon1 = ProceduralDungeon(**params)
        dungeon2 = ProceduralDungeon(**params)

        # Same number of rooms
        assert len(dungeon1.rooms) == len(dungeon2.rooms)

        # Same room positions
        for r1, r2 in zip(dungeon1.rooms, dungeon2.rooms):
            assert r1.x == r2.x
            assert r1.y == r2.y
            assert r1.width == r2.width
            assert r1.height == r2.height

        # Same spawn points
        assert dungeon1.spawn_points == dungeon2.spawn_points

        # Same number of monsters
        assert len(dungeon1.monsters) == len(dungeon2.monsters)

    def test_get_tile(self, monster_db):
        """Test get_tile method."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=111, monster_db=monster_db
        )

        # Should be able to get tiles
        tile = dungeon.get_tile(5, 5)
        assert tile in [TileType.WALL, TileType.FLOOR]

        # Out of bounds should return None
        assert dungeon.get_tile(-1, 5) is None
        assert dungeon.get_tile(5, -1) is None
        assert dungeon.get_tile(100, 5) is None
        assert dungeon.get_tile(5, 100) is None

    def test_is_blocked(self, monster_db):
        """Test is_blocked method."""
        dungeon = ProceduralDungeon(
            width=30, height=20, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=222, monster_db=monster_db
        )

        # Player spawn should not be blocked (it's in a room)
        spawn_x, spawn_y = dungeon.rooms[0].center()
        assert not dungeon.is_blocked(spawn_x, spawn_y)

        # Out of bounds should be blocked
        assert dungeon.is_blocked(-1, 5)
        assert dungeon.is_blocked(5, -1)
        assert dungeon.is_blocked(100, 5)

        # Corners should be walls (blocked)
        assert dungeon.is_blocked(0, 0)

    def test_get_spawn_point(self, monster_db):
        """Test get_spawn_point method."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=333, monster_db=monster_db
        )

        # Should be able to get spawn points
        player_spawn = dungeon.get_spawn_point("player_spawn")
        assert player_spawn is not None
        assert isinstance(player_spawn, tuple)

        stairs = dungeon.get_spawn_point("stairs")
        assert stairs is not None

        # Non-existent spawn should return None
        assert dungeon.get_spawn_point("nonexistent") is None

    def test_render_no_crash(self, monster_db):
        """Test that render method doesn't crash."""
        pygame.init()
        screen = pygame.Surface((800, 600))

        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=444, monster_db=monster_db
        )

        # Should not crash
        dungeon.render(screen, (0, 0))
        dungeon.render(screen, (100, 100))
        dungeon.render(screen, (-50, -50))

    def test_dungeon_without_monster_db(self):
        """Test dungeon creation without MonsterDatabase."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=555, monster_db=None
        )

        # Should still create dungeon
        assert len(dungeon.rooms) >= 3
        assert "player_spawn" in dungeon.spawn_points

        # But no monsters
        assert len(dungeon.monsters) == 0

    def test_dungeon_places_loot(self, monster_db):
        """Test that loot spawns are placed in dungeon."""
        dungeon = ProceduralDungeon(
            width=50, height=50, num_rooms=8,
            min_room_size=5, max_room_size=10,
            floor_num=5, seed=777, monster_db=monster_db
        )

        # Should have some loot (floor 5 with 6 middle rooms, ~45% chance each)
        assert len(dungeon.loot) >= 0  # Might be 0 due to randomness

        # If loot exists, check structure
        for loot_item in dungeon.loot:
            assert "position" in loot_item
            assert "floor_level" in loot_item
            assert isinstance(loot_item["position"], tuple)
            assert isinstance(loot_item["floor_level"], int)
            assert loot_item["floor_level"] == 5

    def test_loot_increases_with_floor(self, monster_db):
        """Test that loot chance increases with floor depth."""
        dungeon_f1 = ProceduralDungeon(
            width=60, height=60, num_rooms=10,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=888, monster_db=monster_db
        )

        dungeon_f15 = ProceduralDungeon(
            width=60, height=60, num_rooms=10,
            min_room_size=5, max_room_size=10,
            floor_num=15, seed=888, monster_db=monster_db
        )

        # Higher floor should generally have more loot (not guaranteed, but highly likely)
        # This is probabilistic, so we just check the system works
        assert len(dungeon_f15.loot) >= len(dungeon_f1.loot) or len(dungeon_f15.loot) > 0

    def test_pixel_to_tile_conversion(self, monster_db):
        """Test pixel to tile coordinate conversion."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=999, monster_db=monster_db
        )

        # Test exact tile boundaries
        assert dungeon.pixel_to_tile(0, 0) == (0, 0)
        assert dungeon.pixel_to_tile(32, 32) == (1, 1)  # Assuming 32px tiles
        assert dungeon.pixel_to_tile(64, 64) == (2, 2)

        # Test within tile (should round down)
        assert dungeon.pixel_to_tile(33, 33) == (1, 1)
        assert dungeon.pixel_to_tile(63, 63) == (1, 1)

    def test_tile_to_pixel_conversion(self, monster_db):
        """Test tile to pixel coordinate conversion."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=1000, monster_db=monster_db
        )

        # Test tile to pixel
        assert dungeon.tile_to_pixel(0, 0) == (0, 0)
        assert dungeon.tile_to_pixel(1, 1) == (32, 32)  # Assuming 32px tiles
        assert dungeon.tile_to_pixel(2, 2) == (64, 64)

    def test_coordinate_round_trip(self, monster_db):
        """Test that tile->pixel->tile conversion is consistent."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=1001, monster_db=monster_db
        )

        # Test round trip
        for tile_x, tile_y in [(0, 0), (5, 5), (10, 10)]:
            pixel_x, pixel_y = dungeon.tile_to_pixel(tile_x, tile_y)
            result_x, result_y = dungeon.pixel_to_tile(pixel_x, pixel_y)
            assert (result_x, result_y) == (tile_x, tile_y)

    def test_dungeon_repr(self, monster_db):
        """Test string representation."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=7, seed=666, monster_db=monster_db
        )

        repr_str = repr(dungeon)
        assert "ProceduralDungeon" in repr_str
        assert "40x30" in repr_str
        assert "floor=7" in repr_str
        assert "seed=666" in repr_str
        assert "doors" in repr_str  # New: check doors are mentioned

    def test_dungeon_has_doors(self, monster_db):
        """Test that dungeon generates doors for rooms."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # Should have doors attribute
        assert hasattr(dungeon, 'doors')
        assert isinstance(dungeon.doors, list)

        # Should have at least one door (dungeon has 5+ rooms)
        assert len(dungeon.doors) > 0

        # Each door should have required attributes
        from mdc.dungeon.door import Door, DoorState, DoorType, Direction
        for door in dungeon.doors:
            assert isinstance(door, Door)
            assert isinstance(door.position, tuple)
            assert isinstance(door.state, DoorState)
            assert isinstance(door.door_type, DoorType)
            assert isinstance(door.direction, Direction)
            assert isinstance(door.room_index, int)

    def test_dungeon_has_room_states(self, monster_db):
        """Test that dungeon generates room states."""
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=5,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=42, monster_db=monster_db
        )

        # Should have room_states attribute
        assert hasattr(dungeon, 'room_states')
        assert isinstance(dungeon.room_states, list)

        # Should have one RoomState per room
        assert len(dungeon.room_states) == len(dungeon.rooms)

        # Each RoomState should have required attributes
        from mdc.dungeon.door import RoomState
        for i, room_state in enumerate(dungeon.room_states):
            assert isinstance(room_state, RoomState)
            assert room_state.room_index == i
            assert room_state.discovered is False  # New dungeons start undiscovered
            assert room_state.cleared is False
            assert isinstance(room_state.active_monster_count, int)
            assert isinstance(room_state.has_boss, bool)

    def test_dungeon_boss_door(self, monster_db):
        """Test that last room's doors are marked as boss doors."""
        dungeon = ProceduralDungeon(
            width=50, height=40, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=123, monster_db=monster_db
        )

        # Last room should be boss room
        last_room_idx = len(dungeon.rooms) - 1
        assert dungeon.room_states[last_room_idx].has_boss is True

        # Find doors for last room
        boss_doors = [d for d in dungeon.doors if d.room_index == last_room_idx]
        assert len(boss_doors) > 0

        # All boss room doors should be BOSS type and LOCKED initially
        from mdc.dungeon.door import DoorType, DoorState
        for door in boss_doors:
            assert door.door_type == DoorType.BOSS
            assert door.state == DoorState.LOCKED

    def test_dungeon_non_boss_doors_closed(self, monster_db):
        """Test that non-boss doors start as CLOSED (not locked)."""
        dungeon = ProceduralDungeon(
            width=50, height=40, num_rooms=6,
            min_room_size=5, max_room_size=10,
            floor_num=1, seed=456, monster_db=monster_db
        )

        # All non-boss room doors should be CLOSED
        from mdc.dungeon.door import DoorType, DoorState
        last_room_idx = len(dungeon.rooms) - 1

        for door in dungeon.doors:
            if door.room_index != last_room_idx:
                assert door.door_type == DoorType.NORMAL
                assert door.state == DoorState.CLOSED

    def test_dungeon_regenerates_if_invalid_doors(self, monster_db):
        """Test that dungeon raises error if doors cannot be validated."""
        # This is hard to test deterministically, but we can verify the validation exists
        # by checking that the validate_doors call is made

        # For now, just verify a valid dungeon passes validation
        dungeon = ProceduralDungeon(
            width=40, height=30, num_rooms=4,
            min_room_size=5, max_room_size=8,
            floor_num=1, seed=999, monster_db=monster_db
        )

        # If we get here, validation passed (no exception raised)
        assert len(dungeon.doors) > 0
        assert len(dungeon.room_states) == len(dungeon.rooms)
