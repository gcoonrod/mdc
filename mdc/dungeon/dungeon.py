"""Dungeon protocol and ProceduralDungeon implementation.

This module provides:
- Dungeon protocol (interface) for both static and procedural dungeons
- ProceduralDungeon class for generated dungeons
- Content placement (spawn points, stairs, monsters)
"""

import logging
import random
from typing import Optional, Protocol

import pygame

from mdc.config import COLORS, TILE
from mdc.dungeon.door import Direction, Door, DoorState, DoorType, RoomState
from mdc.dungeon.generator import DungeonGenerator, DungeonGenerationError, Room, TileType

logger = logging.getLogger(__name__)


class Dungeon(Protocol):
    """Protocol that all dungeon types must implement.

    This allows GameScene to work with both TileMap (static .tmx files)
    and ProceduralDungeon (generated) interchangeably.
    """

    def get_tile(self, x: int, y: int) -> Optional[TileType]:
        """Get the tile type at a specific position.

        Args:
            x: X-coordinate in tiles
            y: Y-coordinate in tiles

        Returns:
            TileType or None if out of bounds
        """
        ...

    def is_blocked(self, x: int, y: int) -> bool:
        """Check if a tile position blocks movement.

        Args:
            x: X-coordinate in tiles
            y: Y-coordinate in tiles

        Returns:
            True if blocked (wall or out of bounds)
        """
        ...

    def get_spawn_point(self, name: str) -> Optional[tuple[int, int]]:
        """Get a named spawn point position.

        Args:
            name: Name of spawn point (e.g., "player_spawn", "stairs")

        Returns:
            Tuple of (x, y) in pixels, or None if not found
        """
        ...

    def pixel_to_tile(self, pixel_x: float, pixel_y: float) -> tuple[int, int]:
        """Convert pixel coordinates to tile coordinates.

        Args:
            pixel_x: X position in pixels
            pixel_y: Y position in pixels

        Returns:
            Tuple of (tile_x, tile_y)
        """
        ...

    def tile_to_pixel(self, tile_x: int, tile_y: int) -> tuple[int, int]:
        """Convert tile coordinates to pixel coordinates.

        Args:
            tile_x: X coordinate in tiles
            tile_y: Y coordinate in tiles

        Returns:
            Tuple of (pixel_x, pixel_y) at top-left of tile
        """
        ...

    def render(self, screen: pygame.Surface, camera_offset: tuple[int, int]) -> None:
        """Render the dungeon to the screen.

        Args:
            screen: Pygame surface to render to
            camera_offset: Camera offset in pixels (x, y)
        """
        ...


class ProceduralDungeon:
    """Procedurally generated dungeon.

    Implements the Dungeon protocol for use in GameScene.

    Attributes:
        tiles: 2D grid of tile types
        rooms: List of rooms in the dungeon
        seed: Random seed used for generation
        width: Dungeon width in tiles
        height: Dungeon height in tiles
        floor_num: Current floor number
        spawn_points: Dict of named spawn points (in pixels)
        monsters: List of monster spawn data
        loot: List of loot spawn data (for future item system)
    """

    def __init__(
        self,
        width: int,
        height: int,
        num_rooms: int,
        min_room_size: int,
        max_room_size: int,
        floor_num: int,
        seed: int,
        monster_db=None,
    ):
        """Generate a new procedural dungeon.

        Args:
            width: Dungeon width in tiles
            height: Dungeon height in tiles
            num_rooms: Target number of rooms
            min_room_size: Minimum room dimension
            max_room_size: Maximum room dimension
            floor_num: Current floor number (for difficulty scaling)
            seed: Random seed for reproducibility
            monster_db: MonsterDatabase for monster spawning (optional)
        """
        self.width = width
        self.height = height
        self.floor_num = floor_num

        logger.info(f"Generating dungeon: {width}x{height}, floor {floor_num}, seed {seed}")

        # Retry loop for connectivity and door validation
        max_retries = 10
        current_seed = seed
        generation_successful = False

        for attempt in range(max_retries):
            if attempt > 0:
                logger.warning(f"Retry attempt {attempt}/{max_retries} with seed {current_seed}")

            # Generate rooms
            self.rooms = DungeonGenerator.generate_rooms(
                width, height, num_rooms, min_room_size, max_room_size, current_seed
            )

            # Create tile grid
            self.tiles = DungeonGenerator.create_base_grid(width, height, TileType.WALL)

            # Carve rooms and corridors
            DungeonGenerator.carve_rooms(self.tiles, self.rooms)
            DungeonGenerator.carve_corridors(self.tiles, self.rooms)

            # Validate connectivity
            start = self.rooms[0].center()
            if not DungeonGenerator.is_fully_connected(self.tiles, start):
                logger.warning(f"Dungeon not fully connected (attempt {attempt + 1})")
                current_seed += 1
                continue

            # Generate doors for all rooms
            logger.debug("Detecting doors...")
            self.doors: list[Door] = []
            for room_idx in range(len(self.rooms)):
                room_doors = DungeonGenerator.detect_doors(
                    self.rooms, self.tiles, room_idx
                )
                self.doors.extend(room_doors)

            # Validate that all rooms have doors
            try:
                DungeonGenerator.validate_doors(self.rooms, self.doors)
                logger.info(f"Generated {len(self.doors)} doors for {len(self.rooms)} rooms")
                generation_successful = True
                break  # Success! Exit retry loop
            except DungeonGenerationError as e:
                logger.warning(f"Door validation failed (attempt {attempt + 1}): {e}")
                current_seed += 1
                continue

        # Check if generation succeeded
        if not generation_successful:
            raise DungeonGenerationError(
                f"Failed to generate valid dungeon after {max_retries} attempts"
            )

        # Store the successful seed
        self.seed = current_seed

        # Place content (spawn, stairs, monsters)
        self._place_content(monster_db)

        # Initialize room states
        logger.info("Initializing room states...")
        self.room_states: list[RoomState] = []

        # Count monsters per room
        monsters_per_room: dict[int, int] = {}
        for monster_id, room_idx in self.monster_room_map.items():
            monsters_per_room[room_idx] = monsters_per_room.get(room_idx, 0) + 1

        for room_idx in range(len(self.rooms)):
            # Get actual monster count for this room
            room_monster_count = monsters_per_room.get(room_idx, 0)

            room_state = RoomState(
                room_index=room_idx,
                discovered=False,  # All rooms start undiscovered
                cleared=False,
                active_monster_count=room_monster_count,
                has_boss=False,  # Will be set below for last room
            )
            self.room_states.append(room_state)

        # Extract boss room index to avoid repeated calculation
        boss_room_idx = len(self.rooms) - 1

        # Mark last room as boss room
        if self.room_states:
            self.room_states[boss_room_idx].has_boss = True
            logger.info(f"Room {boss_room_idx} designated as boss room")

        # Room tracking for player position
        self.current_room: Optional[int] = None
        self.discovered_rooms: set[int] = set()

        # Designate boss room doors
        if self.rooms:
            for door in self.doors:
                if door.room_index == boss_room_idx:
                    # Mark as boss door and lock it
                    door.door_type = DoorType.BOSS
                    door.state = DoorState.LOCKED
            logger.info(f"Designated {sum(1 for d in self.doors if d.door_type == DoorType.BOSS)} boss doors")

        logger.info(f"Dungeon generated successfully with {len(self.rooms)} rooms")

    def _place_content(self, monster_db) -> None:
        """Place spawn points, monsters, and loot in the dungeon.

        Args:
            monster_db: MonsterDatabase for monster selection
        """
        self.spawn_points = {}
        self.monsters = []
        self.monster_room_map: dict[int, int] = {}  # monster_id -> room_index
        self.loot = []  # Loot spawn points (for future item system)

        if not self.rooms:
            logger.error("No rooms to place content in!")
            return

        # Player spawn in first room (center, converted to pixels)
        px, py = self.rooms[0].center()
        self.spawn_points["player_spawn"] = (px * TILE.SCALED_SIZE, py * TILE.SCALED_SIZE)
        logger.debug(f"Player spawn: tile ({px}, {py}), pixel {self.spawn_points['player_spawn']}")

        # Stairs in last room (center, converted to pixels)
        sx, sy = self.rooms[-1].center()
        self.spawn_points["stairs"] = (sx * TILE.SCALED_SIZE, sy * TILE.SCALED_SIZE)
        logger.debug(f"Stairs: tile ({sx}, {sy}), pixel {self.spawn_points['stairs']}")

        # Place loot in some middle rooms
        self._place_loot()

        # Place monsters in middle rooms
        if monster_db:
            self._place_monsters(monster_db)
        else:
            logger.warning("No MonsterDatabase provided - skipping monster placement")

    def _place_monsters(self, monster_db) -> None:
        """Place monsters in middle rooms with difficulty scaling.

        Args:
            monster_db: MonsterDatabase for monster selection
        """
        random.seed(self.seed + 1000)  # Different seed for monster placement

        # Skip first and last rooms (player spawn and stairs)
        for room_idx, room in enumerate(self.rooms[1:-1], start=1):
            # Random monster count with floor scaling
            base_count = 1 + (self.floor_num // 5)
            num_monsters = random.randint(max(0, base_count - 1), base_count + 1)

            for _ in range(num_monsters):
                # Random position within room (not on walls)
                tx = random.randint(room.x + 1, room.x + room.width - 2)
                ty = random.randint(room.y + 1, room.y + room.height - 2)

                # Convert to pixels
                px = tx * TILE.SCALED_SIZE
                py = ty * TILE.SCALED_SIZE

                # Monster level: floor ± variance
                variance = max(1, self.floor_num // 3)
                monster_level = self.floor_num + random.randint(-variance, variance)
                monster_level = max(1, monster_level)

                # Weighted rarity selection
                species = self._select_monster_by_rarity(monster_db, self.floor_num)

                monster = {
                    'position': (px, py),
                    'level': monster_level,
                    'species': species
                }
                self.monsters.append(monster)

                # Track which room this monster is in
                monster_id = id(monster)
                self.monster_room_map[monster_id] = room_idx

        logger.info(f"Placed {len(self.monsters)} monsters across {len(self.rooms) - 2} rooms")

    def _place_loot(self) -> None:
        """Place loot spawns in dungeon rooms.

        Loot placement uses floor-based probability:
        - Early floors: ~30% chance per room
        - Deep floors: ~60% chance per room

        Loot positions are stored as pixel coordinates for future item system.
        """
        random.seed(self.seed + 2000)  # Different seed for loot placement

        # Calculate loot chance based on floor
        base_chance = 0.3 + (self.floor_num * 0.03)  # 30% + 3% per floor
        loot_chance = min(0.6, base_chance)  # Cap at 60%

        # Place loot in middle rooms (skip first and last)
        for room in self.rooms[1:-1]:
            if random.random() < loot_chance:
                # Random position within room (not on walls)
                tx = random.randint(room.x + 1, room.x + room.width - 2)
                ty = random.randint(room.y + 1, room.y + room.height - 2)

                # Convert to pixels
                px = tx * TILE.SCALED_SIZE
                py = ty * TILE.SCALED_SIZE

                # Placeholder loot data (will be expanded when item system exists)
                self.loot.append({
                    'position': (px, py),
                    'floor_level': self.floor_num,  # For loot table lookup later
                })

        logger.info(f"Placed {len(self.loot)} loot spawns (chance: {loot_chance:.1%})")

    def _select_monster_by_rarity(self, monster_db, floor_num: int) -> str:
        """Select monster species with rarity weighting.

        Args:
            monster_db: MonsterDatabase instance
            floor_num: Current floor number

        Returns:
            Monster species ID
        """
        all_monsters = monster_db.get_all_ids()
        weights = []

        # Rarity base weights
        rarity_weights = {
            'common': 100,
            'uncommon': 30,
            'rare': 5,
            'legendary': 1
        }

        for monster_id in all_monsters:
            data = monster_db.get(monster_id)
            rarity = data.rarity

            base_weight = rarity_weights.get(rarity, 50)

            # Adjust weights by floor depth
            if rarity == 'uncommon':
                base_weight += floor_num * 2
            elif rarity == 'rare':
                base_weight += floor_num * 1
            elif rarity == 'legendary':
                base_weight += max(0, (floor_num - 10))  # Only floors 10+

            weights.append(base_weight)

        return random.choices(all_monsters, weights=weights)[0]

    # Dungeon protocol implementation

    def get_tile(self, x: int, y: int) -> Optional[TileType]:
        """Get tile type at position."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.tiles[y][x]
        return None

    def is_blocked(self, x: int, y: int) -> bool:
        """Check if position blocks movement."""
        tile = self.get_tile(x, y)
        return tile is None or tile == TileType.WALL

    def get_spawn_point(self, name: str) -> Optional[tuple[int, int]]:
        """Get named spawn point in pixels."""
        return self.spawn_points.get(name)

    @property
    def pixel_width(self) -> int:
        """Get dungeon width in pixels."""
        return self.width * TILE.SCALED_SIZE

    @property
    def pixel_height(self) -> int:
        """Get dungeon height in pixels."""
        return self.height * TILE.SCALED_SIZE

    def pixel_to_tile(self, pixel_x: float, pixel_y: float) -> tuple[int, int]:
        """Convert pixel coordinates to tile coordinates.

        Args:
            pixel_x: X position in pixels
            pixel_y: Y position in pixels

        Returns:
            Tuple of (tile_x, tile_y)
        """
        tile_x = int(pixel_x // TILE.SCALED_SIZE)
        tile_y = int(pixel_y // TILE.SCALED_SIZE)
        return (tile_x, tile_y)

    def tile_to_pixel(self, tile_x: int, tile_y: int) -> tuple[int, int]:
        """Convert tile coordinates to pixel coordinates (top-left of tile).

        Args:
            tile_x: X coordinate in tiles
            tile_y: Y coordinate in tiles

        Returns:
            Tuple of (pixel_x, pixel_y)
        """
        pixel_x = tile_x * TILE.SCALED_SIZE
        pixel_y = tile_y * TILE.SCALED_SIZE
        return (pixel_x, pixel_y)

    def update_current_room(self, player_pos: tuple[int, int]) -> Optional[int]:
        """Determine which room player is in (if any).

        Automatically triggers room entry when player enters a new room.

        Args:
            player_pos: Player position in pixels (x, y)

        Returns:
            Room index if in room, None if in corridor
        """
        tile_x, tile_y = self.pixel_to_tile(player_pos[0], player_pos[1])

        for idx, room in enumerate(self.rooms):
            if room.contains_point(tile_x, tile_y):
                # Check if this is a new room
                if idx != self.current_room:
                    self.on_room_entry(idx)
                return idx

        # In corridor
        if self.current_room is not None:
            self.current_room = None

        return None

    def on_room_entry(self, room_idx: int) -> None:
        """Handle player entering a room.

        Marks room as discovered and locks doors if room has monsters.

        Args:
            room_idx: Index of room being entered
        """
        room_state = self.room_states[room_idx]

        # First time entering this room
        if not room_state.discovered:
            room_state.discovered = True
            self.discovered_rooms.add(room_idx)
            logger.debug(f"Discovered room {room_idx}")

            # Lock doors if room has monsters
            if room_state.active_monster_count > 0:
                self._lock_room_doors(room_idx)
                logger.debug(
                    f"Locked doors to room {room_idx} "
                    f"({room_state.active_monster_count} monsters)"
                )

        # Update current room
        self.current_room = room_idx

    def _lock_room_doors(self, room_idx: int) -> None:
        """Lock all doors leading to a room.

        Args:
            room_idx: Index of room whose doors to lock
        """
        for door in self.doors:
            if door.room_index == room_idx and door.door_type != DoorType.BOSS:
                door.state = DoorState.LOCKED

    def _unlock_room_doors(self, room_idx: int) -> None:
        """Unlock all doors leading to a room.

        Args:
            room_idx: Index of room whose doors to unlock
        """
        for door in self.doors:
            if door.room_index == room_idx and door.door_type != DoorType.BOSS:
                door.state = DoorState.OPEN

    def _check_boss_door_unlock(self) -> None:
        """Check if boss door should be unlocked.

        Boss door unlocks when all non-boss rooms with monsters are cleared.
        Rooms with no monsters are considered already cleared.
        """
        # Check if all non-boss rooms with monsters are cleared
        all_cleared = True
        for room_state in self.room_states:
            if not room_state.has_boss:
                # Room must be cleared OR have no monsters to count as "cleared"
                if not room_state.cleared and room_state.active_monster_count > 0:
                    all_cleared = False
                    break

        if all_cleared:
            # Unlock boss doors
            boss_room_idx = len(self.rooms) - 1
            for door in self.doors:
                if door.room_index == boss_room_idx and door.door_type == DoorType.BOSS:
                    door.state = DoorState.OPEN

            logger.info("All rooms cleared - boss door unlocked")

    def on_monster_defeated(self, monster: dict) -> None:
        """Handle monster defeat/capture.

        Updates room state and unlocks doors if room is cleared.

        Args:
            monster: Monster dict that was defeated/captured
        """
        # Find which room this monster was in
        monster_id = id(monster)
        if monster_id not in self.monster_room_map:
            logger.warning(f"Monster {monster_id} not found in monster_room_map")
            return

        room_idx = self.monster_room_map[monster_id]
        room_state = self.room_states[room_idx]

        # Decrement active monster count
        room_state.active_monster_count = max(0, room_state.active_monster_count - 1)

        # Remove from tracking
        del self.monster_room_map[monster_id]

        # Check if room is now cleared
        if room_state.active_monster_count == 0:
            room_state.cleared = True
            self._unlock_room_doors(room_idx)
            logger.info(f"Room {room_idx} cleared - doors unlocked")

            # Check if all non-boss rooms are cleared (unlock boss door)
            self._check_boss_door_unlock()

    def render(self, screen: pygame.Surface, camera_offset: tuple[int, int]) -> None:
        """Render dungeon tiles to screen.

        Args:
            screen: Pygame surface to render to
            camera_offset: Camera offset in pixels (x, y)
        """
        tile_size = TILE.SCALED_SIZE
        cam_x, cam_y = camera_offset

        # Only render tiles visible on screen
        start_x = max(0, cam_x // tile_size)
        start_y = max(0, cam_y // tile_size)
        end_x = min(self.width, (cam_x + screen.get_width()) // tile_size + 1)
        end_y = min(self.height, (cam_y + screen.get_height()) // tile_size + 1)

        for y in range(start_y, end_y):
            for x in range(start_x, end_x):
                # Get tile color
                tile = self.tiles[y][x]
                if tile == TileType.WALL:
                    color = COLORS.WALL
                else:  # FLOOR
                    color = COLORS.FLOOR

                # Calculate screen position
                screen_x = x * tile_size - cam_x
                screen_y = y * tile_size - cam_y

                # Draw tile
                pygame.draw.rect(
                    screen,
                    color,
                    (screen_x, screen_y, tile_size, tile_size)
                )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"ProceduralDungeon({self.width}x{self.height}, "
            f"{len(self.rooms)} rooms, {len(self.doors)} doors, "
            f"floor={self.floor_num}, seed={self.seed})"
        )
