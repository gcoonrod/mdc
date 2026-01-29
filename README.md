# Monster Dungeon Crawler (MDC)

A monster capture/collector roguelite dungeon crawler built with Pygame for learning game development.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Pygame 2.5+](https://img.shields.io/badge/pygame-2.5+-green.svg)](https://www.pygame.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Table of Contents

- [Game Overview](#game-overview)
- [Quick Start](#quick-start)
- [Technical Architecture](#technical-architecture)
- [Project Structure](#project-structure)
- [Core Systems](#core-systems)
- [Development Guide](#development-guide)
- [Roadmap](#roadmap)

---

## Game Overview

### The World

MDC is set in a fantasy world where the player begins as a novice adventurer descending through the levels of a mysterious dungeon. Along the way, you'll collect monsters to fight alongside you—from common rats and skeletons to lamia sorceresses and eldritch horrors.

### Core Gameplay

| Aspect | Description |
|--------|-------------|
| **Exploration** | Top-down, 4-directional movement (no diagonals) similar to classic Pokemon or Zelda |
| **Combat** | Turn-based battles like Pokemon or Final Fantasy |
| **Progression** | Both player and monsters have skills/attributes that level up through combat XP |
| **Roguelite Loop** | On death or completion, the dungeon resets but you keep your player level and one monster |

### Key Features

- **Monster Collection**: Capture weakened enemies to add them to your party
- **Turn-Based Combat**: Speed stat determines turn order; strategic action selection
- **Procedural Dungeons**: Each run generates a unique dungeon layout
- **Persistent Progress**: Player stats and one chosen monster carry over between runs
- **Party System**: Battle with up to 4 monsters alongside your character

---

## Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd mdc

# Create virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install the game and dependencies
pip install -e .

# Or with development tools
pip install -e ".[dev]"
```

### Running the Game

```bash
# Run as a module (recommended)
python -m mdc

# Or use the installed command
mdc
```

### Controls

| Key | Action |
|-----|--------|
| WASD / Arrow Keys | Move |
| Enter / Space | Confirm / Interact |
| ESC | Pause / Back |
| I | Inventory |
| M | Map |
| P | Monster Party |
| C | Character Profile |
| ? | In-game help |

---

## Technical Architecture

### Design Philosophy

This project prioritizes **learning game development fundamentals** over creating a production-ready game. The codebase emphasizes:

- **Readable, well-documented code** over clever optimizations
- **Clear separation of concerns** using established game dev patterns
- **Data-driven design** where game content lives in JSON, not code

### Core Patterns

#### 1. Game Loop Pattern

The heartbeat of any game. Our loop follows the classic pattern:

```
┌─────────────────────────────────────────────────────┐
│                    GAME LOOP                        │
│                                                     │
│   ┌──────────────┐   ┌──────────────┐   ┌────────┐ │
│   │handle_events │ → │ update(dt)   │ → │ render │ │
│   │ (input)      │   │ (game logic) │   │ (draw) │ │
│   └──────────────┘   └──────────────┘   └────────┘ │
│          ↑                                    │    │
│          └────────────── tick ←───────────────┘    │
└─────────────────────────────────────────────────────┘
```

**Key concept: Delta Time (`dt`)**
- `dt` = time elapsed since last frame (in seconds)
- Movement uses `position += speed * dt` for frame-rate independence
- A character moving at 100 px/sec moves the same distance whether at 30 or 144 FPS

#### 2. Scene/State Machine Pattern

Manages different game states (menu, exploration, combat, pause):

```
┌─────────────────────────────────────────────────────┐
│                  SCENE STACK                        │
│                                                     │
│   ┌─────────────────────────────────────────────┐   │
│   │ PauseScene (top - receives input, renders)  │   │
│   ├─────────────────────────────────────────────┤   │
│   │ GameScene (paused but preserved in memory)  │   │
│   ├─────────────────────────────────────────────┤   │
│   │ MenuScene (inactive)                        │   │
│   └─────────────────────────────────────────────┘   │
│                                                     │
│   push(scene) - add scene on top                    │
│   pop() - remove top scene, resume previous         │
│   replace(scene) - swap current scene               │
└─────────────────────────────────────────────────────┘
```

**Why a stack?** Pause menus overlay the game without destroying game state. Pop the pause scene and the game resumes exactly where you left off.

#### 3. Entity-Component Pattern (Simplified)

Game objects are composed of data and behaviors:

```python
# Entity = data container
class Monster:
    name: str
    stats: Stats          # HP, ATK, DEF, SPD
    skills: list[Skill]
    sprite: Sprite

# Systems operate on entities
class CombatSystem:
    def calculate_damage(attacker: Monster, defender: Monster) -> int:
        return max(1, attacker.stats.atk - defender.stats.def)
```

#### 4. Data-Driven Design

Game content is defined in JSON files, not hardcoded:

```json
// assets/data/monsters.json
{
  "goblin": {
    "name": "Goblin",
    "base_stats": {"hp": 30, "atk": 8, "def": 5, "spd": 12},
    "skills": ["scratch", "taunt"],
    "capture_rate": 0.4
  }
}
```

**Benefits:**
- Add new monsters without touching Python code
- Easy balancing—tweak numbers in JSON, reload
- Clear separation between logic and content

### Coordinate Systems

The game uses two coordinate systems:

| System | Unit | Usage |
|--------|------|-------|
| **Tile Coordinates** | Tiles (integers) | Collision, pathfinding, map logic |
| **Pixel Coordinates** | Pixels (floats) | Rendering, smooth movement |

```python
# Conversion
pixel_x = tile_x * TILE_SIZE * SCALE
tile_x = pixel_x // (TILE_SIZE * SCALE)
```

### Combat System Architecture

```
┌─────────────────────────────────────────────────────┐
│                 TURN-BASED COMBAT                   │
│                                                     │
│  1. Build turn queue (sorted by SPD, high → low)   │
│  2. Current combatant selects action               │
│  3. Execute action, apply effects                  │
│  4. Check victory/defeat conditions                │
│  5. Next turn (loop to step 2)                     │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ Turn Queue: [Goblin(12), Player(10), Rat(8)]│   │
│  │              ↑ current                      │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  Damage Formula:                                    │
│  damage = max(MIN_DAMAGE, attacker.ATK - def.DEF)  │
│                                                     │
│  Capture Formula:                                   │
│  chance = base_rate + (low_hp_bonus if HP < 25%)   │
└─────────────────────────────────────────────────────┘
```

---

## Project Structure

```
mdc/
├── mdc/                        # Main Python package
│   ├── __init__.py             # Package marker, version
│   ├── __main__.py             # Entry point for `python -m mdc`
│   ├── main.py                 # Game initialization and loop
│   ├── config.py               # All game constants (centralized)
│   │
│   ├── core/                   # Core engine systems
│   │   ├── game.py             # Main game class, loop management
│   │   ├── events.py           # Custom event types
│   │   └── camera.py           # Viewport/camera following
│   │
│   ├── entities/               # Game objects
│   │   ├── player.py           # Player character
│   │   ├── monster.py          # Monster class (party + enemies)
│   │   └── npc.py              # Non-player characters
│   │
│   ├── systems/                # Game logic systems
│   │   ├── movement.py         # Movement and collision
│   │   ├── combat.py           # Combat calculations
│   │   ├── capture.py          # Monster capture logic
│   │   └── progression.py      # XP, leveling, stats
│   │
│   ├── scenes/                 # Game states
│   │   ├── base.py             # Abstract Scene class
│   │   ├── manager.py          # Scene stack management
│   │   ├── menu.py             # Main menu
│   │   ├── game.py             # Dungeon exploration
│   │   ├── combat.py           # Battle screen
│   │   └── pause.py            # Pause overlay
│   │
│   ├── ui/                     # User interface
│   │   ├── hud.py              # In-game HUD
│   │   ├── menu.py             # Menu components
│   │   ├── dialog.py           # Dialog boxes
│   │   └── combat_ui.py        # Combat interface
│   │
│   ├── dungeon/                # Dungeon generation
│   │   ├── generator.py        # Procedural room placement
│   │   ├── room.py             # Room data structures
│   │   └── tilemap.py          # Tilemap loading/rendering
│   │
│   └── utils/                  # Utilities
│       ├── asset_loader.py     # Load sprites, sounds, data
│       ├── save_load.py        # JSON serialization
│       └── math_helpers.py     # Vector math, interpolation
│
├── assets/                     # Game assets (not in package)
│   ├── sprites/                # Character and tile images
│   ├── sounds/                 # Sound effects
│   ├── music/                  # Background music
│   ├── fonts/                  # Game fonts
│   ├── maps/                   # Tiled map files (.tmx)
│   └── data/                   # JSON config files
│       ├── monsters.json       # Monster definitions
│       ├── skills.json         # Skill definitions
│       └── items.json          # Item definitions
│
├── tests/                      # Test suite
│   ├── test_config.py          # Configuration tests
│   ├── test_combat.py          # Combat system tests
│   └── test_dungeon.py         # Dungeon generation tests
│
├── docs/                       # Documentation
├── pyproject.toml              # Project configuration
├── CLAUDE.md                   # AI assistant context
└── README.md                   # This file
```

### Key Files Explained

| File | Purpose |
|------|---------|
| `config.py` | **Single source of truth** for all game constants. Changing tile size, player speed, or combat formulas happens here. |
| `__main__.py` | Tiny file that enables `python -m mdc`. Just imports and calls `main()`. |
| `scenes/manager.py` | The state machine. Handles transitions, the scene stack, and routing events to the active scene. |
| `assets/data/*.json` | Data-driven content. Monsters, skills, items defined here, loaded at runtime. |

---

## Core Systems

### Configuration (`config.py`)

All game constants are organized into frozen dataclasses:

```python
@dataclass(frozen=True)
class DisplayConfig:
    TITLE: str = "Monster Dungeon Crawler"
    WIDTH: int = 800
    HEIGHT: int = 600
    FPS: int = 60
    SCALE: int = 2  # Pixel art scaling

DISPLAY = DisplayConfig()
```

**Access anywhere:** `from mdc.config import DISPLAY, TILE, PLAYER`

### Scene Management

Scenes are self-contained game states:

```python
class Scene(ABC):
    @abstractmethod
    def handle_events(self, events: list[Event]) -> None: ...

    @abstractmethod
    def update(self, dt: float) -> None: ...

    @abstractmethod
    def render(self, screen: Surface) -> None: ...

    def on_enter(self) -> None: ...  # Called when scene becomes active
    def on_exit(self) -> None: ...   # Called when scene is removed
```

### Tilemap Integration (PyTMX)

Maps are created in [Tiled Map Editor](https://www.mapeditor.org/) and loaded with PyTMX:

```python
import pytmx

def load_map(path: str) -> pytmx.TiledMap:
    return pytmx.load_pygame(path)

# Layers typically include:
# - ground: Floor tiles (walkable)
# - walls: Collision tiles (blocked)
# - objects: Interactables, spawn points
```

### Save System

Game state serializes to JSON:

```python
# Save structure
{
    "player": {
        "level": 5,
        "xp": 1250,
        "stats": {"hp": 150, "atk": 18, "def": 12, "spd": 14}
    },
    "kept_monster": {
        "id": "goblin",
        "level": 3,
        "nickname": "Gob"
    },
    "settings": {
        "music_volume": 0.7,
        "sfx_volume": 1.0
    }
}
```

---

## Development Guide

### Setting Up for Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=mdc

# Format code
black mdc tests

# Lint code
ruff check mdc tests
```

### Git Workflow (Git Flow)

```
main ─────────────────────────────────────► (stable releases)
  │                                    ▲
  └─► develop ────────────────────────►┘ (integration)
         │         │         │
         ▼         ▼         ▼
      feature/  feature/  bugfix/
      game-loop tilemap   collision
```

**Branch naming:**
- `feature/*` - New features
- `bugfix/*` - Bug fixes
- `chore/*` - Maintenance tasks

### Adding a New Monster

1. Add entry to `assets/data/monsters.json`:
```json
{
  "new_monster": {
    "name": "New Monster",
    "description": "A mysterious creature",
    "base_stats": {"hp": 50, "atk": 12, "def": 8, "spd": 10},
    "skills": ["tackle", "growl"],
    "capture_rate": 0.3,
    "rarity": "uncommon"
  }
}
```

2. Add sprite to `assets/sprites/monsters/new_monster.png`

3. Monster is automatically available in-game!

### Adding a New Scene

1. Create `mdc/scenes/your_scene.py`:
```python
from mdc.scenes.base import Scene

class YourScene(Scene):
    def handle_events(self, events):
        for event in events:
            # Handle input
            pass

    def update(self, dt):
        # Update game logic
        pass

    def render(self, screen):
        # Draw to screen
        pass
```

2. Register in scene manager and add transitions

### Debugging

Enable debug overlays in `config.py`:

```python
DEBUG.SHOW_FPS = True      # FPS counter
DEBUG.SHOW_GRID = True     # Tile grid overlay
DEBUG.SHOW_HITBOXES = True # Collision boxes
```

---

## Roadmap

### Phase 0: Project Foundation ✅
- [x] Project structure and packaging
- [x] Configuration system
- [x] Basic pygame window

### Phase 1: Core Game Loop
- [ ] Implement game loop in `core/game.py`
- [ ] Player movement (4-directional)
- [ ] Basic camera following

### Phase 2: Tilemap System
- [ ] PyTMX integration
- [ ] Tile-based collision
- [ ] Map rendering layers

### Phase 3: State Machine
- [ ] Scene base class
- [ ] Scene manager with stack
- [ ] Menu → Game → Pause transitions

### Phase 4: Combat System
- [ ] Turn queue implementation
- [ ] Action selection UI
- [ ] Damage calculations

### Phase 5: Monster System
- [ ] JSON-driven monster data
- [ ] Party management
- [ ] Capture mechanics

### Phase 6: Progression
- [ ] XP and leveling
- [ ] Save/load system
- [ ] Roguelite persistence

### Phase 7: Procedural Dungeons
- [ ] Room placement algorithm
- [ ] Corridor generation
- [ ] Content spawning

### Phase 8-12: Polish
- [ ] UI/UX improvements
- [ ] Audio integration
- [ ] Art assets
- [ ] Story/dialog
- [ ] Balancing

---

## Resources

### Learning Materials
- [Pygame Documentation](https://www.pygame.org/docs/)
- [PyTMX Documentation](https://pytmx.readthedocs.io/)
- [Game Programming Patterns](https://gameprogrammingpatterns.com/) (free online book)

### Asset Sources
- [OpenGameArt.org](https://opengameart.org/) - Free game art
- [Kenney.nl](https://kenney.nl/) - High-quality free assets
- [Freesound.org](https://freesound.org/) - Sound effects
- [BFXR](https://www.bfxr.net/) - Retro sound generator

### Tools
- [Tiled Map Editor](https://www.mapeditor.org/) - Tilemap creation
- [Aseprite](https://www.aseprite.org/) - Pixel art ($20)
- [Pixelorama](https://orama-interactive.itch.io/pixelorama) - Free pixel art alternative
- [Lospec](https://lospec.com/palette-list) - Color palettes

---

## License

This project is licensed under the MIT License - see the LICENSE file for details.

---

*Built with Pygame for learning game development fundamentals.*
