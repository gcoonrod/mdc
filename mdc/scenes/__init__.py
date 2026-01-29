"""Game scenes and state management.

Scenes represent different states of the game:
- MenuScene: Main menu
- GameScene: Dungeon exploration
- PauseScene: Pause overlay
- CombatScene: Turn-based battles
- PartyScene: Party management and monster viewing
- GameOverScene: Death screen with monster selection

The SceneManager handles scene transitions and the scene stack.
"""

from mdc.scenes.base import Scene
from mdc.scenes.combat import CombatScene
from mdc.scenes.game import GameScene
from mdc.scenes.gameover import GameOverScene
from mdc.scenes.manager import SceneManager
from mdc.scenes.menu import MenuScene
from mdc.scenes.party import PartyScene
from mdc.scenes.pause import PauseScene

__all__ = ["Scene", "SceneManager", "MenuScene", "GameScene", "PauseScene", "CombatScene", "PartyScene", "GameOverScene"]
