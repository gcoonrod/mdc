"""Procedural dungeon generation algorithms.

This module implements the core dungeon generation logic:
- Room placement with collision detection
- Corridor generation using Bresenham's line algorithm
- Content placement (spawn, stairs, monsters)
- Connectivity validation
"""

import logging
import random
from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional

logger = logging.getLogger(__name__)


class TileType(Enum):
    """Types of tiles in the dungeon."""

    WALL = auto()
    FLOOR = auto()


@dataclass
class Room:
    """Represents a rectangular room in the dungeon.

    Attributes:
        x: Left edge x-coordinate
        y: Top edge y-coordinate
        width: Room width in tiles
        height: Room height in tiles
    """

    x: int
    y: int
    width: int
    height: int

    def center(self) -> tuple[int, int]:
        """Get the center point of the room.

        Returns:
            Tuple of (center_x, center_y)
        """
        return (self.x + self.width // 2, self.y + self.height // 2)

    def overlaps(self, other: "Room", buffer: int = 0) -> bool:
        """Check if this room overlaps with another room.

        Args:
            other: Another room to check against
            buffer: Extra space to require between rooms (default 0)

        Returns:
            True if rooms overlap (including buffer)
        """
        return (
            self.x - buffer < other.x + other.width + buffer
            and self.x + self.width + buffer > other.x - buffer
            and self.y - buffer < other.y + other.height + buffer
            and self.y + self.height + buffer > other.y - buffer
        )

    def contains_point(self, x: int, y: int) -> bool:
        """Check if a point is inside this room.

        Args:
            x: X-coordinate to check
            y: Y-coordinate to check

        Returns:
            True if point is inside room
        """
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"Room(x={self.x}, y={self.y}, w={self.width}, h={self.height})"


class DungeonGenerationError(Exception):
    """Raised when dungeon generation fails."""

    pass


class DungeonGenerator:
    """Stateless dungeon generation algorithms."""

    @staticmethod
    def generate_rooms(
        width: int,
        height: int,
        num_rooms: int,
        min_size: int,
        max_size: int,
        seed: int,
    ) -> list[Room]:
        """Generate random non-overlapping rooms.

        Uses try-until-success algorithm with attempt limit.

        Args:
            width: Dungeon width in tiles
            height: Dungeon height in tiles
            num_rooms: Target number of rooms to generate
            min_size: Minimum room dimension
            max_size: Maximum room dimension
            seed: Random seed for reproducibility

        Returns:
            List of generated rooms

        Raises:
            DungeonGenerationError: If minimum room count not met
        """
        random.seed(seed)
        rooms = []
        max_attempts = num_rooms * 10  # 10 attempts per desired room

        logger.debug(
            f"Generating {num_rooms} rooms (size {min_size}-{max_size}) "
            f"in {width}x{height} dungeon with seed {seed}"
        )

        for attempt in range(max_attempts):
            # Generate random room dimensions
            w = random.randint(min_size, max_size)
            h = random.randint(min_size, max_size)

            # Generate random position (leave 1-tile border)
            x = random.randint(1, width - w - 1)
            y = random.randint(1, height - h - 1)

            new_room = Room(x, y, w, h)

            # Check for overlaps with 2-tile buffer (prevents thin walls)
            if not any(new_room.overlaps(r, buffer=2) for r in rooms):
                rooms.append(new_room)
                logger.debug(
                    f"Room {len(rooms)}/{num_rooms}: {new_room} "
                    f"(attempt {attempt + 1})"
                )

            # Success - got enough rooms
            if len(rooms) >= num_rooms:
                break

        if len(rooms) < 3:
            raise DungeonGenerationError(
                f"Only generated {len(rooms)} rooms (need at least 3)"
            )

        logger.info(f"Generated {len(rooms)} rooms in {attempt + 1} attempts")
        return rooms

    @staticmethod
    def bresenham_line(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
        """Generate points along a line using Bresenham's algorithm.

        Args:
            x0: Start x-coordinate
            y0: Start y-coordinate
            x1: End x-coordinate
            y1: End y-coordinate

        Returns:
            List of (x, y) points along the line
        """
        points = []

        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy

        x, y = x0, y0

        while True:
            points.append((x, y))

            if x == x1 and y == y1:
                break

            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

        return points

    @staticmethod
    def create_base_grid(
        width: int, height: int, fill: TileType = TileType.WALL
    ) -> list[list[TileType]]:
        """Create a 2D grid filled with a tile type.

        Args:
            width: Grid width
            height: Grid height
            fill: Tile type to fill with (default WALL)

        Returns:
            2D list of tiles
        """
        return [[fill for _ in range(width)] for _ in range(height)]

    @staticmethod
    def carve_rooms(tiles: list[list[TileType]], rooms: list[Room]) -> None:
        """Carve rooms into the tile grid (set interior to FLOOR).

        Modifies tiles in-place.

        Args:
            tiles: 2D tile grid to modify
            rooms: List of rooms to carve
        """
        for room in rooms:
            for y in range(room.y, room.y + room.height):
                for x in range(room.x, room.x + room.width):
                    tiles[y][x] = TileType.FLOOR

        logger.debug(f"Carved {len(rooms)} rooms into dungeon")

    @staticmethod
    def carve_corridors(tiles: list[list[TileType]], rooms: list[Room]) -> None:
        """Carve corridors connecting rooms.

        Uses Bresenham's line algorithm to create direct-line corridors
        between consecutive rooms. Each corridor point is widened to 3x3 tiles,
        ensuring corridors are passable in all directions.

        Modifies tiles in-place.

        Args:
            tiles: 2D tile grid to modify
            rooms: List of rooms to connect (in order)
        """
        height = len(tiles)
        width = len(tiles[0]) if tiles else 0

        for i in range(len(rooms) - 1):
            room_a = rooms[i]
            room_b = rooms[i + 1]

            # Get room centers
            x1, y1 = room_a.center()
            x2, y2 = room_b.center()

            logger.debug(f"Connecting room {i} -> {i + 1}: ({x1},{y1}) to ({x2},{y2})")

            # Generate line points using Bresenham
            points = DungeonGenerator.bresenham_line(x1, y1, x2, y2)

            # Carve 3x3 tile wide corridor (center + 1 tile in all directions)
            for x, y in points:
                # Carve 3x3 area around each point
                for dy in [-1, 0, 1]:
                    for dx in [-1, 0, 1]:
                        nx, ny = x + dx, y + dy
                        # Check bounds
                        if 0 <= nx < width and 0 <= ny < height:
                            tiles[ny][nx] = TileType.FLOOR

        logger.debug(f"Carved {len(rooms) - 1} corridors")

    @staticmethod
    def is_fully_connected(
        tiles: list[list[TileType]], start_pos: tuple[int, int]
    ) -> bool:
        """Check if all floor tiles are reachable from start position.

        Uses flood fill to verify connectivity.

        Args:
            tiles: 2D tile grid
            start_pos: Starting position (x, y)

        Returns:
            True if all floor tiles are reachable
        """
        height = len(tiles)
        width = len(tiles[0]) if tiles else 0

        visited = set()
        queue = [start_pos]

        # Flood fill from start
        while queue:
            x, y = queue.pop(0)

            if (x, y) in visited:
                continue

            if x < 0 or x >= width or y < 0 or y >= height:
                continue

            if tiles[y][x] != TileType.FLOOR:
                continue

            visited.add((x, y))

            # Check 4 directions
            queue.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])

        # Count total floor tiles
        total_floor = sum(row.count(TileType.FLOOR) for row in tiles)

        is_connected = len(visited) == total_floor

        if not is_connected:
            logger.warning(
                f"Connectivity check failed: {len(visited)}/{total_floor} "
                f"floor tiles reachable"
            )

        return is_connected
