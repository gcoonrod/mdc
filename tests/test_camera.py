"""Tests for the Camera system."""

import pytest

from mdc.core.camera import Camera
from mdc.entities.player import Player


class MockTarget:
    """A simple mock target for camera tests."""

    def __init__(self, x: float, y: float, width: float = 32, height: float = 32):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class TestCameraInit:
    """Tests for Camera initialization."""

    def test_initial_position(self):
        """Camera starts at origin."""
        camera = Camera(800, 600)
        assert camera.x == 0
        assert camera.y == 0

    def test_dimensions(self):
        """Camera stores viewport dimensions."""
        camera = Camera(800, 600)
        assert camera.width == 800
        assert camera.height == 600


class TestCameraFollow:
    """Tests for Camera following behavior."""

    def test_centers_on_target(self):
        """Camera centers on target position."""
        camera = Camera(800, 600)
        target = MockTarget(x=500, y=400, width=32, height=32)

        camera.follow(target)

        # Camera should position so target center is at screen center
        target_center_x = target.x + target.width / 2  # 516
        target_center_y = target.y + target.height / 2  # 416

        expected_x = target_center_x - camera.width / 2  # 516 - 400 = 116
        expected_y = target_center_y - camera.height / 2  # 416 - 300 = 116

        assert camera.x == expected_x
        assert camera.y == expected_y

    def test_follows_moving_target(self):
        """Camera updates position when target moves."""
        camera = Camera(800, 600)
        target = MockTarget(x=0, y=0)

        camera.follow(target)
        initial_x = camera.x

        # Move target
        target.x = 100
        camera.follow(target)

        assert camera.x == initial_x + 100


class TestCameraOffset:
    """Tests for Camera offset calculations."""

    def test_get_offset(self):
        """get_offset returns integer camera position."""
        camera = Camera(800, 600)
        camera.x = 100.7
        camera.y = 200.3

        offset = camera.get_offset()

        assert offset == (100, 200)
        assert isinstance(offset[0], int)
        assert isinstance(offset[1], int)


class TestCameraCoordinateConversion:
    """Tests for coordinate conversion methods."""

    def test_world_to_screen(self):
        """World coordinates convert correctly to screen coordinates."""
        camera = Camera(800, 600)
        camera.x = 100
        camera.y = 50

        screen_pos = camera.world_to_screen(150, 100)

        # screen = world - camera
        assert screen_pos == (50, 50)

    def test_screen_to_world(self):
        """Screen coordinates convert correctly to world coordinates."""
        camera = Camera(800, 600)
        camera.x = 100
        camera.y = 50

        world_pos = camera.screen_to_world(50, 50)

        # world = screen + camera
        assert world_pos == (150, 100)

    def test_round_trip_conversion(self):
        """Converting world→screen→world returns original position."""
        camera = Camera(800, 600)
        camera.x = 123.5
        camera.y = 456.7

        original = (500.0, 300.0)
        screen = camera.world_to_screen(*original)
        back = camera.screen_to_world(*screen)

        # Allow for integer truncation in the round trip
        assert back[0] == pytest.approx(original[0], abs=1)
        assert back[1] == pytest.approx(original[1], abs=1)


class TestCameraVisibility:
    """Tests for visibility checking."""

    def test_point_visible_in_viewport(self):
        """Point inside viewport is visible."""
        camera = Camera(800, 600)
        camera.x = 0
        camera.y = 0

        assert camera.is_visible(400, 300) is True

    def test_point_outside_viewport(self):
        """Point outside viewport is not visible."""
        camera = Camera(800, 600)
        camera.x = 0
        camera.y = 0

        assert camera.is_visible(1000, 300) is False
        assert camera.is_visible(-100, 300) is False

    def test_rect_partially_visible(self):
        """Rectangle partially in viewport is visible."""
        camera = Camera(800, 600)
        camera.x = 0
        camera.y = 0

        # Rectangle that overlaps right edge
        assert camera.is_visible(750, 300, width=100, height=50) is True

    def test_rect_completely_outside(self):
        """Rectangle completely outside viewport is not visible."""
        camera = Camera(800, 600)
        camera.x = 0
        camera.y = 0

        assert camera.is_visible(900, 300, width=50, height=50) is False

    def test_rect_completely_inside(self):
        """Rectangle completely inside viewport is visible."""
        camera = Camera(800, 600)
        camera.x = 0
        camera.y = 0

        assert camera.is_visible(100, 100, width=50, height=50) is True
