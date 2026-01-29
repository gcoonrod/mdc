"""Game entities - Player, Monster, and other game objects.

Entities are the "things" in the game world that have:
- Position (where they are)
- Behavior (how they act)
- Appearance (how they're rendered)
"""

from mdc.entities.monster import Monster, MonsterData
from mdc.entities.player import Player

__all__ = ["Player", "Monster", "MonsterData"]
