"""Core game class managing the main game loop.

The Game class encapsulates the entire game lifecycle:
- Initialization of pygame and game systems
- The main loop (events → update → render)
- Clean shutdown

This is the "engine" that drives everything else.
"""

import pygame

from mdc.config import ASSETS_DIR, COLORS, DEBUG, DISPLAY
from mdc.core.camera import Camera
from mdc.dungeon.tilemap import TileMap
from mdc.entities.player import Player


class Game:
    """Main game class that manages the game loop and core systems.

    The game loop follows the classic pattern:
    1. handle_events() - Process input from keyboard/mouse/window
    2. update(dt) - Update game logic with delta time
    3. render() - Draw everything to the screen
    4. tick() - Control frame rate and get delta time

    Attributes:
        running: Whether the game loop should continue
        screen: The pygame display surface
        clock: Pygame clock for frame rate control
        player: The player entity
        camera: Camera for viewport management
    """

    def __init__(self) -> None:
        """Initialize pygame and create game objects."""
        # Initialize pygame
        pygame.init()

        # Create the display
        self.screen = pygame.display.set_mode((DISPLAY.WIDTH, DISPLAY.HEIGHT))
        pygame.display.set_caption(DISPLAY.TITLE)

        # Frame rate control
        self.clock = pygame.time.Clock()

        # Game state
        self.running = True

        # Debug font
        self.debug_font = pygame.font.Font(None, 36)

        # Create game objects
        self._init_game_objects()

    def _init_game_objects(self) -> None:
        """Initialize all game objects.

        Separated from __init__ for clarity and potential reset functionality.
        """
        # Load the tilemap
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        self.tilemap = TileMap(map_path)

        # Get player spawn point from map, or default to center
        spawn = self.tilemap.get_spawn_point("player_spawn")
        if spawn:
            player_x, player_y = spawn
        else:
            player_x = DISPLAY.WIDTH // 2
            player_y = DISPLAY.HEIGHT // 2

        # Create player at spawn point
        self.player = Player(x=player_x, y=player_y)

        # Set up camera - for small maps, center the map on screen
        self.camera = Camera(DISPLAY.WIDTH, DISPLAY.HEIGHT)
        self._center_camera_on_map()

    def _center_camera_on_map(self) -> None:
        """Position camera to center the map on screen.

        For maps smaller than the screen, this centers them.
        For maps larger than the screen, this shows the top-left portion.

        The camera offset uses negative values to shift the map right/down.
        """
        # Calculate how much to offset to center the map
        # If map is smaller than screen, offset is negative (shift map right/down)
        # If map is larger than screen, offset is 0 (show top-left)
        offset_x = min(0, (self.tilemap.pixel_width - DISPLAY.WIDTH) // 2)
        offset_y = min(0, (self.tilemap.pixel_height - DISPLAY.HEIGHT) // 2)

        # Set camera position (negative offset centers small maps)
        self.camera.x = offset_x
        self.camera.y = offset_y

    def run(self) -> None:
        """Run the main game loop.

        This is the heart of the game - it runs continuously until
        the game is quit. Each iteration:
        1. Processes all pending events
        2. Updates game state based on elapsed time
        3. Renders everything to the screen
        4. Waits to maintain target frame rate
        """
        while self.running:
            # Get delta time (time since last frame in seconds)
            # tick() returns milliseconds, so divide by 1000
            dt = self.clock.tick(DISPLAY.FPS) / 1000.0

            # Process events (input, window events, etc.)
            self.handle_events()

            # Update game logic
            self.update(dt)

            # Draw everything
            self.render()

        # Clean up when loop exits
        self.quit()

    def handle_events(self) -> None:
        """Process all pending pygame events.

        Events include:
        - QUIT: Window close button clicked
        - KEYDOWN/KEYUP: Keyboard input
        - Mouse events (not used yet)

        Movement is handled via get_pressed() in update() for smooth movement,
        but single-press actions (like pause) are handled here.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                # Single-press actions
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                # Debug toggles
                if event.key == pygame.K_F1:
                    DEBUG.SHOW_FPS = not DEBUG.SHOW_FPS
                if event.key == pygame.K_F2:
                    DEBUG.SHOW_GRID = not DEBUG.SHOW_GRID

    def update(self, dt: float) -> None:
        """Update all game logic.

        Args:
            dt: Delta time in seconds since last frame.
                Used for frame-rate independent movement.

        This method updates:
        - Player movement based on held keys
        - Camera position to follow player
        - (Future: enemies, animations, timers, etc.)
        """
        # Get currently held keys for smooth movement
        keys = pygame.key.get_pressed()

        # Update player (handles its own movement and collision)
        self.player.update(dt, keys, self.tilemap)

        # Camera stays fixed on the map (doesn't follow player)

    def render(self) -> None:
        """Render all game objects to the screen.

        Rendering order matters! Draw in this order:
        1. Clear screen (background)
        2. World objects (tiles, entities) - offset by camera
        3. UI elements (HUD, menus) - NOT offset by camera
        4. Debug overlays

        Finally, flip() the display to show the frame.
        """
        # Clear screen with background color
        self.screen.fill(COLORS.UI_BG)

        # Draw game world (offset by camera)
        self._render_world()

        # Draw UI (not offset by camera)
        self._render_ui()

        # Draw debug info
        if DEBUG.SHOW_FPS:
            self._render_debug()

        # Flip the display (show what we drew)
        pygame.display.flip()

    def _render_world(self) -> None:
        """Render world objects with camera offset.

        Everything in the game world is drawn relative to the camera.
        This creates the effect of the camera "following" the player.

        Render order (back to front):
        1. Tilemap layers (ground, decorations)
        2. Player
        3. Debug overlays (grid)
        """
        # Get camera offset
        offset = self.camera.get_offset()

        # Draw tilemap (background)
        self.tilemap.render(self.screen, offset)

        # Draw player (on top of tilemap)
        self.player.render(self.screen, offset)

        # Draw debug grid if enabled (on top of everything)
        if DEBUG.SHOW_GRID:
            self._render_grid(offset)

    def _render_grid(self, offset: tuple[int, int]) -> None:
        """Render a debug grid showing tile boundaries.

        Args:
            offset: Camera offset (x, y) to apply to grid lines.
        """
        from mdc.config import TILE

        tile_size = TILE.SCALED_SIZE

        # Calculate grid line positions with offset
        # We need to draw enough lines to cover the screen
        start_x = offset[0] % tile_size
        start_y = offset[1] % tile_size

        # Vertical lines
        for x in range(int(-start_x), DISPLAY.WIDTH + tile_size, tile_size):
            pygame.draw.line(
                self.screen,
                (60, 60, 70),  # Subtle gray
                (x, 0),
                (x, DISPLAY.HEIGHT),
            )

        # Horizontal lines
        for y in range(int(-start_y), DISPLAY.HEIGHT + tile_size, tile_size):
            pygame.draw.line(
                self.screen,
                (60, 60, 70),
                (0, y),
                (DISPLAY.WIDTH, y),
            )

    def _render_ui(self) -> None:
        """Render UI elements (not affected by camera).

        UI elements are drawn in screen space, not world space.
        This includes HUD, menus, dialog boxes, etc.
        """
        # Placeholder - will add HUD elements later
        pass

    def _render_debug(self) -> None:
        """Render debug information overlay."""
        # FPS counter
        fps = self.clock.get_fps()
        fps_text = self.debug_font.render(f"FPS: {fps:.1f}", True, COLORS.WHITE)
        self.screen.blit(fps_text, (10, 10))

        # Player position
        pos_text = self.debug_font.render(
            f"Pos: ({self.player.x:.0f}, {self.player.y:.0f})",
            True,
            COLORS.WHITE,
        )
        self.screen.blit(pos_text, (10, 40))

    def quit(self) -> None:
        """Clean up and exit the game."""
        pygame.quit()
