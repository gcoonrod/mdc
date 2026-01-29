# Procedural Dungeon Generation Design

**Date**: 2026-01-29
**Phase**: 7 - Procedural Dungeon Generation
**Status**: Design Complete, Ready for Implementation

## Overview

Implement procedural dungeon generation for the roguelite game using a simple room scatter algorithm with direct-line corridor carving. The system is designed to be modular, allowing future migration to more complex algorithms (e.g., BSP) without major refactoring.

## Goals

- Generate random, playable dungeons with guaranteed connectivity
- Use seeded randomness for reproducibility
- Scale difficulty with floor number
- Maintain clean separation from existing TileMap system
- Easy to test and debug

## Architecture

### Component Structure

Introduce a `Dungeon` protocol (interface) that both `TileMap` and `ProceduralDungeon` implement:

```python
class Dungeon(Protocol):
    def get_tile(self, x: int, y: int) -> TileType
    def is_blocked(self, x: int, y: int) -> bool
    def get_spawn_point(self, name: str) -> Optional[tuple[int, int]]
    def render(self, screen: Surface, camera_offset: tuple[int, int]) -> None
```

### New Classes

1. **`ProceduralDungeon`** - Main dungeon class
   - Stores dungeon data as 2D list: `self.tiles: list[list[TileType]]`
   - Implements Dungeon protocol
   - Handles rendering directly (no PyTMX dependency)
   - Stores content placement (spawn points, stairs, monsters)

2. **`DungeonGenerator`** - Pure generation algorithm
   - Stateless class with static methods
   - Takes seed + parameters (width, height, room_count)
   - Returns dungeon data structure
   - Easy to unit test in isolation

3. **`Room` dataclass** - Represents rectangular room
   - Fields: `x, y, width, height`
   - Methods: `center()`, `overlaps(other, buffer)`, `contains_point(x, y)`

### Integration

- `GameScene` uses `ProceduralDungeon` instead of loading .tmx file
- Keep `TileMap` for future hand-crafted levels (boss rooms, tutorials)
- Both implement common `Dungeon` interface
- Existing collision and rendering systems work with either

## Generation Algorithm

### Room Placement (Try-Until-Success)

```python
def generate_rooms(width, height, num_rooms, min_size, max_size, seed):
    random.seed(seed)
    rooms = []
    max_attempts = num_rooms * 10  # 10 attempts per desired room

    for attempt in range(max_attempts):
        # Generate random room dimensions
        w = random.randint(min_size, max_size)
        h = random.randint(min_size, max_size)
        x = random.randint(1, width - w - 1)
        y = random.randint(1, height - h - 1)

        new_room = Room(x, y, w, h)

        # Check for overlaps (with 2-tile buffer for walls)
        if not any(new_room.overlaps(r, buffer=2) for r in rooms):
            rooms.append(new_room)

        if len(rooms) >= num_rooms:
            break

    return rooms
```

**Key Features:**
- Try-until-success with attempt limit
- 2-tile buffer between rooms prevents thin walls
- Guaranteed to succeed or fail gracefully
- Deterministic with seed

### Corridor Generation (Direct Line Carving)

Uses Bresenham's line algorithm to carve straight corridors between room centers:

```python
def connect_rooms(tiles, room_a, room_b):
    # Get room centers
    x1, y1 = room_a.center()
    x2, y2 = room_b.center()

    # Bresenham's line algorithm
    points = bresenham_line(x1, y1, x2, y2)

    # Carve corridor (set tiles to FLOOR)
    for x, y in points:
        tiles[y][x] = FLOOR
        # Also carve 1 tile on each side for 3-tile wide corridor
        if y > 0:
            tiles[y-1][x] = FLOOR
        if y < len(tiles) - 1:
            tiles[y+1][x] = FLOOR
```

**Key Features:**
- Direct diagonal corridors using Bresenham's algorithm
- 3 tiles wide (center + 1 each side)
- Connect each room to next in sequence (linear chain)
- Simpler than L-shaped corridors
- Creates interesting diagonal paths

## Content Placement

### Spawn Point Strategy

**First/Last Room Pattern:**
- Player spawns in first room (center)
- Stairs in last room (center)
- Monsters scattered in middle rooms
- Clear progression through dungeon

### Monster Placement with Rarity Weighting

```python
def place_content(rooms, floor_num, monster_db):
    # Player spawn in first room
    player_spawn = rooms[0].center()

    # Stairs in last room
    stairs = rooms[-1].center()

    # Monsters in middle rooms
    monsters = []
    for room in rooms[1:-1]:
        # Random monster count with floor scaling
        # Early floors: 0-2 monsters, Late floors: 1-4 monsters
        base_count = 1 + (floor_num // 5)
        num_monsters = random.randint(max(0, base_count - 1), base_count + 1)

        for _ in range(num_monsters):
            # Random position within room (not on walls)
            x = random.randint(room.x + 1, room.x + room.width - 2)
            y = random.randint(room.y + 1, room.y + room.height - 2)

            # Monster level: floor ± variance
            variance = max(1, floor_num // 3)
            monster_level = floor_num + random.randint(-variance, variance)
            monster_level = max(1, monster_level)

            # Weighted rarity selection
            species = select_monster_by_rarity(monster_db, floor_num)

            monsters.append({
                'position': (x, y),
                'level': monster_level,
                'species': species
            })

    return {
        'player_spawn': player_spawn,
        'stairs': stairs,
        'monsters': monsters
    }
```

### Rarity Weighting System

```python
def select_monster_by_rarity(monster_db, floor_num):
    """Select monster with rarity weighting.

    Early floors: mostly common, rare uncommon
    Late floors: more uncommon/rare, occasional legendary
    """
    all_monsters = monster_db.get_all_ids()
    weights = []

    for monster_id in all_monsters:
        data = monster_db.get(monster_id)
        rarity = data.rarity

        # Base rarity weights
        rarity_weights = {
            'common': 100,
            'uncommon': 30,
            'rare': 5,
            'legendary': 1
        }

        base_weight = rarity_weights.get(rarity, 50)

        # Adjust by floor depth
        if rarity == 'uncommon':
            base_weight += floor_num * 2
        elif rarity == 'rare':
            base_weight += floor_num * 1
        elif rarity == 'legendary':
            base_weight += max(0, (floor_num - 10))  # Only floors 10+

        weights.append(base_weight)

    return random.choices(all_monsters, weights=weights)[0]
```

### Difficulty Scaling Examples

- **Floor 1**: 0-2 monsters per room, mostly common, levels 1-2
- **Floor 5**: 1-2 monsters per room, common/uncommon mix, levels 3-7
- **Floor 10**: 1-3 monsters per room, uncommon/rare, levels 7-13
- **Floor 15**: 2-4 monsters per room, rare/legendary appearing, levels 10-20

## Error Handling

### Generation Validation

```python
class DungeonGenerationError(Exception):
    """Raised when dungeon generation fails."""
    pass

def generate_dungeon(width, height, num_rooms, seed):
    """Generate a dungeon with automatic retry on failure."""
    try:
        rooms = generate_rooms(width, height, num_rooms, seed)

        # Validate minimum room count
        if len(rooms) < 3:
            raise DungeonGenerationError(
                f"Only generated {len(rooms)} rooms (need >= 3)"
            )

        # Generate dungeon tiles
        tiles = create_base_grid(width, height, fill=WALL)
        carve_rooms(tiles, rooms)
        carve_corridors(tiles, rooms)

        # Validate connectivity
        if not is_fully_connected(tiles, rooms[0].center()):
            raise DungeonGenerationError("Dungeon not fully connected")

        return ProceduralDungeon(tiles, rooms, seed)

    except DungeonGenerationError as e:
        logger.warning(f"Generation failed: {e}. Retrying with new seed.")
        return generate_dungeon(width, height, num_rooms, seed + 1)
```

### Connectivity Validation

Use flood fill from player spawn to verify all floor tiles are reachable:

```python
def is_fully_connected(tiles, start_pos):
    """Check if all floor tiles are reachable from start."""
    visited = set()
    queue = [start_pos]

    while queue:
        x, y = queue.pop(0)
        if (x, y) in visited:
            continue
        visited.add((x, y))

        # Check 4 directions
        for dx, dy in [(0,1), (0,-1), (1,0), (-1,0)]:
            nx, ny = x + dx, y + dy
            if tiles[ny][nx] == FLOOR and (nx, ny) not in visited:
                queue.append((nx, ny))

    # Count total floor tiles
    total_floor = sum(row.count(FLOOR) for row in tiles)

    return len(visited) == total_floor
```

## Testing Strategy

### Unit Tests

- `test_room_overlap_detection()` - Verify collision detection
- `test_bresenham_line_algorithm()` - Test corridor generation
- `test_room_placement_with_seed()` - Verify determinism
- `test_content_placement_counts()` - Check monster scaling
- `test_rarity_weighting()` - Verify rare monsters appear less often

### Integration Tests

- `test_dungeon_always_playable()` - Player can reach stairs
- `test_seed_reproducibility()` - Same seed = same dungeon
- `test_difficulty_scaling()` - Monster levels increase with floors
- `test_minimum_room_count()` - Always generates enough rooms

### Visual/Debug Tests

- ASCII representation for quick validation
- Debug rendering showing room boundaries
- `DEBUG.SHOW_ROOM_BOUNDS` config flag
- Print generation statistics (rooms, corridors, monsters)

## Configuration

### New .env Variables

```env
# Dungeon generation parameters
DUNGEON_WIDTH=60
DUNGEON_HEIGHT=45
DUNGEON_MIN_ROOMS=5
DUNGEON_MAX_ROOMS=10
DUNGEON_MIN_ROOM_SIZE=5
DUNGEON_MAX_ROOM_SIZE=12

# Debug options
DEBUG_SHOW_ROOM_BOUNDS=false
DEBUG_PRINT_DUNGEON_ASCII=false
```

### Config Module Updates

```python
@dataclass(frozen=True)
class DungeonConfig:
    """Dungeon generation configuration."""

    # Floor dimensions (in tiles)
    WIDTH: int = get_env_int("DUNGEON_WIDTH", 60)
    HEIGHT: int = get_env_int("DUNGEON_HEIGHT", 45)

    # Room settings
    MIN_ROOMS: int = get_env_int("DUNGEON_MIN_ROOMS", 5)
    MAX_ROOMS: int = get_env_int("DUNGEON_MAX_ROOMS", 10)
    MIN_ROOM_SIZE: int = get_env_int("DUNGEON_MIN_ROOM_SIZE", 5)
    MAX_ROOM_SIZE: int = get_env_int("DUNGEON_MAX_ROOM_SIZE", 12)

    # Difficulty scaling
    MONSTERS_PER_FLOOR_BASE: int = 1
    MONSTERS_PER_FLOOR_SCALE: int = 5  # +1 monster every N floors
```

## Implementation Plan

### Phase 1: Core Generation
1. Create `Room` dataclass
2. Implement `DungeonGenerator.generate_rooms()`
3. Implement Bresenham's line algorithm
4. Implement `DungeonGenerator.carve_corridors()`
5. Add connectivity validation

### Phase 2: ProceduralDungeon Class
1. Create `ProceduralDungeon` class implementing Dungeon protocol
2. Implement tile storage and access
3. Implement basic rendering
4. Add spawn point tracking

### Phase 3: Content Placement
1. Implement `place_content()` function
2. Add rarity-weighted monster selection
3. Implement difficulty scaling
4. Add monster spawning logic

### Phase 4: Integration
1. Update `GameScene` to use `ProceduralDungeon`
2. Add floor progression logic (stairs → next floor)
3. Connect to combat system (spawn monsters)
4. Add debug visualization

### Phase 5: Testing & Polish
1. Write unit tests for all components
2. Add integration tests
3. Test seed reproducibility
4. Balance difficulty scaling
5. Add configuration options

## Future Enhancements

### BSP Migration Path

The modular design allows easy migration to BSP:

1. Create `BSPDungeonGenerator` class
2. Implement BSP room placement algorithm
3. Use same corridor carving system
4. Swap generator in `ProceduralDungeon` constructor
5. No changes needed to `ProceduralDungeon` or integration code

### Other Potential Improvements

- Room templates (circular rooms, irregular shapes)
- Multiple corridor styles (L-shaped, winding)
- Special rooms (treasure room, shop, boss arena)
- Dynamic lighting based on room exploration
- Minimap generation from dungeon layout

## Risk Mitigation

### Performance
- Room placement could be slow with high room counts
- **Mitigation**: Limit attempts to 10x room count, fail gracefully

### Playability
- Corridors might create awkward angles
- **Mitigation**: Make corridors 3 tiles wide for smooth movement

### Difficulty Spikes
- Rare monsters could appear too early
- **Mitigation**: Weight rares heavily toward later floors, test extensively

### Generation Failures
- Random placement might fail to create enough rooms
- **Mitigation**: Automatic retry with new seed, validate minimum requirements

## Success Criteria

- ✅ Dungeons generate in < 100ms
- ✅ 100% of dungeons are fully connected
- ✅ Same seed produces identical dungeons
- ✅ Difficulty scales smoothly across floors
- ✅ All tests pass
- ✅ No visible bugs in rendering
- ✅ Player can always reach stairs

## References

- Bresenham's Line Algorithm: https://en.wikipedia.org/wiki/Bresenham%27s_line_algorithm
- Roguelike Dungeon Generation: http://www.roguebasin.com/index.php?title=Articles#Map
- BSP Dungeon Generation: http://www.roguebasin.com/index.php?title=Basic_BSP_Dungeon_generation
