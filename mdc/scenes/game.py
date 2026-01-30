"""Game scene for dungeon exploration.

This scene contains the main gameplay: exploring dungeons,
encountering monsters, collecting loot, etc.

In later phases, this will also trigger transitions to:
- CombatScene when encountering enemies
- InventoryScene when opening inventory
- MapScene when viewing the map
"""

import logging
import random

import pygame

from mdc.config import ASSETS_DIR, COLORS, DEBUG, DISPLAY, DUNGEON, TILE
from mdc.core.camera import Camera
from mdc.dungeon.dungeon import ProceduralDungeon
from mdc.dungeon.tilemap import TileMap
from mdc.entities.player import Player
from mdc.scenes.base import Scene

logger = logging.getLogger(__name__)


class GameScene(Scene):
    """The main dungeon exploration scene.

    Handles:
    - Player movement and collision
    - Dungeon rendering (static or procedural)
    - Camera positioning
    - Transitioning to other scenes (combat, pause, etc.)

    Attributes:
        dungeon: The current dungeon (TileMap or ProceduralDungeon)
        player: The player entity
        camera: The camera system
        party: The player's monster party
        current_floor: Current dungeon floor number (for procedural generation)
        debug_font: Font for debug display
    """

    def __init__(self, manager, screen: pygame.Surface, floor: int = 1) -> None:
        """Initialize the game scene.

        Args:
            manager: The SceneManager
            screen: The pygame display surface
            floor: Starting floor number (default: 1)
        """
        super().__init__(manager, screen)

        # Font for debug info
        self.debug_font = pygame.font.Font(None, 36)

        # Game objects (will be initialized in on_enter)
        self.dungeon = None  # Renamed from tilemap for clarity
        self.player = None
        self.camera = None
        self.party = None  # Player's monster party
        self.current_floor = floor  # Track current floor for procedural generation

    def on_enter(self) -> None:
        """Initialize game objects when entering the scene."""
        # Load monster database (needed for procedural dungeons)
        from mdc.utils.monster_loader import MonsterDatabase
        monster_db = MonsterDatabase()

        # Choose dungeon type based on config
        if DUNGEON.USE_PROCEDURAL:
            # Generate procedural dungeon
            logger.info(f"Generating procedural dungeon for floor {self.current_floor}")

            # Randomize dungeon dimensions
            width = random.randint(DUNGEON.MIN_FLOOR_WIDTH, DUNGEON.MAX_FLOOR_WIDTH)
            height = random.randint(DUNGEON.MIN_FLOOR_HEIGHT, DUNGEON.MAX_FLOOR_HEIGHT)
            num_rooms = random.randint(DUNGEON.MIN_ROOMS, DUNGEON.MAX_ROOMS)

            # Use floor number as base for seed (add time for variety between runs)
            import time
            seed = int(time.time()) + self.current_floor

            self.dungeon = ProceduralDungeon(
                width=width,
                height=height,
                num_rooms=num_rooms,
                min_room_size=DUNGEON.MIN_ROOM_SIZE,
                max_room_size=DUNGEON.MAX_ROOM_SIZE,
                floor_num=self.current_floor,
                seed=seed,
                monster_db=monster_db
            )
            logger.info(f"Generated dungeon: {width}x{height}, {len(self.dungeon.rooms)} rooms, seed={seed}")
        else:
            # Load static tilemap
            map_path = ASSETS_DIR / "maps" / "test-room.tmx"
            self.dungeon = TileMap(map_path)
            logger.info(f"Loaded static tilemap: {map_path}")

        # Get player spawn point from dungeon
        spawn = self.dungeon.get_spawn_point("player_spawn")
        if spawn:
            player_x, player_y = spawn
        else:
            player_x = DISPLAY.WIDTH // 2
            player_y = DISPLAY.HEIGHT // 2

        # Create player at spawn point
        self.player = Player(x=player_x, y=player_y)

        # Initialize player's monster party
        from mdc.systems.party import Party
        from mdc.systems.save_system import SaveSystem
        from mdc.utils.monster_loader import MonsterDatabase

        self.party = Party(max_size=4)
        db = MonsterDatabase()

        # Try to load meta-progression (kept monster from previous run)
        save_system = SaveSystem()
        save_data = save_system.load_game()

        if save_data and save_data.get("party"):
            # Load kept monster(s) from previous run
            logger.info("Loading meta-progression from previous run")
            save_system.restore_party(save_data, self.party, db)
            logger.info(
                f"Restored {len(self.party)} monster(s) from meta-progression"
            )
        else:
            # First run - give player a starter monster
            from mdc.config import PROGRESSION

            logger.info(f"First run - creating starter monster: {PROGRESSION.STARTER_MONSTER}")
            starter = db.create_monster(
                PROGRESSION.STARTER_MONSTER,
                level=PROGRESSION.STARTER_LEVEL,
                nickname="Starter"
            )
            if starter:
                self.party.add(starter)
            else:
                logger.error(f"Failed to create starter monster '{PROGRESSION.STARTER_MONSTER}'! Check monster ID.")

        # Set up camera
        self.camera = Camera(DISPLAY.WIDTH, DISPLAY.HEIGHT)

        # For procedural dungeons, follow the player
        # For static maps, center the map on screen
        if DUNGEON.USE_PROCEDURAL:
            self.camera.follow(self.player)
        else:
            self._center_camera_on_map()

    def _center_camera_on_map(self) -> None:
        """Position camera to center the map on screen (for static maps)."""
        # Calculate offset to center the map
        offset_x = min(0, (self.dungeon.pixel_width - DISPLAY.WIDTH) // 2)
        offset_y = min(0, (self.dungeon.pixel_height - DISPLAY.HEIGHT) // 2)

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

                # P opens party menu
                if event.key == pygame.K_p:
                    # Import here to avoid circular imports
                    from mdc.scenes.party import PartyScene

                    self.manager.push(PartyScene(self.manager, self.screen, self))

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
        self.player.update(dt, keys, self.dungeon)

        # Update camera (follow player in procedural dungeons)
        if DUNGEON.USE_PROCEDURAL:
            self.camera.follow(self.player)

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
        self.dungeon.render(self.screen, offset)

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
        """Trigger a test combat encounter (Phase 5 monster battles).

        Creates a battle with player + monsters vs wild enemies.
        Press 'C' during gameplay to trigger.
        """
        # Import here to avoid circular imports
        from mdc.scenes.combat import CombatScene
        from mdc.systems.combat import Combatant, Stats
        from mdc.utils.monster_loader import MonsterDatabase

        # Load monster database
        db = MonsterDatabase()

        # Create wild enemy monsters (random selection for variety)
        import random

        enemy_ids = ["slime", "bat", "wolf"]
        enemy_id = random.choice(enemy_ids)
        wild_enemy = db.create_monster(enemy_id, level=random.randint(3, 6))

        if not wild_enemy:
            print(f"Failed to create enemy: {enemy_id}")
            return

        # Build player party: Player character + monsters
        # Player character fights alongside their monsters
        from mdc.config import PLAYER

        player_stats = Stats(
            hp=PLAYER.START_HP,
            max_hp=PLAYER.START_HP,
            atk=PLAYER.START_ATK,
            defense=PLAYER.START_DEF,
            spd=PLAYER.START_SPD,
        )
        player_combatant = Combatant("Hero", player_stats)

        logger.info("=== ENTERING COMBAT ===")
        logger.info(f"Party size: {len(self.party)}")
        logger.info(f"Party contents: {[(m.display_name, m.id) for m in self.party.monsters]}")
        logger.info(f"Alive monsters: {[(m.display_name, m.id) for m in self.party.get_alive_monsters()]}")

        # Get alive monsters to fight alongside player
        monster_combatants = []
        if self.party and self.party.has_alive_monsters():
            monster_combatants = self.party.get_alive_monsters()
            logger.debug(f"Monster combatants for battle: {[(m.display_name, m.id) for m in monster_combatants]}")
        else:
            logger.warning("NO ALIVE MONSTERS!")
        logger.info("======================\n")

        # Create combat scene with player + monsters vs enemies
        combat_scene = CombatScene(
            self.manager,
            self.screen,
            player_combatant=player_combatant,  # Player character
            player_monsters=monster_combatants,  # Player's monsters
            enemy_party=[wild_enemy],
            game_scene=self,  # Pass reference for party updates
        )

        # Push combat scene onto the stack
        self.manager.push(combat_scene)
