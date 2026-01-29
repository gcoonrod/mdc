"""Player entity module.

The Player class represents the player character in the game.
It handles:
- Position and movement
- Rendering (currently a placeholder rectangle)
- Input processing for movement
- Collision detection with tiles

In later phases, this will expand to include:
- Stats (HP, ATK, DEF, SPD)
- Inventory
- Monster party
"""

from typing import TYPE_CHECKING, Optional

import pygame

from mdc.config import COLORS, DISPLAY, PLAYER, TILE

if TYPE_CHECKING:
    from mdc.dungeon.tilemap import TileMap


class Player:
    """The player character entity.

    The player is controlled via keyboard input and rendered as a
    colored rectangle (placeholder until we have sprites).

    Attributes:
        x: X position in pixels (world coordinates)
        y: Y position in pixels (world coordinates)
        speed: Movement speed in pixels per second
        width: Player hitbox/sprite width
        height: Player hitbox/sprite height
        color: Placeholder color for rendering

    Movement uses delta time for frame-rate independence:
        new_position = old_position + (speed * direction * dt)

    This means a player with speed=100 moves 100 pixels per second,
    regardless of whether the game runs at 30 or 144 FPS.
    """

    def __init__(self, x: float = 0, y: float = 0) -> None:
        """Initialize the player at the given position.

        Args:
            x: Starting X position in pixels
            y: Starting Y position in pixels
        """
        self.x = x
        self.y = y

        # Movement
        self.speed = PLAYER.SPEED * DISPLAY.SCALE  # Scale speed with display

        # Dimensions (one tile size)
        self.width = TILE.SCALED_SIZE
        self.height = TILE.SCALED_SIZE

        # Placeholder appearance
        self.color = COLORS.PLAYER

        # Movement direction (for animation later)
        self.facing = "down"  # down, up, left, right

    @property
    def rect(self) -> pygame.Rect:
        """Get the player's bounding rectangle.

        Useful for collision detection and positioning.

        Returns:
            A pygame.Rect representing the player's bounds.
        """
        return pygame.Rect(self.x, self.y, self.width, self.height)

    @property
    def center(self) -> tuple[float, float]:
        """Get the center point of the player.

        Returns:
            Tuple of (center_x, center_y) in pixels.
        """
        return (self.x + self.width / 2, self.y + self.height / 2)

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        tilemap: Optional["TileMap"] = None,
    ) -> None:
        """Update player state based on input and time.

        Args:
            dt: Delta time in seconds since last frame
            keys: Current keyboard state from pygame.key.get_pressed()
            tilemap: Optional tilemap for collision detection

        Movement is 4-directional only (no diagonals) to match
        the retro game feel. If multiple directions are pressed,
        priority is: up > down > left > right.
        """
        # Calculate movement based on input
        dx, dy = 0, 0

        # Check movement keys (WASD and Arrow keys)
        # Priority: vertical movement takes precedence
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy = -1
            self.facing = "up"
        elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy = 1
            self.facing = "down"
        elif keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx = -1
            self.facing = "left"
        elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx = 1
            self.facing = "right"

        # Calculate new position
        new_x = self.x + dx * self.speed * dt
        new_y = self.y + dy * self.speed * dt

        # Check collision with tilemap if provided
        if tilemap:
            # Check if new position would collide with walls
            if not self._would_collide(new_x, new_y, tilemap):
                # No collision, apply movement
                self.x = new_x
                self.y = new_y
        else:
            # No tilemap, just apply movement (for testing)
            self.x = new_x
            self.y = new_y

    def _would_collide(self, x: float, y: float, tilemap: "TileMap") -> bool:
        """Check if player would collide with walls at given position.

        Checks the four corners of the player's bounding box to see
        if any would be inside a wall tile.

        Args:
            x: Potential X position
            y: Potential Y position
            tilemap: The tilemap to check against

        Returns:
            True if position would cause collision, False if safe.
        """
        # Check all four corners of the player's rectangle
        # This prevents clipping into walls
        corners = [
            (x, y),  # Top-left
            (x + self.width - 1, y),  # Top-right
            (x, y + self.height - 1),  # Bottom-left
            (x + self.width - 1, y + self.height - 1),  # Bottom-right
        ]

        for corner_x, corner_y in corners:
            # Convert pixel position to tile coordinates
            tile_x, tile_y = tilemap.pixel_to_tile(corner_x, corner_y)

            # Check if this tile is blocked
            if tilemap.is_blocked(tile_x, tile_y):
                return True  # Collision detected

        return False  # No collision

    def render(self, screen: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Render the player to the screen.

        Args:
            screen: The pygame surface to draw on
            offset: Camera offset (x, y) to apply to position

        Currently renders as a colored rectangle. Will be replaced
        with sprite rendering in Phase 10.
        """
        # Calculate screen position (world position - camera offset)
        screen_x = self.x - offset[0]
        screen_y = self.y - offset[1]

        # Draw placeholder rectangle
        pygame.draw.rect(
            screen,
            self.color,
            (screen_x, screen_y, self.width, self.height),
        )

        # Draw a small indicator for facing direction
        self._draw_facing_indicator(screen, screen_x, screen_y)

    def _draw_facing_indicator(
        self, screen: pygame.Surface, screen_x: float, screen_y: float
    ) -> None:
        """Draw a small triangle indicating which direction the player faces.

        Args:
            screen: The pygame surface to draw on
            screen_x: Screen X position (after camera offset)
            screen_y: Screen Y position (after camera offset)
        """
        # Center of the player
        cx = screen_x + self.width / 2
        cy = screen_y + self.height / 2

        # Triangle size
        size = self.width / 4

        # Calculate triangle points based on facing direction
        if self.facing == "up":
            points = [(cx, cy - size), (cx - size / 2, cy), (cx + size / 2, cy)]
        elif self.facing == "down":
            points = [(cx, cy + size), (cx - size / 2, cy), (cx + size / 2, cy)]
        elif self.facing == "left":
            points = [(cx - size, cy), (cx, cy - size / 2), (cx, cy + size / 2)]
        else:  # right
            points = [(cx + size, cy), (cx, cy - size / 2), (cx, cy + size / 2)]

        # Draw the triangle
        pygame.draw.polygon(screen, COLORS.WHITE, points)
