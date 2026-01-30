"""Door system data structures."""

from dataclasses import dataclass
from enum import Enum, auto


class DoorState(Enum):
    """State of a door in the dungeon."""

    OPEN = auto()      # Door is open, player can pass freely
    CLOSED = auto()    # Door is closed but unlocked, player can pass
    LOCKED = auto()    # Door is locked, blocks player movement


class DoorType(Enum):
    """Type of door."""

    NORMAL = auto()    # Regular room door
    BOSS = auto()      # Boss room door (special rendering, unlock logic)


class Direction(Enum):
    """Cardinal directions for door orientation."""

    NORTH = auto()
    SOUTH = auto()
    EAST = auto()
    WEST = auto()

    def to_vector(self) -> tuple[int, int]:
        """Convert direction to (dx, dy) vector.

        Returns:
            Tuple of (dx, dy) for this direction
        """
        return {
            Direction.NORTH: (0, -1),
            Direction.SOUTH: (0, 1),
            Direction.EAST: (1, 0),
            Direction.WEST: (-1, 0),
        }[self]


@dataclass
class Door:
    """Represents a door between a room and corridor.

    Attributes:
        position: Tile coordinates (x, y) of door
        state: Current door state (open/closed/locked)
        door_type: Type of door (normal/boss)
        direction: Direction door faces (which side is room vs corridor)
        room_index: Index of the room this door connects to
    """

    position: tuple[int, int]
    state: DoorState
    door_type: DoorType
    direction: Direction
    room_index: int

    def is_passable(self) -> bool:
        """Check if player can pass through this door.

        Returns:
            True if door is OPEN or CLOSED (unlocked), False if LOCKED
        """
        return self.state != DoorState.LOCKED


@dataclass
class RoomState:
    """Tracks the state of a room in the dungeon.

    Attributes:
        room_index: Index in dungeon.rooms list
        discovered: Whether player has entered this room
        cleared: Whether all monsters defeated/captured
        active_monster_count: Number of monsters still alive in room
        has_boss: Whether this room contains the boss monster
    """

    room_index: int
    discovered: bool
    cleared: bool
    active_monster_count: int
    has_boss: bool

    def is_locked(self) -> bool:
        """Check if this room should have locked doors.

        Doors lock when:
        - Room has been discovered (player entered)
        - Room has active monsters (not yet cleared)

        Returns:
            True if doors should be locked
        """
        return self.discovered and self.active_monster_count > 0
