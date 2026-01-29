"""Generate placeholder tilesets for testing.

This utility creates simple colored-rectangle tilesets so we can test
the tilemap system without needing actual art assets.

In Phase 10, these will be replaced with proper pixel art.
"""

import pygame

from mdc.config import COLORS, TILE


def generate_test_tileset(output_path: str) -> None:
    """Generate a simple test tileset image.

    Creates a 3x3 tileset with:
    - Tile 0 (0,0): Floor (dark gray)
    - Tile 1 (1,0): Wall (gray)
    - Tile 2 (2,0): Door (brown)
    - Tile 3 (0,1): Water (blue)
    - Tile 4 (1,1): Grass (green)
    - Tile 5 (2,1): Stone (light gray)

    Args:
        output_path: Path where to save the tileset image
    """
    tile_size = TILE.SIZE
    tiles_per_row = 3
    tiles_per_col = 2

    # Create surface for tileset
    tileset_width = tiles_per_row * tile_size
    tileset_height = tiles_per_col * tile_size
    surface = pygame.Surface((tileset_width, tileset_height))

    # Define tile colors
    # Row 0: Basic tiles
    floor_color = (60, 60, 70)  # Dark gray
    wall_color = (100, 100, 110)  # Gray
    door_color = (139, 69, 19)  # Brown

    # Row 1: Environment tiles
    water_color = (30, 144, 255)  # Blue
    grass_color = (34, 139, 34)  # Green
    stone_color = (160, 160, 170)  # Light gray

    tiles = [
        floor_color,
        wall_color,
        door_color,
        water_color,
        grass_color,
        stone_color,
    ]

    # Draw each tile
    for i, color in enumerate(tiles):
        row = i // tiles_per_row
        col = i % tiles_per_row

        x = col * tile_size
        y = row * tile_size

        # Fill tile with color
        pygame.draw.rect(surface, color, (x, y, tile_size, tile_size))

        # Add a subtle border to distinguish tiles
        pygame.draw.rect(
            surface,
            (255, 255, 255),  # White border
            (x, y, tile_size, tile_size),
            1,  # 1 pixel border
        )

    # Save the tileset
    pygame.image.save(surface, output_path)
    print(f"Generated test tileset: {output_path}")


if __name__ == "__main__":
    # For manual testing
    import sys
    from pathlib import Path

    pygame.init()

    # Default output to assets/sprites
    project_root = Path(__file__).parent.parent.parent
    output = project_root / "assets" / "sprites" / "test-tileset.png"
    output.parent.mkdir(parents=True, exist_ok=True)

    generate_test_tileset(str(output))
    print(f"Tileset saved to: {output}")
