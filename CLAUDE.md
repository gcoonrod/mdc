# Monster Dungeon Crawler (MDC)

A monster capture/collector roguelite dungeon crawler built with pygame for learning game development.

## Project Overview

**Goal**: Learn game development fundamentals through building a playable game
**Tech Stack**: Python 3.10+, Pygame, PyTMX, pygame-menu, JSON

## Quick Start

```bash
# Install dependencies
pip install -e ".[dev]"

# Run the game
python -m mdc
```

## Project Structure

```
mdc/
├── mdc/                    # Main package
│   ├── __init__.py
│   ├── __main__.py         # Entry point for python -m mdc
│   ├── main.py             # Game initialization
│   ├── config.py           # Game constants
│   ├── core/               # Core game systems (game loop, events)
│   ├── entities/           # Game objects (Player, Monster)
│   ├── systems/            # Game systems (movement, combat)
│   ├── scenes/             # Game states (menu, game, combat)
│   ├── ui/                 # UI components
│   ├── dungeon/            # Dungeon generation
│   └── utils/              # Utilities
├── assets/                 # Game assets (outside package)
│   ├── sprites/
│   ├── sounds/
│   ├── music/
│   ├── fonts/
│   ├── maps/
│   └── data/               # JSON configs
├── tests/
└── docs/
```

## Development Conventions

### Git Workflow (Git Flow)
- `main` - stable releases only
- `develop` - integration branch
- `feature/*` - new features (branch from develop)
- `chore/*` - chores like configuration changes or linting (branch from develop)
- `bugfix/*` - bug fixes

### Code Style
- Use Black for formatting (line length: 88)
- Use Ruff for linting
- Type hints encouraged but not required during learning phase
- Docstrings for public functions and classes
- Documentation should focus on being explanatory for someone new to game development

### Pygame Patterns
- Game loop: `handle_events()` → `update(dt)` → `render(screen)`
- Use delta time (`dt`) for frame-rate independent movement
- Scene-based state management with stack for overlays

### File Naming
- Python: `snake_case.py`
- Assets: `kebab-case.png`, `kebab-case.json`
- Classes: `PascalCase`

### Constants
- All game constants in `config.py`
- Use SCREAMING_SNAKE_CASE for constants
- Group related constants in dataclasses or named tuples

## Current Phase

**Phase 0: Project Foundation** (feature/project-setup)
- [x] Project structure
- [x] pyproject.toml with dependencies
- [x] .gitignore
- [x] CLAUDE.md
- [x] config.py with game constants
- [ ] Verify pygame installation with simple window test

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=mdc
```

## Key Design Decisions

1. **Data-Driven Design**: Monsters, items, and skills defined in JSON
2. **Scene Stack**: Allows pause menu overlay without destroying game state
3. **Tile-Based Movement**: Grid-based with optional smooth transitions
4. **Turn-Based Combat**: Speed stat determines turn order

## Resources

- [Pygame Documentation](https://www.pygame.org/docs/)
- [PyTMX Documentation](https://pytmx.readthedocs.io/)
- [Tiled Map Editor](https://www.mapeditor.org/)
