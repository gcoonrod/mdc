"""Camera system for viewport management.

The camera determines what portion of the game world is visible on screen.
It follows the player, keeping them centered (or near-centered) in the viewport.

Key concepts:
- World coordinates: The absolute position in the game world
- Screen coordinates: The position on the display (0,0 is top-left of window)
- Camera offset: Subtracted from world coords to get screen coords

Example:
    If player is at world position (500, 300) and camera offset is (300, 100),
    the player appears at screen position (200, 200).
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mdc.entities.player import Player


class Camera:
    """Camera that follows a target and provides rendering offsets.

    The camera calculates an offset that, when subtracted from world
    positions, gives screen positions. This creates the effect of
    the camera "moving" through the world.

    Attributes:
        width: Viewport width in pixels
        height: Viewport height in pixels
        x: Camera X position (top-left of viewport in world coords)
        y: Camera Y position (top-left of viewport in world coords)

    The camera position represents where the top-left corner of the
    screen is in world coordinates.
    """

    def __init__(self, width: int, height: int) -> None:
        """Initialize the camera with viewport dimensions.

        Args:
            width: Viewport width (usually screen width)
            height: Viewport height (usually screen height)
        """
        self.width = width
        self.height = height

        # Camera position in world coordinates
        self.x = 0.0
        self.y = 0.0

    def follow(self, target: "Player") -> None:
        """Update camera position to follow a target.

        Centers the camera on the target's position. The target
        (usually the player) will appear in the center of the screen.

        Args:
            target: The entity to follow (must have x, y, width, height)

        Note: In later phases, this will be enhanced to:
        - Smoothly lerp to the target (less jarring)
        - Clamp to map boundaries (don't show void)
        - Add deadzone (don't move until target reaches edge)
        """
        # Get target's center position
        target_center_x = target.x + target.width / 2
        target_center_y = target.y + target.height / 2

        # Position camera so target is centered
        # Camera (x, y) is the top-left of the viewport
        self.x = target_center_x - self.width / 2
        self.y = target_center_y - self.height / 2

    def get_offset(self) -> tuple[int, int]:
        """Get the current camera offset for rendering.

        The offset should be subtracted from world positions to get
        screen positions:
            screen_pos = world_pos - offset

        Returns:
            Tuple of (x_offset, y_offset) as integers for pixel-perfect rendering.
        """
        return (int(self.x), int(self.y))

    def world_to_screen(self, world_x: float, world_y: float) -> tuple[int, int]:
        """Convert world coordinates to screen coordinates.

        Args:
            world_x: X position in world space
            world_y: Y position in world space

        Returns:
            Tuple of (screen_x, screen_y) as integers.
        """
        return (int(world_x - self.x), int(world_y - self.y))

    def screen_to_world(self, screen_x: int, screen_y: int) -> tuple[float, float]:
        """Convert screen coordinates to world coordinates.

        Useful for mouse input - convert click position to world position.

        Args:
            screen_x: X position on screen
            screen_y: Y position on screen

        Returns:
            Tuple of (world_x, world_y) as floats.
        """
        return (screen_x + self.x, screen_y + self.y)

    def is_visible(
        self, x: float, y: float, width: float = 0, height: float = 0
    ) -> bool:
        """Check if a rectangle is visible in the viewport.

        Useful for culling - don't render objects outside the camera view.

        Args:
            x: World X position of the object
            y: World Y position of the object
            width: Object width (default 0 for point check)
            height: Object height (default 0 for point check)

        Returns:
            True if any part of the rectangle is within the viewport.
        """
        # Check if rectangles overlap
        return (
            x + width > self.x
            and x < self.x + self.width
            and y + height > self.y
            and y < self.y + self.height
        )
