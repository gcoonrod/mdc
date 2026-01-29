"""Scene manager for handling game state transitions.

The SceneManager uses a stack-based approach:
- push(scene): Add scene on top, pause current scene
- pop(): Remove top scene, resume previous scene
- replace(scene): Replace current scene with new one

Example flow:
    [MenuScene]                         <- Start at menu
    [MenuScene, GameScene]              <- Push game (menu paused)
    [MenuScene, GameScene, PauseScene]  <- Push pause (game paused)
    [MenuScene, GameScene]              <- Pop pause (game resumes)
    [MenuScene]                         <- Pop game (back to menu)
"""

from typing import Optional

import pygame

from mdc.scenes.base import Scene


class SceneManager:
    """Manages the scene stack and transitions.

    The scene stack allows scenes to be layered:
    - Bottom scenes remain in memory while paused
    - Top scene receives all input and updates
    - Scenes can render underneath (for pause overlay effect)

    Attributes:
        screen: The pygame display surface
        scenes: Stack of scenes (last = active)
        running: Whether the game should continue running
    """

    def __init__(self, screen: pygame.Surface) -> None:
        """Initialize the scene manager.

        Args:
            screen: The pygame display surface
        """
        self.screen = screen
        self.scenes: list[Scene] = []
        self.running = True

        # Pending transitions (processed between frames)
        self._pending_push: Optional[Scene] = None
        self._pending_pop: bool = False
        self._pending_replace: Optional[Scene] = None

    @property
    def active_scene(self) -> Optional[Scene]:
        """Get the currently active scene (top of stack).

        Returns:
            The active scene, or None if stack is empty.
        """
        return self.scenes[-1] if self.scenes else None

    def push(self, scene: Scene) -> None:
        """Push a new scene onto the stack.

        The current scene is paused (on_pause called).
        The new scene becomes active (on_enter called).

        Use this for overlays like pause menus or dialogs.

        Args:
            scene: The scene to push
        """
        self._pending_push = scene

    def pop(self) -> None:
        """Pop the top scene from the stack.

        The top scene is removed (on_exit called).
        The previous scene resumes (on_resume called).

        If the stack becomes empty, the game will exit.
        """
        self._pending_pop = True

    def replace(self, scene: Scene) -> None:
        """Replace the current scene with a new one.

        The current scene is removed (on_exit called).
        The new scene becomes active (on_enter called).

        Use this for transitions between different game states.

        Args:
            scene: The scene to replace with
        """
        self._pending_replace = scene

    def quit(self) -> None:
        """Signal that the game should exit."""
        self.running = False

    def _process_transitions(self) -> None:
        """Process pending scene transitions.

        Called at the end of each frame to avoid modifying
        the scene stack during event processing.
        """
        # Handle replace
        if self._pending_replace:
            if self.scenes:
                old_scene = self.scenes.pop()
                old_scene.on_exit()

            self.scenes.append(self._pending_replace)
            self._pending_replace.on_enter()
            self._pending_replace = None

        # Handle push
        if self._pending_push:
            if self.scenes:
                self.scenes[-1].on_pause()

            self.scenes.append(self._pending_push)
            self._pending_push.on_enter()
            self._pending_push = None

        # Handle pop
        if self._pending_pop:
            if self.scenes:
                old_scene = self.scenes.pop()
                old_scene.on_exit()

                # Resume previous scene if it exists
                if self.scenes:
                    self.scenes[-1].on_resume()
                else:
                    # No more scenes, quit the game
                    self.quit()

            self._pending_pop = False

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Pass events to the active scene.

        Args:
            events: List of pygame events
        """
        if self.active_scene:
            self.active_scene.handle_events(events)

    def update(self, dt: float) -> None:
        """Update the active scene.

        Args:
            dt: Delta time in seconds
        """
        if self.active_scene:
            self.active_scene.update(dt)

        # Process any pending transitions
        self._process_transitions()

    def render(self) -> None:
        """Render the active scene (and optionally scenes below it)."""
        if not self.scenes:
            return

        # For now, just render the top scene
        # Later, we can render scenes below for overlay effects
        self.active_scene.render()

    def render_with_underlay(self, num_layers: int = 2) -> None:
        """Render multiple scenes from the stack for overlay effects.

        This allows pause menus to show the game underneath.

        Args:
            num_layers: Number of scenes to render from top of stack
        """
        if not self.scenes:
            return

        # Render bottom-up, so top scene is on top
        start_index = max(0, len(self.scenes) - num_layers)
        for scene in self.scenes[start_index:]:
            scene.render()
