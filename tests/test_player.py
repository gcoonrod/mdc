"""Tests for the Player entity."""

import pygame
import pytest

from mdc.config import DISPLAY, PLAYER, TILE
from mdc.entities.player import Player


@pytest.fixture(autouse=True)
def init_pygame():
    """Initialize pygame for tests that need it."""
    pygame.init()
    yield
    pygame.quit()


class TestPlayerInit:
    """Tests for Player initialization."""

    def test_default_position(self):
        """Player defaults to position (0, 0)."""
        player = Player()
        assert player.x == 0
        assert player.y == 0

    def test_custom_position(self):
        """Player can be created at a custom position."""
        player = Player(x=100, y=200)
        assert player.x == 100
        assert player.y == 200

    def test_dimensions(self):
        """Player dimensions match scaled tile size."""
        player = Player()
        assert player.width == TILE.SCALED_SIZE
        assert player.height == TILE.SCALED_SIZE

    def test_speed(self):
        """Player speed is scaled correctly."""
        player = Player()
        assert player.speed == PLAYER.SPEED * DISPLAY.SCALE

    def test_default_facing(self):
        """Player faces down by default."""
        player = Player()
        assert player.facing == "down"


class TestPlayerProperties:
    """Tests for Player properties."""

    def test_rect(self):
        """Player rect property returns correct bounds."""
        player = Player(x=50, y=75)
        rect = player.rect
        assert rect.x == 50
        assert rect.y == 75
        assert rect.width == player.width
        assert rect.height == player.height

    def test_center(self):
        """Player center property returns correct center point."""
        player = Player(x=100, y=100)
        center = player.center
        expected_x = 100 + player.width / 2
        expected_y = 100 + player.height / 2
        assert center == (expected_x, expected_y)


class TestPlayerMovement:
    """Tests for Player movement."""

    def _make_keys(self, **pressed):
        """Create a mock key state with specified keys pressed.

        Args:
            **pressed: Key constants set to True (e.g., K_w=True)

        Returns:
            A dict-like object that can be indexed like pygame.key.get_pressed()
        """
        # Use a defaultdict-like class that returns False for any key
        class MockKeys:
            def __init__(self, pressed_keys):
                self._pressed = {}
                for key_name, value in pressed_keys.items():
                    key_code = getattr(pygame, key_name)
                    self._pressed[key_code] = value

            def __getitem__(self, key):
                return self._pressed.get(key, False)

        return MockKeys(pressed)

    def test_move_up(self):
        """Player moves up when W or UP is pressed."""
        player = Player(x=100, y=100)
        initial_y = player.y

        keys = self._make_keys(K_w=True)
        player.update(1.0, keys)  # 1 second

        assert player.y < initial_y
        assert player.x == 100  # X unchanged
        assert player.facing == "up"

    def test_move_down(self):
        """Player moves down when S or DOWN is pressed."""
        player = Player(x=100, y=100)
        initial_y = player.y

        keys = self._make_keys(K_s=True)
        player.update(1.0, keys)

        assert player.y > initial_y
        assert player.facing == "down"

    def test_move_left(self):
        """Player moves left when A or LEFT is pressed."""
        player = Player(x=100, y=100)
        initial_x = player.x

        keys = self._make_keys(K_a=True)
        player.update(1.0, keys)

        assert player.x < initial_x
        assert player.y == 100  # Y unchanged
        assert player.facing == "left"

    def test_move_right(self):
        """Player moves right when D or RIGHT is pressed."""
        player = Player(x=100, y=100)
        initial_x = player.x

        keys = self._make_keys(K_d=True)
        player.update(1.0, keys)

        assert player.x > initial_x
        assert player.facing == "right"

    def test_no_diagonal_movement(self):
        """Vertical movement takes priority over horizontal."""
        player = Player(x=100, y=100)
        initial_x = player.x

        # Press both W and D
        keys = self._make_keys(K_w=True, K_d=True)
        player.update(1.0, keys)

        # Should only move vertically (up), not horizontally
        assert player.x == initial_x
        assert player.facing == "up"

    def test_delta_time_scaling(self):
        """Movement scales with delta time."""
        player1 = Player(x=100, y=100)
        player2 = Player(x=100, y=100)

        keys = self._make_keys(K_d=True)

        # Move for different time intervals
        player1.update(0.5, keys)  # Half second
        player2.update(1.0, keys)  # Full second

        # Player2 should have moved twice as far
        distance1 = player1.x - 100
        distance2 = player2.x - 100
        assert distance2 == pytest.approx(distance1 * 2)

    def test_no_movement_without_input(self):
        """Player doesn't move without key presses."""
        player = Player(x=100, y=100)

        keys = self._make_keys()  # No keys pressed
        player.update(1.0, keys)

        assert player.x == 100
        assert player.y == 100
