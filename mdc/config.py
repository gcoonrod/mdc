"""Game configuration and constants.

All game-wide constants are defined here for easy tweaking and consistency.
Group related constants together for better organization.

Configuration can be overridden using a .env file in the project root.
See .env.example for all available options.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()


def get_env_int(key: str, default: int) -> int:
    """Get integer from environment variable with fallback."""
    value = os.getenv(key)
    return int(value) if value is not None else default


def get_env_float(key: str, default: float) -> float:
    """Get float from environment variable with fallback."""
    value = os.getenv(key)
    return float(value) if value is not None else default


def get_env_bool(key: str, default: bool) -> bool:
    """Get boolean from environment variable with fallback."""
    value = os.getenv(key)
    if value is None:
        return default
    return value.lower() in ("true", "1", "yes")


def get_env_str(key: str, default: str) -> str:
    """Get string from environment variable with fallback."""
    value = os.getenv(key)
    return value if value is not None else default


# =============================================================================
# Paths
# =============================================================================

# Root directory of the project (parent of mdc package)
PROJECT_ROOT = Path(__file__).parent.parent

# Assets directory
ASSETS_DIR = PROJECT_ROOT / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
SOUNDS_DIR = ASSETS_DIR / "sounds"
MUSIC_DIR = ASSETS_DIR / "music"
FONTS_DIR = ASSETS_DIR / "fonts"
MAPS_DIR = ASSETS_DIR / "maps"
DATA_DIR = ASSETS_DIR / "data"


# =============================================================================
# Display Settings
# =============================================================================

@dataclass(frozen=True)
class DisplayConfig:
    """Display-related configuration."""

    # Window settings
    TITLE: str = "Monster Dungeon Crawler"
    WIDTH: int = 800
    HEIGHT: int = 600
    FPS: int = 60

    # Scaling (for pixel art)
    SCALE: int = 2  # 2x scaling for pixel art


DISPLAY = DisplayConfig()


# =============================================================================
# Tile Settings
# =============================================================================

@dataclass(frozen=True)
class TileConfig:
    """Tile and grid-related configuration."""

    # Base tile size (before scaling)
    SIZE: int = 16

    # Scaled tile size
    @property
    def SCALED_SIZE(self) -> int:
        return self.SIZE * DISPLAY.SCALE


TILE = TileConfig()


# =============================================================================
# Player Settings
# =============================================================================

@dataclass(frozen=True)
class PlayerConfig:
    """Player-related configuration."""

    # Movement speed (pixels per second, before scaling)
    SPEED: float = 100.0

    # Starting stats (can be overridden via .env)
    START_HP: int = get_env_int("PLAYER_HP", 100)
    START_ATK: int = get_env_int("PLAYER_ATK", 15)
    START_DEF: int = get_env_int("PLAYER_DEF", 5)
    START_SPD: int = get_env_int("PLAYER_SPD", 10)


PLAYER = PlayerConfig()


# =============================================================================
# Combat Settings
# =============================================================================

@dataclass(frozen=True)
class CombatConfig:
    """Combat-related configuration."""

    # Party size
    MAX_PARTY_SIZE: int = 4

    # Damage calculation (can be overridden via .env)
    MIN_DAMAGE: int = get_env_int("MIN_DAMAGE", 1)

    # Capture mechanics (can be overridden via .env)
    CAPTURE_RATE_MULTIPLIER: float = get_env_float("CAPTURE_RATE_MULTIPLIER", 1.0)

    # Debug/testing flags (can be overridden via .env)
    DEBUG_AUTO_CAPTURE: bool = get_env_bool("DEBUG_AUTO_CAPTURE", False)
    DEBUG_GOD_MODE: bool = get_env_bool("DEBUG_GOD_MODE", False)


COMBAT = CombatConfig()


# =============================================================================
# Dungeon Settings
# =============================================================================

@dataclass(frozen=True)
class DungeonConfig:
    """Dungeon generation configuration."""

    # Dungeon type selection
    USE_PROCEDURAL: bool = get_env_bool("USE_PROCEDURAL_DUNGEONS", True)

    # Floor dimensions (in tiles)
    MIN_FLOOR_WIDTH: int = 40
    MAX_FLOOR_WIDTH: int = 60
    MIN_FLOOR_HEIGHT: int = 30
    MAX_FLOOR_HEIGHT: int = 45

    # Room settings
    MIN_ROOM_SIZE: int = 5
    MAX_ROOM_SIZE: int = 12
    MIN_ROOMS: int = 5
    MAX_ROOMS: int = 10

    # Difficulty scaling
    MONSTERS_PER_FLOOR_BASE: int = 3
    MONSTERS_PER_FLOOR_INCREASE: int = 1


DUNGEON = DungeonConfig()


# =============================================================================
# Progression Settings
# =============================================================================

@dataclass(frozen=True)
class ProgressionConfig:
    """Experience and leveling configuration."""

    # XP formula: base * (level ^ exponent)
    XP_BASE: int = 100
    XP_EXPONENT: float = 1.5

    # XP multiplier (can be overridden via .env for faster testing)
    EXP_MULTIPLIER: float = get_env_float("EXP_MULTIPLIER", 1.0)

    # Starting monster configuration (can be overridden via .env)
    STARTER_LEVEL: int = get_env_int("STARTER_LEVEL", 5)
    STARTER_MONSTER: str = get_env_str("STARTER_MONSTER", "goblin")

    # Stat growth per level (percentage)
    HP_GROWTH: float = 0.10  # 10% HP increase per level
    ATK_GROWTH: float = 0.08
    DEF_GROWTH: float = 0.08
    SPD_GROWTH: float = 0.05


PROGRESSION = ProgressionConfig()


# =============================================================================
# Colors (for placeholder graphics)
# =============================================================================

@dataclass(frozen=True)
class Colors:
    """Color palette for the game."""

    # Basic colors
    BLACK: tuple[int, int, int] = (0, 0, 0)
    WHITE: tuple[int, int, int] = (255, 255, 255)
    RED: tuple[int, int, int] = (255, 0, 0)
    GREEN: tuple[int, int, int] = (0, 255, 0)
    BLUE: tuple[int, int, int] = (0, 0, 255)

    # Game-specific colors
    PLAYER: tuple[int, int, int] = (0, 200, 100)  # Teal-green
    ENEMY: tuple[int, int, int] = (200, 50, 50)  # Dark red
    WALL: tuple[int, int, int] = (80, 80, 80)  # Dark gray
    FLOOR: tuple[int, int, int] = (50, 50, 60)  # Darker gray-blue
    UI_BG: tuple[int, int, int] = (30, 30, 40)  # Very dark blue-gray
    UI_TEXT: tuple[int, int, int] = (220, 220, 220)  # Off-white
    UI_ACCENT: tuple[int, int, int] = (70, 130, 180)  # Steel blue


COLORS = Colors()


@dataclass(frozen=True)
class DoorColors:
    """Colors for door rendering based on state."""

    LOCKED: tuple[int, int, int] = (180, 50, 50)      # Red - cannot pass
    CLOSED: tuple[int, int, int] = (139, 90, 43)      # Brown - can pass
    OPEN: tuple[int, int, int] = (100, 180, 100)      # Green - can pass
    BOSS: tuple[int, int, int] = (255, 215, 0)        # Gold - boss door
    BOSS_LOCKED: tuple[int, int, int] = (200, 150, 0) # Darker gold - locked boss


# Door colors instance
DOOR_COLORS = DoorColors()


# =============================================================================
# Debug Settings
# =============================================================================

@dataclass
class DebugConfig:
    """Debug settings (mutable for runtime toggling)."""

    SHOW_FPS: bool = True
    SHOW_GRID: bool = False
    SHOW_HITBOXES: bool = False
    GOD_MODE: bool = False


DEBUG = DebugConfig()
