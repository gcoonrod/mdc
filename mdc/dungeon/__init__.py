"""Dungeon generation and tilemap systems.

This module provides:
- TileMap: Loading and rendering tile-based maps from Tiled (.tmx files)
- ProceduralDungeon: Procedurally generated dungeons
- DungeonGenerator: Core generation algorithms
- Dungeon protocol: Common interface for all dungeon types
- Door system: Door states, types, and room state tracking
"""

from mdc.dungeon.door import Direction, Door, DoorState, DoorType, RoomState
from mdc.dungeon.dungeon import Dungeon, ProceduralDungeon
from mdc.dungeon.generator import DungeonGenerator, Room, TileType
from mdc.dungeon.tilemap import TileMap

__all__ = [
    "TileMap",
    "ProceduralDungeon",
    "DungeonGenerator",
    "Room",
    "TileType",
    "Dungeon",
    "Direction",
    "Door",
    "DoorState",
    "DoorType",
    "RoomState",
]
