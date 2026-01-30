# Room Doors with Discovery and Combat Locking - Design Document

**Date:** 2026-01-30
**Feature:** Room doors with discovery mechanics and combat locking
**Status:** Design Complete

## Overview

Add door system to procedural dungeons that:
1. Hides room contents until player discovers them (room-based visibility)
2. Locks doors when entering rooms with monsters
3. Unlocks doors when all monsters defeated/caught
4. Includes special boss door that unlocks only when all other rooms cleared

## Design Decisions

### Door Placement
- **Strategy:** Doors placed at room entrances (where corridors meet room walls)
- **Detection:** Post-process analysis after dungeon generation
- **Validation:** All rooms must have at least one door; boss room exactly one door
- **Regeneration:** If validation fails, increment seed and regenerate dungeon

### Visibility System
- **Current:** Room-based visibility (see layout, but room interiors darkened until discovered)
- **Future:** Design extensible to full fog-of-war system
- **Hidden until discovered:** Monsters, loot, stairs (in boss room)
- **Always visible:** Walls, corridors, doors, room floors (darkened if undiscovered)

### Combat Locking
- **Trigger:** Lock doors on entry IF room has monsters
- **Behavior:** Player can move freely in locked room, trigger individual monster fights
- **Unlock:** When all monsters in room defeated/caught
- **Empty rooms:** Don't lock (already cleared or no monsters)

### Boss Door
- **Placement:** Single door to boss room (last room in dungeon)
- **Visual:** Distinct appearance (gold/special color)
- **Lock condition:** Remains locked until ALL non-boss rooms cleared
- **Boss room:** Contains powerful boss monster + stairs to next floor

## Architecture

### Data Structures

**Door:**
```python
@dataclass
class Door:
    pos: tuple[int, int]  # Tile coordinates
    state: DoorState  # OPEN, CLOSED, LOCKED
    type: DoorType  # REGULAR, BOSS
    room_index: int  # Which room this door leads to
    direction: Direction  # N, S, E, W (for rendering)
```

**RoomState:**
```python
@dataclass
class RoomState:
    discovered: bool = False  # Has player entered?
    cleared: bool = False  # All monsters defeated?
    is_boss_room: bool = False  # Special boss room?
    active_monster_count: int = 0  # Decrements as monsters defeated
    connected_door_indices: list[int] = field(default_factory=list)
```

**ProceduralDungeon Extensions:**
```python
class ProceduralDungeon:
    doors: list[Door]  # All doors in dungeon
    room_states: list[RoomState]  # State for each room
    boss_room_index: int  # Which room contains boss
    current_room: Optional[int]  # Which room player is in (None = corridor)
    discovered_rooms: set[int]  # Indices of discovered rooms
```

### Data Flow

**Generation:**
1. Generate rooms and corridors
2. Detect door positions (post-process)
3. Validate all rooms have doors
4. If validation fails → increment seed, regenerate
5. Initialize room states

**Runtime:**
1. Player movement → detect room entry/exit
2. Room entry → mark discovered, lock if has monsters
3. Monster collision → trigger combat
4. Combat victory → decrement monster count
5. Room cleared → unlock doors, check boss door
6. All non-boss rooms cleared → unlock boss door

**Rendering:**
1. Render base tiles (floors, walls)
2. Render fog overlay on undiscovered rooms
3. Render doors (color by state/type)
4. Render discovered room contents (monsters, loot)

## Door Detection Algorithm

**Post-Process Analysis:**

```python
def detect_doors(tiles, rooms, boss_room_index):
    """Detect door positions after dungeon generation."""
    doors = []

    for room_idx, room in enumerate(rooms):
        # Get all edge positions of this room
        edges = get_room_edges(room)

        for edge_pos in edges:
            x, y = edge_pos

            # Check 4 adjacent tiles (N, S, E, W)
            for dx, dy in [(0,-1), (0,1), (-1,0), (1,0)]:
                adj_x, adj_y = x + dx, y + dy

                # If adjacent tile is floor AND not in this room
                if is_floor(tiles, adj_x, adj_y) and not room.contains(adj_x, adj_y):
                    # This is a corridor connection - place door
                    door = Door(
                        pos=(x, y),
                        type=BOSS if room_idx == boss_room_index else REGULAR,
                        room_index=room_idx,
                        direction=get_direction(dx, dy)
                    )
                    doors.append(door)
                    break  # Only one door per edge position

    return doors

def validate_doors(rooms, doors, boss_room_index):
    """Validate all rooms have proper door connections."""
    # Count doors per room
    doors_per_room = [0] * len(rooms)
    for door in doors:
        doors_per_room[door.room_index] += 1

    # Validation rules
    for idx, count in enumerate(doors_per_room):
        if idx == boss_room_index:
            if count != 1:
                return False  # Boss room must have exactly 1 door
        else:
            if count < 1:
                return False  # All other rooms need at least 1 door

    return True
```

## Room State Tracking

**Player Room Detection:**

```python
def update_current_room(player_pos, rooms):
    """Determine which room player is in (if any)."""
    tile_x, tile_y = pixel_to_tile(player_pos)

    for idx, room in enumerate(rooms):
        if room.contains_point(tile_x, tile_y):
            return idx

    return None  # Player in corridor
```

**Room Entry Handler:**

```python
def on_room_entry(room_idx):
    """Called when player enters a new room."""
    room_state = room_states[room_idx]

    # First time entering this room
    if not room_state.discovered:
        room_state.discovered = True
        discovered_rooms.add(room_idx)

        # Lock doors if room has monsters
        if room_state.active_monster_count > 0:
            lock_room_doors(room_idx)

    # Update current room
    current_room = room_idx
```

**Monster Defeat Handler:**

```python
def on_monster_defeated(monster_data):
    """Called after combat when monster defeated/caught."""
    room_idx = monster_data['room_index']
    room_state = room_states[room_idx]

    room_state.active_monster_count -= 1

    # Room cleared?
    if room_state.active_monster_count == 0:
        room_state.cleared = True
        unlock_room_doors(room_idx)

        # Check if all non-boss rooms cleared
        if all_non_boss_rooms_cleared():
            unlock_boss_door()

def all_non_boss_rooms_cleared():
    """Check if all non-boss rooms are cleared."""
    for idx, state in enumerate(room_states):
        if idx != boss_room_index and not state.cleared:
            return False
    return True
```

## Visibility System

**Rendering Strategy:**

```python
def render(screen, camera_offset):
    """Render dungeon with room-based visibility."""

    # 1. Always render base tiles (floors, walls, corridors)
    render_base_tiles(screen, camera_offset)

    # 2. Render fog overlay on undiscovered rooms
    for room_idx, room in enumerate(rooms):
        if room_idx not in discovered_rooms:
            render_fog_overlay(room, screen, camera_offset)

    # 3. Render all doors (show dungeon structure)
    for door in doors:
        render_door(door, screen, camera_offset)

    # 4. Render discovered room contents only
    for room_idx in discovered_rooms:
        render_monsters_in_room(room_idx, screen, camera_offset)
        render_loot_in_room(room_idx, screen, camera_offset)
        if room_idx == boss_room_index:
            render_stairs(screen, camera_offset)
```

**Visual Feedback:**

- **Undiscovered rooms:** Dark overlay (semi-transparent black, alpha ~0.7)
- **Discovered rooms:** Normal brightness
- **Regular doors (locked):** Red tint or lock icon overlay
- **Regular doors (closed):** Brown/wood color
- **Regular doors (open):** Don't render (just floor shows)
- **Boss door (locked):** Gold color + lock icon
- **Boss door (unlocked):** Gold color, no lock

**Future Extension:**

Design supports upgrade to full fog-of-war by replacing room-based discovery check with tile-by-tile visibility grid.

## Combat Integration

**Monster-Room Association:**

Extend monster spawn data to track room membership:

```python
# In _place_monsters()
for room_idx in range(1, len(rooms) - 1):  # Skip first and last
    room = rooms[room_idx]
    num_monsters = calculate_monster_count(floor_num)

    for _ in range(num_monsters):
        monster_data = {
            'position': (px, py),
            'level': monster_level,
            'species': species,
            'room_index': room_idx,  # NEW: track which room
            'defeated': False  # NEW: track state
        }
        self.monsters.append(monster_data)

    # Initialize room state monster count
    room_states[room_idx].active_monster_count = num_monsters
```

**Combat Triggering:**

```python
def update(dt):
    """Game update loop."""
    # Update player movement
    self.player.update(dt, keys, self.dungeon)

    # Check for room transitions
    new_room = self.dungeon.update_current_room(self.player.center)
    if new_room != self.dungeon.current_room:
        if new_room is not None:
            self.dungeon.on_room_entry(new_room)

    # Check for monster collisions (only in current room)
    if self.dungeon.current_room is not None:
        for monster_data in self.dungeon.monsters:
            if monster_data['defeated'] or monster_data['room_index'] != self.dungeon.current_room:
                continue

            if player.rect.colliderect(get_monster_rect(monster_data)):
                trigger_combat(monster_data)
                break

def trigger_combat(monster_data):
    """Start combat scene with monster."""
    monster = create_monster_from_data(monster_data)

    combat_scene = CombatScene(
        manager, screen,
        player_party=self.party,
        enemy_monsters=[monster],
        on_victory=lambda: on_combat_victory(monster_data),
        on_defeat=lambda: on_combat_defeat()
    )
    manager.push(combat_scene)

def on_combat_victory(monster_data):
    """Handle combat victory."""
    monster_data['defeated'] = True
    self.dungeon.on_monster_defeated(monster_data)
```

**Door Collision:**

Locked doors block player movement:

```python
def _would_collide(new_x, new_y, dungeon):
    """Check if player would collide with walls or locked doors."""
    # Existing tile collision checks...

    # Check door collisions
    for door in dungeon.doors:
        if door.state == DoorState.LOCKED:
            door_rect = pygame.Rect(
                door.pos[0] * TILE_SIZE,
                door.pos[1] * TILE_SIZE,
                TILE_SIZE, TILE_SIZE
            )
            if player_rect.colliderect(door_rect):
                return True  # Blocked by locked door

    return False
```

## Rendering Implementation

**Door Rendering:**

```python
def render_door(door, screen, camera_offset):
    """Render a single door with state-based visuals."""
    screen_x = door.pos[0] * TILE_SIZE - camera_offset[0]
    screen_y = door.pos[1] * TILE_SIZE - camera_offset[1]

    # Choose color based on type and state
    if door.type == DoorType.BOSS:
        if door.state == DoorState.LOCKED:
            color = COLORS.BOSS_DOOR_LOCKED  # Gold + darker
        else:
            color = COLORS.BOSS_DOOR_UNLOCKED  # Bright gold
    elif door.state == DoorState.LOCKED:
        color = COLORS.DOOR_LOCKED  # Red
    elif door.state == DoorState.CLOSED:
        color = COLORS.DOOR_CLOSED  # Brown
    else:  # OPEN
        return  # Don't render open doors

    # Draw door tile
    pygame.draw.rect(screen, color,
                     (screen_x, screen_y, TILE_SIZE, TILE_SIZE))

    # Draw lock icon if locked
    if door.state == DoorState.LOCKED:
        render_lock_icon(screen_x + TILE_SIZE//4,
                        screen_y + TILE_SIZE//4,
                        screen)

def render_lock_icon(x, y, screen):
    """Render simple lock icon (placeholder for sprite)."""
    # Draw simple lock shape
    lock_size = TILE_SIZE // 3
    pygame.draw.rect(screen, COLORS.LOCK_BODY,
                     (x, y + lock_size//3, lock_size, lock_size*2//3))
    pygame.draw.circle(screen, COLORS.LOCK_SHACKLE,
                      (x + lock_size//2, y + lock_size//3), lock_size//3, 2)
```

**Fog Rendering:**

```python
def render_fog_overlay(room, screen, camera_offset):
    """Render dark overlay on undiscovered room."""
    # Calculate room rect in screen space
    room_rect = pygame.Rect(
        room.x * TILE_SIZE - camera_offset[0],
        room.y * TILE_SIZE - camera_offset[1],
        room.width * TILE_SIZE,
        room.height * TILE_SIZE
    )

    # Create semi-transparent surface
    fog_surface = pygame.Surface((room_rect.width, room_rect.height))
    fog_surface.set_alpha(180)  # ~70% opacity
    fog_surface.fill(COLORS.FOG)

    # Blit fog over room
    screen.blit(fog_surface, room_rect.topleft)
```

**Monster Rendering Filter:**

```python
def render_monsters_in_room(room_idx, screen, camera_offset):
    """Only render monsters in discovered rooms."""
    for monster_data in self.monsters:
        if (monster_data['room_index'] == room_idx and
            not monster_data['defeated']):
            render_monster(monster_data, screen, camera_offset)
```

## Testing Strategy

### Unit Tests

**Door Detection:**
- `test_door_detection_finds_all_connections()` - Verify each room has correct number of doors
- `test_door_detection_boss_room()` - Boss room has exactly one BOSS-type door
- `test_door_validation_triggers_regeneration()` - Disconnected rooms cause regeneration
- `test_door_placement_at_room_edges()` - Doors placed at correct edge positions

**Room State:**
- `test_room_discovery_on_entry()` - Room marked discovered when entered
- `test_door_locking_with_monsters()` - Doors lock when entering room with monsters
- `test_door_unlocking_when_cleared()` - Doors unlock when all monsters defeated
- `test_empty_room_no_locking()` - Empty rooms don't lock doors
- `test_already_cleared_room_no_locking()` - Re-entering cleared room doesn't lock

**Boss Door:**
- `test_boss_door_starts_locked()` - Boss door locked at generation
- `test_boss_door_stays_locked_partial_clear()` - Stays locked with some rooms uncleared
- `test_boss_door_unlocks_all_cleared()` - Unlocks when all non-boss rooms cleared
- `test_boss_room_has_boss_monster()` - Boss room contains powerful monster

**Visibility:**
- `test_undiscovered_rooms_hidden()` - Monsters/loot not rendered in undiscovered rooms
- `test_discovered_rooms_visible()` - Content renders in discovered rooms
- `test_fog_renders_on_undiscovered()` - Fog overlay appears correctly
- `test_doors_always_visible()` - Doors render regardless of room discovery

### Integration Tests

**Full Flow:**
1. Generate dungeon with doors
2. Verify player can navigate corridors
3. Enter room → doors lock
4. Trigger monster combat
5. Defeat monster → room clears → doors unlock
6. Clear all non-boss rooms → boss door unlocks
7. Enter boss room → boss combat

**Edge Cases:**
- Player exits locked room before clearing (should be impossible - doors locked)
- Save/load with partial room clearing (preserve room states)
- Monster defeat via capture vs combat (both should decrement count)
- Boss room with no monsters (shouldn't happen, but test validation)

### Manual Testing

- Visual verification of door rendering (colors, lock icons)
- Fog overlay appearance on undiscovered rooms
- Boss door visual distinctiveness
- Smooth transitions between discovered/undiscovered rooms
- Combat triggering feels responsive

## Implementation Phases

### Phase 1: Core Data Structures
- Add Door, RoomState classes
- Extend ProceduralDungeon with door/state tracking
- Add enums (DoorState, DoorType, Direction)

### Phase 2: Door Detection
- Implement post-process door detection algorithm
- Add door validation logic
- Add regeneration trigger on validation failure
- Write unit tests for detection

### Phase 3: Room State Management
- Implement room entry/exit detection
- Add door locking/unlocking logic
- Add boss door unlock condition
- Write unit tests for state management

### Phase 4: Visibility System
- Add fog rendering for undiscovered rooms
- Filter monster/loot rendering by discovery
- Add door rendering with state colors
- Write unit tests for visibility

### Phase 5: Combat Integration
- Extend monster data with room tracking
- Add combat triggering on monster collision
- Add monster defeat handling
- Hook up room clearing to combat victories
- Write integration tests

### Phase 6: Polish & Testing
- Add lock icon rendering
- Tune fog overlay opacity
- Add boss door visual polish
- Comprehensive testing
- Balance tuning (monster counts, boss difficulty)

## Color Configuration

Add to `config.py`:

```python
class DoorColors:
    DOOR_CLOSED: tuple[int, int, int] = (139, 69, 19)  # Brown
    DOOR_LOCKED: tuple[int, int, int] = (139, 0, 0)  # Dark red
    BOSS_DOOR_LOCKED: tuple[int, int, int] = (184, 134, 11)  # Dark gold
    BOSS_DOOR_UNLOCKED: tuple[int, int, int] = (255, 215, 0)  # Gold
    LOCK_BODY: tuple[int, int, int] = (64, 64, 64)  # Dark gray
    LOCK_SHACKLE: tuple[int, int, int] = (192, 192, 192)  # Light gray
    FOG: tuple[int, int, int] = (0, 0, 0)  # Black (with alpha)
```

## Future Enhancements

### Fog of War Upgrade
- Replace room-based discovery with tile-by-tile visibility grid
- Add line-of-sight calculations
- Implement "explored but not visible" state (grayed out)

### Advanced Door Mechanics
- Locked doors requiring keys
- One-way doors
- Secret doors (hidden until discovered)
- Trapped doors

### Room Variety
- Treasure rooms (no monsters, high-value loot)
- Shop rooms (NPC vendor)
- Safe rooms (healing/saving)
- Challenge rooms (waves of monsters)

### Boss Mechanics
- Multi-phase boss fights
- Boss-specific arenas
- Pre-boss cutscenes/dialog
- Boss loot rewards

## Success Criteria

- ✅ All rooms have at least one door (validated)
- ✅ Boss room has exactly one door
- ✅ Room contents hidden until discovered
- ✅ Doors lock when entering room with monsters
- ✅ Doors unlock when room cleared
- ✅ Boss door unlocks only when all other rooms cleared
- ✅ Player can navigate freely in locked rooms
- ✅ Individual monster encounters work in locked rooms
- ✅ Visual distinction between door states
- ✅ All tests passing
- ✅ No regeneration loops (validation works correctly)
