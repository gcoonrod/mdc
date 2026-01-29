"""Tests for the TileMap system."""

import pytest
import pygame

from mdc.config import ASSETS_DIR
from mdc.dungeon.tilemap import TileMap


@pytest.fixture(autouse=True)
def init_pygame():
    """Initialize pygame for tests that need it."""
    pygame.init()
    # Set a display mode for PyTMX to load images
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()


class TestTileMapLoading:
    """Tests for tilemap loading."""

    def test_load_test_room(self):
        """Test loading the test room map."""
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        tilemap = TileMap(map_path)

        assert tilemap.width == 20
        assert tilemap.height == 15
        assert tilemap.tile_width == 16
        assert tilemap.tile_height == 16

    def test_pixel_dimensions(self):
        """Test calculated pixel dimensions."""
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        tilemap = TileMap(map_path)

        assert tilemap.pixel_width == 20 * 16  # 320
        assert tilemap.pixel_height == 15 * 16  # 240

    def test_nonexistent_map_raises_error(self):
        """Test that loading nonexistent map raises FileNotFoundError."""
        fake_path = ASSETS_DIR / "maps" / "nonexistent.tmx"

        with pytest.raises(FileNotFoundError):
            TileMap(fake_path)


class TestCollisionDetection:
    """Tests for tile collision detection."""

    @pytest.fixture
    def tilemap(self):
        """Load test room tilemap."""
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        return TileMap(map_path)

    def test_border_walls_are_blocked(self, tilemap):
        """Test that border walls are marked as blocked."""
        # Top-left corner should be a wall
        assert tilemap.is_blocked(0, 0) is True

        # Top-right corner should be a wall
        assert tilemap.is_blocked(19, 0) is True

        # Bottom-left corner should be a wall
        assert tilemap.is_blocked(0, 14) is True

        # Bottom-right corner should be a wall
        assert tilemap.is_blocked(19, 14) is True

    def test_interior_is_walkable(self, tilemap):
        """Test that interior tiles are walkable."""
        # Center of map should be walkable
        assert tilemap.is_blocked(10, 7) is False

        # Near top-left interior
        assert tilemap.is_blocked(1, 1) is False

    def test_out_of_bounds_is_blocked(self, tilemap):
        """Test that out of bounds positions are blocked."""
        assert tilemap.is_blocked(-1, 0) is True
        assert tilemap.is_blocked(0, -1) is True
        assert tilemap.is_blocked(20, 0) is True  # width is 20, so 20 is OOB
        assert tilemap.is_blocked(0, 15) is True  # height is 15, so 15 is OOB

    def test_doorway_is_walkable(self, tilemap):
        """Test that the doorway in bottom wall is walkable."""
        # Bottom wall has opening at x=8,9 (0-indexed)
        assert tilemap.is_blocked(8, 14) is False
        assert tilemap.is_blocked(9, 14) is False


class TestCoordinateConversion:
    """Tests for pixel/tile coordinate conversion."""

    @pytest.fixture
    def tilemap(self):
        """Load test room tilemap."""
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        return TileMap(map_path)

    def test_pixel_to_tile(self, tilemap):
        """Test converting pixel coordinates to tile coordinates."""
        # Top-left corner of tile (0, 0)
        assert tilemap.pixel_to_tile(0, 0) == (0, 0)

        # Middle of tile (1, 1)
        assert tilemap.pixel_to_tile(24, 24) == (1, 1)  # 16 + 8 = 24 (middle of tile 1)

        # Tile boundaries
        assert tilemap.pixel_to_tile(16, 16) == (1, 1)
        assert tilemap.pixel_to_tile(15, 15) == (0, 0)

    def test_tile_to_pixel(self, tilemap):
        """Test converting tile coordinates to pixel coordinates."""
        # Tile (0, 0) -> pixel (0, 0)
        assert tilemap.tile_to_pixel(0, 0) == (0, 0)

        # Tile (1, 1) -> pixel (16, 16)
        assert tilemap.tile_to_pixel(1, 1) == (16, 16)

        # Tile (5, 3) -> pixel (80, 48)
        assert tilemap.tile_to_pixel(5, 3) == (80, 48)

    def test_round_trip_conversion(self, tilemap):
        """Test that converting tile->pixel->tile returns original."""
        original_tile = (5, 7)

        pixel = tilemap.tile_to_pixel(*original_tile)
        back_to_tile = tilemap.pixel_to_tile(*pixel)

        assert back_to_tile == original_tile


class TestSpawnPoints:
    """Tests for spawn point retrieval."""

    @pytest.fixture
    def tilemap(self):
        """Load test room tilemap."""
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        return TileMap(map_path)

    def test_get_player_spawn(self, tilemap):
        """Test retrieving player spawn point."""
        spawn = tilemap.get_spawn_point("player_spawn")

        assert spawn is not None
        assert spawn == (160, 112)  # As defined in test-room.tmx

    def test_nonexistent_spawn_returns_none(self, tilemap):
        """Test that querying nonexistent spawn returns None."""
        spawn = tilemap.get_spawn_point("nonexistent_spawn")

        assert spawn is None


class TestRendering:
    """Tests for tilemap rendering."""

    @pytest.fixture
    def tilemap(self):
        """Load test room tilemap."""
        map_path = ASSETS_DIR / "maps" / "test-room.tmx"
        return TileMap(map_path)

    def test_render_doesnt_crash(self, tilemap):
        """Test that rendering doesn't crash."""
        surface = pygame.Surface((320, 240))
        camera_offset = (0, 0)

        # Should not raise any exceptions
        tilemap.render(surface, camera_offset)

    def test_render_with_camera_offset(self, tilemap):
        """Test rendering with camera offset."""
        surface = pygame.Surface((320, 240))
        camera_offset = (100, 50)

        # Should not raise any exceptions
        tilemap.render(surface, camera_offset)
