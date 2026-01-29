"""Tilemap loading and rendering using PyTMX.

This module handles:
- Loading .tmx files created in Tiled Map Editor
- Rendering map layers in correct order
- Providing collision data from map layers
- Converting between tile coordinates and pixel coordinates

Key concepts:
- Tile coordinates: Grid position (e.g., tile x=5, y=3)
- Pixel coordinates: Actual position on screen
- Layers: Maps have multiple layers (ground, walls, objects)
"""

from pathlib import Path
from typing import Optional

import pygame
import pytmx

from mdc.config import TILE


class TileMap:
    """A tile-based map loaded from a .tmx file.

    Tiled Map Editor (https://www.mapeditor.org/) creates .tmx files
    which define:
    - Map dimensions (width, height in tiles)
    - Tile layers (ground, walls, decorations)
    - Object layers (spawn points, triggers)
    - Tile properties (collision, damage, etc.)

    Attributes:
        tmx_data: The loaded PyTMX TiledMap object
        width: Map width in tiles
        height: Map height in tiles
        tile_width: Width of each tile in pixels
        tile_height: Height of each tile in pixels
        pixel_width: Total map width in pixels
        pixel_height: Total map height in pixels
    """

    def __init__(self, map_file: Path) -> None:
        """Load a tilemap from a .tmx file.

        Args:
            map_file: Path to the .tmx file

        Raises:
            FileNotFoundError: If map file doesn't exist
            pygame.error: If map cannot be loaded
        """
        if not map_file.exists():
            raise FileNotFoundError(f"Map file not found: {map_file}")

        # Load the map using PyTMX with pygame image loader
        self.tmx_data = pytmx.load_pygame(str(map_file))

        # Store map dimensions
        self.width = self.tmx_data.width
        self.height = self.tmx_data.height
        self.tile_width = self.tmx_data.tilewidth
        self.tile_height = self.tmx_data.tileheight

        # Calculate pixel dimensions
        self.pixel_width = self.width * self.tile_width
        self.pixel_height = self.height * self.tile_height

        # Cache collision layer for performance
        self._collision_layer = self._build_collision_layer()

    def _build_collision_layer(self) -> set[tuple[int, int]]:
        """Build a set of blocked tile coordinates from collision layer.

        Looks for a layer named "collision" or "walls" and marks those
        tiles as blocked. Tiles are blocked if they have any tile data.

        Returns:
            Set of (x, y) tile coordinates that are blocked.
        """
        blocked = set()

        # Try to find collision layer by name
        collision_layer = None
        for layer in self.tmx_data.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                if layer.name.lower() in ("collision", "walls"):
                    collision_layer = layer
                    break

        if not collision_layer:
            # No collision layer found
            return blocked

        # Mark all tiles in collision layer as blocked
        for x in range(self.width):
            for y in range(self.height):
                tile = collision_layer.data[y][x]
                if tile:  # If there's a tile here, it's blocked
                    blocked.add((x, y))

        return blocked

    def render(self, surface: pygame.Surface, camera_offset: tuple[int, int]) -> None:
        """Render all visible tile layers to the surface.

        Renders layers in order (bottom to top) so decorations appear
        over ground tiles, etc.

        Args:
            surface: The pygame surface to draw on
            camera_offset: Camera offset (x, y) to apply to rendering

        Note: Only renders tiles visible within the camera view for performance.
        """
        # Calculate which tiles are visible
        # This is an optimization - no point drawing off-screen tiles
        start_x = max(0, camera_offset[0] // self.tile_width)
        start_y = max(0, camera_offset[1] // self.tile_height)
        end_x = min(
            self.width,
            (camera_offset[0] + surface.get_width()) // self.tile_width + 1,
        )
        end_y = min(
            self.height,
            (camera_offset[1] + surface.get_height()) // self.tile_height + 1,
        )

        # Render each layer
        for layer in self.tmx_data.visible_layers:
            # Only render tile layers (not object layers)
            if isinstance(layer, pytmx.TiledTileLayer):
                self._render_layer(surface, layer, camera_offset, start_x, start_y, end_x, end_y)

    def _render_layer(
        self,
        surface: pygame.Surface,
        layer: pytmx.TiledTileLayer,
        camera_offset: tuple[int, int],
        start_x: int,
        start_y: int,
        end_x: int,
        end_y: int,
    ) -> None:
        """Render a single tile layer.

        Args:
            surface: Surface to draw on
            layer: The layer to render
            camera_offset: Camera offset for positioning
            start_x, start_y: Starting tile coordinates (visible area)
            end_x, end_y: Ending tile coordinates (visible area)
        """
        for x in range(start_x, end_x):
            for y in range(start_y, end_y):
                # Get the tile gid (global ID) at this position
                gid = layer.data[y][x]

                if gid:
                    # Get the tile image from the gid
                    tile_props = self.tmx_data.get_tile_properties_by_gid(gid)
                    if tile_props:
                        image = tile_props.get("image")
                        if not image:
                            # Get tile from tileset
                            image = self.tmx_data.get_tile_image_by_gid(gid)
                    else:
                        image = self.tmx_data.get_tile_image_by_gid(gid)

                    if image:
                        # Calculate screen position (tile pos - camera offset)
                        screen_x = x * self.tile_width - camera_offset[0]
                        screen_y = y * self.tile_height - camera_offset[1]

                        # Draw the tile
                        surface.blit(image, (screen_x, screen_y))

    def is_blocked(self, tile_x: int, tile_y: int) -> bool:
        """Check if a tile position is blocked (has collision).

        Args:
            tile_x: Tile X coordinate
            tile_y: Tile Y coordinate

        Returns:
            True if the tile is blocked (wall, obstacle), False if walkable.
        """
        # Out of bounds is always blocked
        if tile_x < 0 or tile_x >= self.width or tile_y < 0 or tile_y >= self.height:
            return True

        # Check collision layer
        return (tile_x, tile_y) in self._collision_layer

    def pixel_to_tile(self, pixel_x: float, pixel_y: float) -> tuple[int, int]:
        """Convert pixel coordinates to tile coordinates.

        Args:
            pixel_x: X position in pixels
            pixel_y: Y position in pixels

        Returns:
            Tuple of (tile_x, tile_y)
        """
        tile_x = int(pixel_x // self.tile_width)
        tile_y = int(pixel_y // self.tile_height)
        return (tile_x, tile_y)

    def tile_to_pixel(self, tile_x: int, tile_y: int) -> tuple[int, int]:
        """Convert tile coordinates to pixel coordinates (top-left of tile).

        Args:
            tile_x: Tile X coordinate
            tile_y: Tile Y coordinate

        Returns:
            Tuple of (pixel_x, pixel_y) for the top-left corner of the tile.
        """
        pixel_x = tile_x * self.tile_width
        pixel_y = tile_y * self.tile_height
        return (pixel_x, pixel_y)

    def get_spawn_point(self, spawn_name: str = "player_spawn") -> Optional[tuple[float, float]]:
        """Get a spawn point position from the map's object layer.

        Tiled allows placing named objects on the map. This is useful
        for marking spawn points, exits, treasure locations, etc.

        Args:
            spawn_name: Name of the spawn point object to find

        Returns:
            (x, y) pixel coordinates of the spawn point, or None if not found.
        """
        for obj in self.tmx_data.objects:
            if obj.name == spawn_name:
                return (obj.x, obj.y)
        return None
