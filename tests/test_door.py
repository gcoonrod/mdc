"""Tests for door system data structures."""



def test_door_state_enum():
    """Test DoorState enum has required values."""
    from mdc.dungeon.door import DoorState

    assert DoorState.OPEN
    assert DoorState.CLOSED
    assert DoorState.LOCKED


def test_door_type_enum():
    """Test DoorType enum has required values."""
    from mdc.dungeon.door import DoorType

    assert DoorType.NORMAL
    assert DoorType.BOSS


def test_direction_enum():
    """Test Direction enum has required values and vector method."""
    from mdc.dungeon.door import Direction

    assert Direction.NORTH
    assert Direction.SOUTH
    assert Direction.EAST
    assert Direction.WEST

    # Test vector conversion
    assert Direction.NORTH.to_vector() == (0, -1)
    assert Direction.SOUTH.to_vector() == (0, 1)
    assert Direction.EAST.to_vector() == (1, 0)
    assert Direction.WEST.to_vector() == (-1, 0)


def test_door_creation():
    """Test Door dataclass creation."""
    from mdc.dungeon.door import Direction, Door, DoorState, DoorType

    door = Door(
        position=(10, 15),
        state=DoorState.CLOSED,
        door_type=DoorType.NORMAL,
        direction=Direction.NORTH,
        room_index=0,
    )

    assert door.position == (10, 15)
    assert door.state == DoorState.CLOSED
    assert door.door_type == DoorType.NORMAL
    assert door.direction == Direction.NORTH
    assert door.room_index == 0


def test_door_is_passable():
    """Test Door.is_passable() method."""
    from mdc.dungeon.door import Direction, Door, DoorState, DoorType

    open_door = Door((5, 5), DoorState.OPEN, DoorType.NORMAL, Direction.NORTH, 0)
    closed_door = Door((5, 6), DoorState.CLOSED, DoorType.NORMAL, Direction.SOUTH, 1)
    locked_door = Door((5, 7), DoorState.LOCKED, DoorType.BOSS, Direction.EAST, 2)

    assert open_door.is_passable() is True
    assert closed_door.is_passable() is True  # Closed but unlocked
    assert locked_door.is_passable() is False


def test_room_state_creation():
    """Test RoomState dataclass creation."""
    from mdc.dungeon.door import RoomState

    room = RoomState(
        room_index=0,
        discovered=False,
        cleared=False,
        active_monster_count=3,
        has_boss=False,
    )

    assert room.room_index == 0
    assert room.discovered is False
    assert room.cleared is False
    assert room.active_monster_count == 3
    assert room.has_boss is False


def test_room_state_is_locked():
    """Test RoomState.is_locked() logic."""
    from mdc.dungeon.door import RoomState

    # Discovered room with monsters -> locked
    room1 = RoomState(
        0, discovered=True, cleared=False, active_monster_count=2, has_boss=False
    )
    assert room1.is_locked() is True

    # Discovered room with no monsters -> not locked
    room2 = RoomState(
        1, discovered=True, cleared=True, active_monster_count=0, has_boss=False
    )
    assert room2.is_locked() is False

    # Undiscovered room -> not locked (door is closed but passable)
    room3 = RoomState(
        2, discovered=False, cleared=False, active_monster_count=5, has_boss=False
    )
    assert room3.is_locked() is False
