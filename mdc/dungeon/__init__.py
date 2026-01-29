"""Dungeon generation and tilemap systems.

This module provides:
- TileMap: Loading and rendering tile-based maps from Tiled (.tmx files)
- ProceduralDungeon: Procedurally generated dungeons
- DungeonGenerator: Core generation algorithms
- Dungeon protocol: Common interface for all dungeon types
"""

from mdc.dungeon.dungeon import Dungeon, ProceduralDungeon
from mdc.dungeon.generator import DungeonGenerator, Room, TileType
from mdc.dungeon.tilemap import TileMap

__all__ = ["TileMap", "ProceduralDungeon", "DungeonGenerator", "Room", "TileType", "Dungeon"]
