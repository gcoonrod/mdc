"""Base scene class for all game states.

Scenes represent different states of the game:
- MenuScene: Main menu
- GameScene: Dungeon exploration
- PauseScene: Pause overlay
- CombatScene: Turn-based battles (Phase 4)

The scene pattern provides:
- Clean separation between game states
- Lifecycle hooks (on_enter, on_exit)
- Consistent interface for state management
"""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from mdc.scenes.manager import SceneManager


class Scene(ABC):
    """Abstract base class for all game scenes.

    Each scene represents a distinct game state (menu, gameplay, combat, etc.)
    and handles its own events, updates, and rendering.

    Lifecycle:
    1. Scene created
    2. on_enter() called when scene becomes active
    3. handle_events(), update(), render() called each frame
    4. on_exit() called when scene is removed/deactivated
    5. Scene destroyed

    Attributes:
        manager: Reference to the SceneManager that owns this scene
        screen: The pygame display surface
    """

    def __init__(self, manager: "SceneManager", screen: pygame.Surface) -> None:
        """Initialize the scene.

        Args:
            manager: The SceneManager managing this scene
            screen: The pygame display surface
        """
        self.manager = manager
        self.screen = screen

    @abstractmethod
    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Process pygame events for this scene.

        Args:
            events: List of pygame events to handle

        Common events to handle:
        - pygame.QUIT: Window close button
        - pygame.KEYDOWN: Key press (menus, pause, etc.)
        - pygame.MOUSEBUTTONDOWN: Mouse clicks (buttons, etc.)
        """
        pass

    @abstractmethod
    def update(self, dt: float) -> None:
        """Update scene logic.

        Args:
            dt: Delta time in seconds since last frame

        Use delta time for frame-rate independent updates:
            new_value = old_value + rate * dt
        """
        pass

    @abstractmethod
    def render(self) -> None:
        """Render the scene to the screen.

        This method should draw all scene elements to self.screen.
        Don't call pygame.display.flip() here - the manager handles that.
        """
        pass

    def on_enter(self) -> None:
        """Called when this scene becomes active.

        Use this to:
        - Initialize scene-specific resources
        - Start music
        - Reset state from previous activation
        - Load data

        Optional: Override only if needed.
        """
        pass

    def on_exit(self) -> None:
        """Called when this scene is removed or becomes inactive.

        Use this to:
        - Clean up resources
        - Stop music
        - Save state
        - Release references

        Optional: Override only if needed.
        """
        pass

    def on_pause(self) -> None:
        """Called when this scene is paused (another scene pushed on top).

        Use this to:
        - Pause animations
        - Dim the scene for overlay effect
        - Stop scene-specific timers

        Optional: Override only if needed.
        """
        pass

    def on_resume(self) -> None:
        """Called when this scene resumes (scene on top was popped).

        Use this to:
        - Resume animations
        - Restore full brightness
        - Resume timers

        Optional: Override only if needed.
        """
        pass
