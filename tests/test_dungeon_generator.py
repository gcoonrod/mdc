"""Tests for dungeon generation algorithms."""

import pytest

from mdc.dungeon.generator import (
    DungeonGenerationError,
    DungeonGenerator,
    Room,
    TileType,
)


class TestRoom:
    """Test Room dataclass functionality."""

    def test_room_creation(self):
        """Test creating a room."""
        room = Room(x=5, y=10, width=8, height=6)
        assert room.x == 5
        assert room.y == 10
        assert room.width == 8
        assert room.height == 6

    def test_room_center(self):
        """Test room center calculation."""
        room = Room(x=0, y=0, width=10, height=10)
        assert room.center() == (5, 5)

        room = Room(x=10, y=20, width=6, height=8)
        assert room.center() == (13, 24)

    def test_room_overlaps_true(self):
        """Test room overlap detection - overlapping rooms."""
        room_a = Room(x=0, y=0, width=10, height=10)
        room_b = Room(x=5, y=5, width=10, height=10)
        assert room_a.overlaps(room_b)
        assert room_b.overlaps(room_a)  # Symmetric

    def test_room_overlaps_false(self):
        """Test room overlap detection - non-overlapping rooms."""
        room_a = Room(x=0, y=0, width=10, height=10)
        room_b = Room(x=15, y=15, width=10, height=10)
        assert not room_a.overlaps(room_b)
        assert not room_b.overlaps(room_a)

    def test_room_overlaps_adjacent(self):
        """Test room overlap - adjacent rooms (touching edges)."""
        room_a = Room(x=0, y=0, width=10, height=10)
        room_b = Room(x=10, y=0, width=10, height=10)
        # Adjacent rooms don't overlap (touching is not overlapping)
        assert not room_a.overlaps(room_b)

    def test_room_overlaps_with_buffer(self):
        """Test room overlap with buffer."""
        room_a = Room(x=0, y=0, width=10, height=10)
        room_b = Room(x=12, y=0, width=10, height=10)

        # Without buffer: don't overlap
        assert not room_a.overlaps(room_b, buffer=0)

        # With buffer=3: overlap (12 < 10 + 3)
        assert room_a.overlaps(room_b, buffer=3)

    def test_room_contains_point(self):
        """Test point containment check."""
        room = Room(x=10, y=10, width=5, height=5)

        # Inside
        assert room.contains_point(12, 12)
        assert room.contains_point(10, 10)  # Edge

        # Outside
        assert not room.contains_point(9, 12)
        assert not room.contains_point(15, 12)  # Just outside right edge
        assert not room.contains_point(12, 15)  # Just outside bottom edge

    def test_room_repr(self):
        """Test room string representation."""
        room = Room(x=5, y=10, width=8, height=6)
        assert "Room" in repr(room)
        assert "x=5" in repr(room)


class TestDungeonGenerator:
    """Test dungeon generation algorithms."""

    def test_generate_rooms_basic(self):
        """Test basic room generation."""
        rooms = DungeonGenerator.generate_rooms(
            width=50, height=50, num_rooms=5, min_size=5, max_size=10, seed=42
        )

        assert len(rooms) >= 3  # At least minimum
        assert all(isinstance(r, Room) for r in rooms)

    def test_generate_rooms_no_overlaps(self):
        """Test that generated rooms don't overlap."""
        rooms = DungeonGenerator.generate_rooms(
            width=60, height=60, num_rooms=8, min_size=5, max_size=10, seed=123
        )

        # Check each pair of rooms
        for i, room_a in enumerate(rooms):
            for room_b in rooms[i + 1 :]:
                # Should not overlap (with or without buffer)
                assert not room_a.overlaps(room_b, buffer=0)

    def test_generate_rooms_seed_reproducibility(self):
        """Test that same seed produces same rooms."""
        params = dict(
            width=50, height=50, num_rooms=5, min_size=5, max_size=10, seed=999
        )

        rooms1 = DungeonGenerator.generate_rooms(**params)
        rooms2 = DungeonGenerator.generate_rooms(**params)

        assert len(rooms1) == len(rooms2)
        for r1, r2 in zip(rooms1, rooms2):
            assert r1.x == r2.x
            assert r1.y == r2.y
            assert r1.width == r2.width
            assert r1.height == r2.height

    def test_generate_rooms_different_seeds(self):
        """Test that different seeds produce different rooms."""
        params = dict(width=50, height=50, num_rooms=5, min_size=5, max_size=10)

        rooms1 = DungeonGenerator.generate_rooms(**params, seed=1)
        rooms2 = DungeonGenerator.generate_rooms(**params, seed=2)

        # At least one room should be different
        assert any(
            r1.x != r2.x or r1.y != r2.y
            for r1, r2 in zip(rooms1, rooms2)
        )

    def test_generate_rooms_respects_size_constraints(self):
        """Test that rooms respect min/max size constraints."""
        rooms = DungeonGenerator.generate_rooms(
            width=80, height=80, num_rooms=10, min_size=5, max_size=12, seed=456
        )

        for room in rooms:
            assert 5 <= room.width <= 12
            assert 5 <= room.height <= 12

    def test_generate_rooms_impossible_parameters(self):
        """Test generation with impossible parameters."""
        # Trying to fit too many large rooms in small space
        with pytest.raises(DungeonGenerationError):
            DungeonGenerator.generate_rooms(
                width=20, height=20, num_rooms=50, min_size=10, max_size=15, seed=1
            )

    def test_bresenham_line_horizontal(self):
        """Test Bresenham line - horizontal."""
        points = DungeonGenerator.bresenham_line(0, 0, 5, 0)
        assert len(points) == 6  # 0,1,2,3,4,5
        assert all(y == 0 for x, y in points)
        assert [x for x, y in points] == [0, 1, 2, 3, 4, 5]

    def test_bresenham_line_vertical(self):
        """Test Bresenham line - vertical."""
        points = DungeonGenerator.bresenham_line(0, 0, 0, 5)
        assert len(points) == 6
        assert all(x == 0 for x, y in points)
        assert [y for x, y in points] == [0, 1, 2, 3, 4, 5]

    def test_bresenham_line_diagonal(self):
        """Test Bresenham line - diagonal."""
        points = DungeonGenerator.bresenham_line(0, 0, 5, 5)
        assert len(points) == 6
        # Should be straight diagonal
        assert all(x == y for x, y in points)

    def test_bresenham_line_reverse(self):
        """Test Bresenham line works in both directions."""
        points_forward = DungeonGenerator.bresenham_line(0, 0, 5, 5)
        points_reverse = DungeonGenerator.bresenham_line(5, 5, 0, 0)

        # Should have same number of points
        assert len(points_forward) == len(points_reverse)

        # Reverse should be reverse of forward
        assert list(reversed(points_forward)) == points_reverse

    def test_create_base_grid(self):
        """Test base grid creation."""
        grid = DungeonGenerator.create_base_grid(10, 8, TileType.WALL)

        assert len(grid) == 8  # Height
        assert len(grid[0]) == 10  # Width
        assert all(tile == TileType.WALL for row in grid for tile in row)

    def test_carve_rooms(self):
        """Test carving rooms into grid."""
        grid = DungeonGenerator.create_base_grid(20, 20, TileType.WALL)
        rooms = [
            Room(x=2, y=2, width=5, height=5),
            Room(x=10, y=10, width=4, height=4),
        ]

        DungeonGenerator.carve_rooms(grid, rooms)

        # Check first room is carved
        for y in range(2, 7):
            for x in range(2, 7):
                assert grid[y][x] == TileType.FLOOR

        # Check second room is carved
        for y in range(10, 14):
            for x in range(10, 14):
                assert grid[y][x] == TileType.FLOOR

        # Check walls still exist outside rooms
        assert grid[0][0] == TileType.WALL
        assert grid[19][19] == TileType.WALL

    def test_carve_corridors(self):
        """Test corridor carving between rooms."""
        grid = DungeonGenerator.create_base_grid(30, 30, TileType.WALL)
        rooms = [
            Room(x=2, y=2, width=5, height=5),
            Room(x=20, y=20, width=5, height=5),
        ]

        # Carve rooms first
        DungeonGenerator.carve_rooms(grid, rooms)

        # Carve corridor
        DungeonGenerator.carve_corridors(grid, rooms)

        # Corridor should connect the rooms
        # Check that centers are floor
        x1, y1 = rooms[0].center()
        x2, y2 = rooms[1].center()
        assert grid[y1][x1] == TileType.FLOOR
        assert grid[y2][x2] == TileType.FLOOR

        # There should be a path of floors connecting them
        # (We'll verify this more thoroughly in connectivity test)

    def test_is_fully_connected_connected(self):
        """Test connectivity check - fully connected dungeon."""
        grid = DungeonGenerator.create_base_grid(20, 20, TileType.WALL)
        rooms = [
            Room(x=2, y=2, width=5, height=5),
            Room(x=10, y=10, width=5, height=5),
        ]

        DungeonGenerator.carve_rooms(grid, rooms)
        DungeonGenerator.carve_corridors(grid, rooms)

        # Should be fully connected
        start = rooms[0].center()
        assert DungeonGenerator.is_fully_connected(grid, start)

    def test_is_fully_connected_disconnected(self):
        """Test connectivity check - disconnected rooms."""
        grid = DungeonGenerator.create_base_grid(30, 30, TileType.WALL)

        # Create two separate rooms without corridor
        rooms = [
            Room(x=2, y=2, width=5, height=5),
            Room(x=20, y=20, width=5, height=5),
        ]
        DungeonGenerator.carve_rooms(grid, rooms)
        # DON'T carve corridors

        # Should NOT be fully connected
        start = rooms[0].center()
        assert not DungeonGenerator.is_fully_connected(grid, start)

    def test_full_generation_pipeline(self):
        """Test complete dungeon generation pipeline."""
        # Generate rooms
        rooms = DungeonGenerator.generate_rooms(
            width=50, height=50, num_rooms=6, min_size=5, max_size=10, seed=789
        )

        # Create grid
        grid = DungeonGenerator.create_base_grid(50, 50, TileType.WALL)

        # Carve rooms
        DungeonGenerator.carve_rooms(grid, rooms)

        # Carve corridors
        DungeonGenerator.carve_corridors(grid, rooms)

        # Verify connectivity
        start = rooms[0].center()
        assert DungeonGenerator.is_fully_connected(grid, start)

        # Verify we have both walls and floors
        has_walls = any(tile == TileType.WALL for row in grid for tile in row)
        has_floors = any(tile == TileType.FLOOR for row in grid for tile in row)
        assert has_walls
        assert has_floors
