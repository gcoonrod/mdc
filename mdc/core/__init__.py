"""Core game systems - game loop, events, timing.

This module provides the foundational systems that drive the game:
- Game: The main game class with the game loop
- Camera: Viewport management and world/screen coordinate conversion
"""

from mdc.core.camera import Camera
from mdc.core.game import Game

__all__ = ["Camera", "Game"]
