"""Game scene for dungeon exploration.

This scene contains the main gameplay: exploring dungeons,
encountering monsters, collecting loot, etc.

In later phases, this will also trigger transitions to:
- CombatScene when encountering enemies
- InventoryScene when opening inventory
- MapScene when viewing the map
"""

import pygame

from mdc.config import ASSETS_DIR, COLORS, DEBUG, DISPLAY
from mdc.core.camera import Camera
from mdc.dungeon.tilemap import TileMap
from mdc.entities.player import Player
from mdc.scenes.base import Scene


class GameScene(Scene):
    """The main dungeon exploration scene.

    Handles:
    - Player movement and collision
    - Tilemap rendering
    - Camera positioning
    - Transitioning to other scenes (combat, pause, etc.)

    Attributes:
        tilemap: The current dungeon map
        player: The player entity
        camera: The camera system
        debug_font: Font for debug display
    """

    def __init__(self, manager, screen: pygame.Surface) -> None:
        """Initialize the game scene.

        Args:
            manager: The SceneManager
            screen: The pygame display surface
        """
        super().__init__(manager, screen)

        # Font for debug info
        self.debug_font = pygame.font.Font(None, 36)

        # Game objects (will be initialized in on_enter)
        self.tilemap = None
        self.player = None
        self.camera = None

    def on_enter(self) -> None:
        """Initialize game objects when entering the scene."""
        # Load the tilemap
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        self.tilemap = TileMap(map_path)

        # Get player spawn point from map
        spawn = self.tilemap.get_spawn_point("player_spawn")
        if spawn:
            player_x, player_y = spawn
        else:
            player_x = DISPLAY.WIDTH // 2
            player_y = DISPLAY.HEIGHT // 2

        # Create player at spawn point
        self.player = Player(x=player_x, y=player_y)

        # Set up camera - center the map on screen
        self.camera = Camera(DISPLAY.WIDTH, DISPLAY.HEIGHT)
        self._center_camera_on_map()

    def _center_camera_on_map(self) -> None:
        """Position camera to center the map on screen."""
        # Calculate offset to center the map
        offset_x = min(0, (self.tilemap.pixel_width - DISPLAY.WIDTH) // 2)
        offset_y = min(0, (self.tilemap.pixel_height - DISPLAY.HEIGHT) // 2)

        # Set camera position
        self.camera.x = offset_x
        self.camera.y = offset_y

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Handle game scene events.

        Args:
            events: List of pygame events
        """
        for event in events:
            if event.type == pygame.QUIT:
                self.manager.quit()

            elif event.type == pygame.KEYDOWN:
                # Escape opens pause menu
                if event.key == pygame.K_ESCAPE:
                    # Import here to avoid circular imports
                    from mdc.scenes.pause import PauseScene

                    self.manager.push(PauseScene(self.manager, self.screen))

                # Test combat trigger (Phase 4 testing)
                if event.key == pygame.K_c:
                    self._trigger_test_combat()

                # Debug toggles
                if event.key == pygame.K_F1:
                    DEBUG.SHOW_FPS = not DEBUG.SHOW_FPS
                if event.key == pygame.K_F2:
                    DEBUG.SHOW_GRID = not DEBUG.SHOW_GRID

    def update(self, dt: float) -> None:
        """Update game logic.

        Args:
            dt: Delta time in seconds
        """
        # Get currently held keys for movement
        keys = pygame.key.get_pressed()

        # Update player (handles movement and collision)
        self.player.update(dt, keys, self.tilemap)

        # Camera stays fixed on the map

    def render(self) -> None:
        """Render the game scene."""
        # Clear screen
        self.screen.fill(COLORS.UI_BG)

        # Get camera offset
        offset = self.camera.get_offset()

        # Render world
        self._render_world(offset)

        # Render UI
        self._render_ui()

        # Render debug info
        if DEBUG.SHOW_FPS:
            self._render_debug()

    def _render_world(self, offset: tuple[int, int]) -> None:
        """Render the game world with camera offset.

        Args:
            offset: Camera offset (x, y)
        """
        # Draw tilemap (background)
        self.tilemap.render(self.screen, offset)

        # Draw player (on top of tilemap)
        self.player.render(self.screen, offset)

        # Draw debug grid if enabled
        if DEBUG.SHOW_GRID:
            self._render_grid(offset)

    def _render_grid(self, offset: tuple[int, int]) -> None:
        """Render debug grid showing tile boundaries.

        Args:
            offset: Camera offset (x, y)
        """
        from mdc.config import TILE

        tile_size = TILE.SCALED_SIZE

        # Calculate grid line positions with offset
        start_x = offset[0] % tile_size
        start_y = offset[1] % tile_size

        # Vertical lines
        for x in range(int(-start_x), DISPLAY.WIDTH + tile_size, tile_size):
            pygame.draw.line(
                self.screen,
                (60, 60, 70),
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
        """Render UI elements (HUD, etc.)."""
        # Placeholder for HUD (Phase 8)
        pass

    def _render_debug(self) -> None:
        """Render debug information."""
        # FPS counter
        from mdc.core.game import Game

        # Since we don't have access to clock here, we'll add it later
        # For now, just show player position
        pos_text = self.debug_font.render(
            f"Pos: ({self.player.x:.0f}, {self.player.y:.0f})",
            True,
            COLORS.WHITE,
        )
        self.screen.blit(pos_text, (10, 10))

    def on_pause(self) -> None:
        """Called when pause menu is opened."""
        # Could dim the game or pause animations here
        pass

    def on_resume(self) -> None:
        """Called when returning from pause menu."""
        # Could restore brightness or resume animations
        pass

    def _trigger_test_combat(self) -> None:
        """Trigger a test combat encounter (Phase 4 testing).

        Creates a simple test battle with one player and one enemy.
        Press 'C' during gameplay to trigger.
        """
        # Import here to avoid circular imports
        from mdc.scenes.combat import CombatScene
        from mdc.systems.combat import Combatant, Stats

        # Create player combatant
        player_stats = Stats(hp=100, max_hp=100, atk=15, defense=5, spd=10)
        player = Combatant("Hero", player_stats)

        # Create enemy combatant
        enemy_stats = Stats(hp=50, max_hp=50, atk=10, defense=3, spd=8)
        enemy = Combatant("Goblin", enemy_stats)

        # Create combat scene with parties
        combat_scene = CombatScene(
            self.manager,
            self.screen,
            player_party=[player],
            enemy_party=[enemy],
        )

        # Push combat scene onto the stack
        self.manager.push(combat_scene)
