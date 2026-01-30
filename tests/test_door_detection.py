"""Tests for door detection algorithm."""

import pytest

from mdc.dungeon.door import Direction, Door, DoorState, DoorType
from mdc.dungeon.generator import DungeonGenerator, DungeonGenerationError, Room, TileType


def test_get_room_edges_simple():
    """Test get_room_edges finds perimeter tiles."""
    room = Room(x=5, y=5, width=3, height=3)
    edges = DungeonGenerator.get_room_edges(room)

    # Room is 3x3, perimeter should have 8 tiles (excluding interior)
    # Top edge: (5,5), (6,5), (7,5)
    # Bottom edge: (5,7), (6,7), (7,7)
    # Left edge: (5,6)
    # Right edge: (7,6)
    assert len(edges) == 8

    # Check specific corners
    assert (5, 5) in edges  # Top-left
    assert (7, 5) in edges  # Top-right
    assert (5, 7) in edges  # Bottom-left
    assert (7, 7) in edges  # Bottom-right

    # Center tile should NOT be in edges
    assert (6, 6) not in edges


def test_get_room_edges_minimum_room():
    """Test get_room_edges with smallest possible room (1x1)."""
    room = Room(x=10, y=10, width=1, height=1)
    edges = DungeonGenerator.get_room_edges(room)

    # 1x1 room has only 1 tile, which is both interior and edge
    assert len(edges) == 1
    assert (10, 10) in edges


def test_detect_doors_single_connection():
    """Test detect_doors finds door at room-corridor connection."""
    # Create 2x2 room at (5, 5)
    room = Room(x=5, y=5, width=2, height=2)

    # Create tiles with room and corridor
    tiles = [[TileType.WALL for _ in range(10)] for _ in range(10)]

    # Carve room (5,5) to (6,6)
    for y in range(5, 7):
        for x in range(5, 7):
            tiles[y][x] = TileType.FLOOR

    # Carve corridor leading north from room (connection at (5, 5))
    tiles[4][5] = TileType.FLOOR  # Corridor tile north of room
    tiles[3][5] = TileType.FLOOR  # More corridor

    # Detect doors
    doors = DungeonGenerator.detect_doors([room], tiles, room_index=0)

    # Should find exactly 1 door at (5, 5) facing NORTH
    assert len(doors) == 1
    door = doors[0]
    assert door.position == (5, 5)
    assert door.direction == Direction.NORTH
    assert door.state == DoorState.CLOSED  # New doors start closed
    assert door.door_type == DoorType.NORMAL
    assert door.room_index == 0


def test_detect_doors_multiple_connections():
    """Test detect_doors finds multiple doors for one room."""
    # Create 3x3 room at (10, 10)
    room = Room(x=10, y=10, width=3, height=3)

    # Create tiles
    tiles = [[TileType.WALL for _ in range(20)] for _ in range(20)]

    # Carve room
    for y in range(10, 13):
        for x in range(10, 13):
            tiles[y][x] = TileType.FLOOR

    # Carve corridors in all 4 directions
    tiles[9][11] = TileType.FLOOR  # North corridor
    tiles[13][11] = TileType.FLOOR  # South corridor
    tiles[11][9] = TileType.FLOOR  # West corridor
    tiles[11][13] = TileType.FLOOR  # East corridor

    # Detect doors
    doors = DungeonGenerator.detect_doors([room], tiles, room_index=0)

    # Should find 4 doors
    assert len(doors) == 4

    # Check positions (exact edge tiles)
    positions = {door.position for door in doors}
    assert (11, 10) in positions  # North edge
    assert (11, 12) in positions  # South edge
    assert (10, 11) in positions  # West edge
    assert (12, 11) in positions  # East edge


def test_detect_doors_no_connections():
    """Test detect_doors returns empty list for isolated room."""
    room = Room(x=5, y=5, width=2, height=2)

    # Create tiles with only the room (no corridors)
    tiles = [[TileType.WALL for _ in range(10)] for _ in range(10)]
    for y in range(5, 7):
        for x in range(5, 7):
            tiles[y][x] = TileType.FLOOR

    # Detect doors
    doors = DungeonGenerator.detect_doors([room], tiles, room_index=0)

    # No connections = no doors
    assert len(doors) == 0


def test_validate_doors_success():
    """Test validate_doors passes when all rooms have doors."""
    # Create 2 rooms
    room1 = Room(x=5, y=5, width=2, height=2)
    room2 = Room(x=10, y=10, width=2, height=2)
    rooms = [room1, room2]

    # Create doors for both rooms
    doors = [
        Door((5, 5), DoorState.CLOSED, DoorType.NORMAL, Direction.NORTH, 0),
        Door((10, 10), DoorState.CLOSED, DoorType.NORMAL, Direction.SOUTH, 1),
    ]

    # Should not raise exception
    DungeonGenerator.validate_doors(rooms, doors)  # No assertion needed


def test_validate_doors_failure():
    """Test validate_doors raises exception for room without door."""
    # Create 2 rooms
    room1 = Room(x=5, y=5, width=2, height=2)
    room2 = Room(x=10, y=10, width=2, height=2)
    rooms = [room1, room2]

    # Create door only for room1 (room2 has no door)
    doors = [
        Door((5, 5), DoorState.CLOSED, DoorType.NORMAL, Direction.NORTH, 0),
    ]

    # Should raise DungeonGenerationError
    with pytest.raises(DungeonGenerationError) as exc_info:
        DungeonGenerator.validate_doors(rooms, doors)

    assert "Room 1 has no doors" in str(exc_info.value)


def test_validate_doors_empty():
    """Test validate_doors raises exception when no doors at all."""
    rooms = [Room(x=5, y=5, width=2, height=2)]
    doors = []

    with pytest.raises(DungeonGenerationError) as exc_info:
        DungeonGenerator.validate_doors(rooms, doors)

    assert "Room 0 has no doors" in str(exc_info.value)
