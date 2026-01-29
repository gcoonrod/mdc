"""Game configuration and constants.

All game-wide constants are defined here for easy tweaking and consistency.
Group related constants together for better organization.
"""

from dataclasses import dataclass
from pathlib import Path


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

    # Starting stats
    START_HP: int = 100
    START_ATK: int = 10
    START_DEF: int = 5
    START_SPD: int = 10


PLAYER = PlayerConfig()


# =============================================================================
# Combat Settings
# =============================================================================

@dataclass(frozen=True)
class CombatConfig:
    """Combat-related configuration."""

    # Party size
    MAX_PARTY_SIZE: int = 4

    # Damage calculation
    MIN_DAMAGE: int = 1  # Minimum damage dealt

    # Capture mechanics
    BASE_CAPTURE_RATE: float = 0.3
    LOW_HP_CAPTURE_BONUS: float = 0.4  # Bonus when target HP < 25%


COMBAT = CombatConfig()


# =============================================================================
# Dungeon Settings
# =============================================================================

@dataclass(frozen=True)
class DungeonConfig:
    """Dungeon generation configuration."""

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
