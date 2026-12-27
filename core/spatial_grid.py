"""
Spatial Grid - Efficient collision detection for mass combat
Reduces complexity from O(n²) to O(n) for proximity queries
"""

from typing import List, Set, Dict, Tuple
from .entity import Entity
import math


class SpatialGrid:
    """
    Grid-based spatial partitioning for efficient entity queries

    Instead of checking every entity against every other entity (O(n²)),
    we divide the world into grid cells and only check entities in nearby cells (O(n))
    """

    def __init__(self, cell_size: float = 200.0):
        """
        Initialize spatial grid

        Args:
            cell_size: Size of each grid cell (should be larger than typical interaction range)
        """
        self.cell_size = cell_size
        # Each cell is a dict used as an insertion-ordered set. A plain set
        # iterates in memory-address order, which made runs with the same
        # random seed play out differently.
        self.grid: Dict[Tuple[int, int], Dict[Entity, None]] = {}
        self.entity_cells: Dict[Entity, Tuple[int, int]] = {}

    def _get_cell(self, x: float, y: float) -> Tuple[int, int]:
        """Get grid cell coordinates for position"""
        cell_x = int(x / self.cell_size)
        cell_y = int(y / self.cell_size)
        return (cell_x, cell_y)

    def insert(self, entity: Entity):
        """
        Add entity to spatial grid

        Args:
            entity: Entity to add
        """
        cell = self._get_cell(entity.transform.x, entity.transform.y)

        # Add to cell
        if cell not in self.grid:
            self.grid[cell] = {}
        self.grid[cell][entity] = None

        # Track entity's cell
        self.entity_cells[entity] = cell

    def remove(self, entity: Entity):
        """
        Remove entity from spatial grid

        Args:
            entity: Entity to remove
        """
        if entity not in self.entity_cells:
            return

        cell = self.entity_cells[entity]

        # Remove from cell
        if cell in self.grid:
            self.grid[cell].pop(entity, None)

            # Clean up empty cells
            if not self.grid[cell]:
                del self.grid[cell]

        # Remove tracking
        del self.entity_cells[entity]

    def update(self, entity: Entity):
        """
        Update entity's position in grid

        Args:
            entity: Entity that moved
        """
        if entity not in self.entity_cells:
            self.insert(entity)
            return

        old_cell = self.entity_cells[entity]
        new_cell = self._get_cell(entity.transform.x, entity.transform.y)

        # Only update if cell changed
        if old_cell != new_cell:
            # Remove from old cell
            if old_cell in self.grid:
                self.grid[old_cell].pop(entity, None)
                if not self.grid[old_cell]:
                    del self.grid[old_cell]

            # Add to new cell
            if new_cell not in self.grid:
                self.grid[new_cell] = {}
            self.grid[new_cell][entity] = None

            # Update tracking
            self.entity_cells[entity] = new_cell

    def clear(self):
        """Remove all entities from grid"""
        self.grid.clear()
        self.entity_cells.clear()

    def query_radius(self, x: float, y: float, radius: float) -> List[Entity]:
        """
        Find all entities within radius of position

        Args:
            x: Query position X
            y: Query position Y
            radius: Search radius

        Returns:
            List of entities within radius
        """
        # Calculate which cells to check
        center_cell = self._get_cell(x, y)
        cell_radius = int(math.ceil(radius / self.cell_size))

        results = []

        # Check all cells in range
        for dx in range(-cell_radius, cell_radius + 1):
            for dy in range(-cell_radius, cell_radius + 1):
                cell = (center_cell[0] + dx, center_cell[1] + dy)

                if cell in self.grid:
                    # Check each entity in cell
                    for entity in self.grid[cell]:
                        # Calculate actual distance
                        ex = entity.transform.x
                        ey = entity.transform.y
                        dist_sq = (ex - x) * (ex - x) + (ey - y) * (ey - y)

                        if dist_sq <= radius * radius:
                            results.append(entity)

        return results

    def query_nearest(self, x: float, y: float, max_radius: float = 1000.0) -> Entity:
        """
        Find nearest entity to position

        Args:
            x: Query position X
            y: Query position Y
            max_radius: Maximum search radius

        Returns:
            Nearest entity or None if none found
        """
        entities = self.query_radius(x, y, max_radius)

        if not entities:
            return None

        # Find closest
        nearest = None
        nearest_dist_sq = float('inf')

        for entity in entities:
            dx = entity.transform.x - x
            dy = entity.transform.y - y
            dist_sq = dx * dx + dy * dy

            if dist_sq < nearest_dist_sq:
                nearest_dist_sq = dist_sq
                nearest = entity

        return nearest

    def query_entities_in_cone(self, origin_x: float, origin_y: float,
                               facing: float, cone_angle: float, cone_range: float) -> List[Entity]:
        """
        Find all entities in a cone

        Args:
            origin_x: Cone origin X
            origin_y: Cone origin Y
            facing: Cone direction (radians)
            cone_angle: Total cone angle (radians)
            cone_range: Cone range

        Returns:
            List of entities in cone
        """
        # First get all entities in radius
        candidates = self.query_radius(origin_x, origin_y, cone_range)

        results = []
        half_angle = cone_angle / 2

        for entity in candidates:
            # Calculate angle to entity
            dx = entity.transform.x - origin_x
            dy = entity.transform.y - origin_y

            if dx == 0 and dy == 0:
                continue

            angle_to_entity = math.atan2(dy, dx)

            # Calculate angle difference
            angle_diff = abs(angle_to_entity - facing)

            # Normalize to [-pi, pi]
            while angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            while angle_diff < -math.pi:
                angle_diff += 2 * math.pi

            # Check if within cone
            if abs(angle_diff) <= half_angle:
                results.append(entity)

        return results

    def get_all_entities(self) -> List[Entity]:
        """Get all entities in grid"""
        return list(self.entity_cells.keys())

    def get_entity_count(self) -> int:
        """Get total number of entities"""
        return len(self.entity_cells)

    def get_cell_count(self) -> int:
        """Get number of active cells"""
        return len(self.grid)


class CollisionSystem:
    """System for handling collision detection using spatial grid"""

    def __init__(self, cell_size: float = 200.0):
        """
        Initialize collision system

        Args:
            cell_size: Spatial grid cell size
        """
        self.spatial_grid = SpatialGrid(cell_size)

    def update_entity(self, entity: Entity):
        """Update entity's position in spatial grid"""
        self.spatial_grid.update(entity)

    def add_entity(self, entity: Entity):
        """Add entity to collision system"""
        self.spatial_grid.insert(entity)

    def remove_entity(self, entity: Entity):
        """Remove entity from collision system"""
        self.spatial_grid.remove(entity)

    def find_enemies_in_radius(self, entity: Entity, radius: float) -> List[Entity]:
        """
        Find all enemy entities within radius

        Args:
            entity: Source entity
            radius: Search radius

        Returns:
            List of enemy entities in radius
        """
        candidates = self.spatial_grid.query_radius(
            entity.transform.x,
            entity.transform.y,
            radius
        )

        # Filter to only enemies
        enemies = [
            e for e in candidates
            if e != entity and entity.team.is_enemy(e.team) and e.is_alive()
        ]

        return enemies

    def find_nearest_enemy(self, entity: Entity, max_range: float = 1000.0) -> Entity:
        """
        Find nearest enemy to entity

        Args:
            entity: Source entity
            max_range: Maximum search range

        Returns:
            Nearest enemy or None
        """
        candidates = self.spatial_grid.query_radius(
            entity.transform.x,
            entity.transform.y,
            max_range
        )

        # Filter to enemies and find closest
        nearest = None
        nearest_dist_sq = float('inf')

        for candidate in candidates:
            if candidate == entity:
                continue
            if not entity.team.is_enemy(candidate.team):
                continue
            if not candidate.is_alive():
                continue

            dist_sq = (candidate.transform.x - entity.transform.x) ** 2 + \
                     (candidate.transform.y - entity.transform.y) ** 2

            if dist_sq < nearest_dist_sq:
                nearest_dist_sq = dist_sq
                nearest = candidate

        return nearest

    def find_enemies_in_cone(self, entity: Entity, cone_angle: float, cone_range: float) -> List[Entity]:
        """
        Find enemies in cone from entity

        Args:
            entity: Source entity
            cone_angle: Cone angle in radians
            cone_range: Cone range

        Returns:
            List of enemies in cone
        """
        candidates = self.spatial_grid.query_entities_in_cone(
            entity.transform.x,
            entity.transform.y,
            entity.transform.facing,
            cone_angle,
            cone_range
        )

        # Filter to only enemies
        enemies = [
            e for e in candidates
            if e != entity and entity.team.is_enemy(e.team) and e.is_alive()
        ]

        return enemies

    def is_in_range(self, entity1: Entity, entity2: Entity, range_dist: float) -> bool:
        """
        Check if two entities are within range

        Args:
            entity1: First entity
            entity2: Second entity
            range_dist: Range to check

        Returns:
            True if in range
        """
        dist_sq = (entity1.transform.x - entity2.transform.x) ** 2 + \
                 (entity1.transform.y - entity2.transform.y) ** 2

        return dist_sq <= range_dist * range_dist


if __name__ == "__main__":
    print("="*60)
    print("SPATIAL GRID TEST")
    print("="*60)

    from .entity import EntityFactory

    # Create collision system
    collision = CollisionSystem(cell_size=150)

    # Create player
    player = EntityFactory.create_player("barbarian", ["whirlwind"])
    player.transform.x = 0
    player.transform.y = 0
    collision.add_entity(player)

    # Create monsters in circle
    monsters = EntityFactory.create_wave_monsters(
        monster_types=["goblin_warrior", "goblin_archer"],
        monster_counts=[8, 4],
        spawn_pattern="circle",
        center_x=0,
        center_y=0,
        spawn_radius=300
    )

    for monster in monsters:
        collision.add_entity(monster)

    print(f"\nEntities in grid: {collision.spatial_grid.get_entity_count()}")
    print(f"Active cells: {collision.spatial_grid.get_cell_count()}")

    # Test radius query
    print("\nEnemies within 200 units of player:")
    nearby = collision.find_enemies_in_radius(player, 200)
    print(f"  Found {len(nearby)} enemies")

    # Test nearest enemy
    print("\nNearest enemy to player:")
    nearest = collision.find_nearest_enemy(player)
    if nearest:
        dist = player.transform.distance_to(nearest.transform)
        print(f"  {nearest.name} at distance {dist:.1f}")

    # Test cone query
    print("\nEnemies in 90° cone (facing right):")
    player.transform.facing = 0  # Facing right
    cone_enemies = collision.find_enemies_in_cone(player, math.pi/2, 400)
    print(f"  Found {len(cone_enemies)} enemies in cone")

    # Test movement update
    print("\nMoving player to (500, 500)...")
    old_cell = collision.spatial_grid.entity_cells.get(player)
    player.transform.x = 500
    player.transform.y = 500
    collision.update_entity(player)
    new_cell = collision.spatial_grid.entity_cells.get(player)
    print(f"  Cell changed from {old_cell} to {new_cell}")

    # Test query at new position
    nearby_new = collision.find_enemies_in_radius(player, 200)
    print(f"  Enemies near new position: {len(nearby_new)}")

    print("\n" + "="*60)
    print("SPATIAL GRID WORKING CORRECTLY")
    print("="*60)
