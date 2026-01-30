"""Tests for game configuration."""

from mdc.config import (
    COLORS,
    COMBAT,
    DEBUG,
    DISPLAY,
    DUNGEON,
    PLAYER,
    PROGRESSION,
    TILE,
    ASSETS_DIR,
    PROJECT_ROOT,
)


def test_display_config():
    """Test display configuration values."""
    assert DISPLAY.WIDTH > 0
    assert DISPLAY.HEIGHT > 0
    assert DISPLAY.FPS > 0
    assert DISPLAY.SCALE >= 1


def test_tile_config():
    """Test tile configuration values."""
    assert TILE.SIZE > 0
    assert TILE.SCALED_SIZE == TILE.SIZE * DISPLAY.SCALE


def test_player_config():
    """Test player configuration values."""
    assert PLAYER.SPEED > 0
    assert PLAYER.START_HP > 0
    assert PLAYER.START_ATK >= 0
    assert PLAYER.START_DEF >= 0
    assert PLAYER.START_SPD > 0


def test_combat_config():
    """Test combat configuration values."""
    assert COMBAT.MAX_PARTY_SIZE > 0
    assert COMBAT.MIN_DAMAGE > 0
    assert COMBAT.CAPTURE_RATE_MULTIPLIER >= 0
    assert isinstance(COMBAT.DEBUG_AUTO_CAPTURE, bool)
    assert isinstance(COMBAT.DEBUG_GOD_MODE, bool)


def test_dungeon_config():
    """Test dungeon configuration values."""
    assert DUNGEON.MIN_FLOOR_WIDTH <= DUNGEON.MAX_FLOOR_WIDTH
    assert DUNGEON.MIN_FLOOR_HEIGHT <= DUNGEON.MAX_FLOOR_HEIGHT
    assert DUNGEON.MIN_ROOM_SIZE <= DUNGEON.MAX_ROOM_SIZE
    assert DUNGEON.MIN_ROOMS <= DUNGEON.MAX_ROOMS


def test_progression_config():
    """Test progression configuration values."""
    assert PROGRESSION.XP_BASE > 0
    assert PROGRESSION.XP_EXPONENT > 0


def test_colors():
    """Test color configuration values."""
    # Check that colors are valid RGB tuples
    for color in [COLORS.BLACK, COLORS.WHITE, COLORS.RED, COLORS.GREEN, COLORS.BLUE]:
        assert len(color) == 3
        assert all(0 <= c <= 255 for c in color)


def test_debug_config():
    """Test debug configuration is mutable."""
    original = DEBUG.SHOW_FPS
    DEBUG.SHOW_FPS = not original
    assert DEBUG.SHOW_FPS != original
    DEBUG.SHOW_FPS = original  # Restore


def test_paths():
    """Test that paths are properly configured."""
    assert PROJECT_ROOT.exists()
    # Assets dir may not exist yet, but parent should
    assert ASSETS_DIR.parent.exists()


def test_door_colors():
    """Test DoorColors configuration."""
    from mdc.config import DOOR_COLORS

    assert DOOR_COLORS.LOCKED == (180, 50, 50)
    assert DOOR_COLORS.CLOSED == (139, 90, 43)
    assert DOOR_COLORS.OPEN == (100, 180, 100)
    assert DOOR_COLORS.BOSS == (255, 215, 0)
    assert DOOR_COLORS.BOSS_LOCKED == (200, 150, 0)
