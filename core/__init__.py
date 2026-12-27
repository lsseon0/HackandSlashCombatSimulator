"""
Core module - Components and entities for hack-and-slash combat
"""

from .components import (
    Transform, Health, Mana, Combat, Movement,
    SkillSlot, Skills, Stats, Team
)

from .entity import Entity, Player, Minion, Monster, EntityFactory

from .spatial_grid import SpatialGrid, CollisionSystem

from .skill_system import SkillExecutor, SkillResult, DamageEvent

__all__ = [
    # Components
    'Transform', 'Health', 'Mana', 'Combat', 'Movement',
    'SkillSlot', 'Skills', 'Stats', 'Team',

    # Entities
    'Entity', 'Player', 'Minion', 'Monster', 'EntityFactory',

    # Spatial
    'SpatialGrid', 'CollisionSystem',

    # Skills
    'SkillExecutor', 'SkillResult', 'DamageEvent'
]
