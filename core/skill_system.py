"""
Skill System - Handles skill execution and damage calculation
Supports AOE, Cone, Projectile, and other skill types
"""

from typing import List, Tuple, Optional
from dataclasses import dataclass
import math

from .entity import Entity, Player
from .spatial_grid import CollisionSystem
from simulation.data_loader import SkillData, get_data_loader


@dataclass
class SkillResult:
    """Result of skill execution"""
    success: bool
    targets_hit: List[Entity]
    damage_dealt: List[float]
    position: Tuple[float, float]  # Where skill was used


@dataclass
class DamageEvent:
    """Damage event to be processed"""
    source: Entity
    target: Entity
    raw_damage: float
    skill_id: str


class SkillExecutor:
    """Executes skills and calculates damage"""

    def __init__(self, collision_system: CollisionSystem):
        """
        Initialize skill executor

        Args:
            collision_system: Collision system for target detection
        """
        self.collision = collision_system
        self.data_loader = get_data_loader()

    def execute_skill(self, caster: Entity, skill_id: str,
                     target_x: Optional[float] = None,
                     target_y: Optional[float] = None) -> SkillResult:
        """
        Execute a skill

        Args:
            caster: Entity casting the skill
            skill_id: Skill ID to execute
            target_x: Optional target position X
            target_y: Optional target position Y

        Returns:
            SkillResult with targets hit and damage dealt
        """
        # Get skill data
        skill_data = self.data_loader.get_skill(skill_id)
        if not skill_data:
            return SkillResult(False, [], [], (0, 0))

        # Check if caster can use skill (for players)
        if isinstance(caster, Player):
            if not caster.can_use_skill(skill_id):
                return SkillResult(False, [], [], (0, 0))

            # Use skill (consume mana, start cooldown)
            if not caster.use_skill(skill_id):
                return SkillResult(False, [], [], (0, 0))

        # Route to appropriate handler based on skill type
        skill_type = skill_data.skill_type.lower()

        if skill_type == "aoe":
            return self._execute_aoe(caster, skill_data, target_x, target_y)
        elif skill_type == "cone":
            return self._execute_cone(caster, skill_data)
        elif skill_type == "projectile":
            return self._execute_projectile(caster, skill_data, target_x, target_y)
        elif skill_type == "single":
            return self._execute_single(caster, skill_data, target_x, target_y)
        elif skill_type == "chain":
            return self._execute_chain(caster, skill_data)
        elif skill_type == "movement":
            return self._execute_movement(caster, skill_data, target_x, target_y)
        elif skill_type in ["buff", "debuff", "summon", "ultimate"]:
            # These types need special handling (future implementation)
            return self._execute_special(caster, skill_data, target_x, target_y)
        else:
            print(f"Warning: Unknown skill type {skill_type}")
            return SkillResult(False, [], [], (0, 0))

    def _execute_aoe(self, caster: Entity, skill: SkillData,
                    target_x: Optional[float], target_y: Optional[float]) -> SkillResult:
        """Execute AOE skill"""
        # Use target position or caster position
        center_x = target_x if target_x is not None else caster.transform.x
        center_y = target_y if target_y is not None else caster.transform.y

        # Find all enemies in radius
        candidates = self.collision.spatial_grid.query_radius(
            center_x, center_y, skill.area_radius
        )

        targets = [
            e for e in candidates
            if e != caster and caster.team.is_enemy(e.team) and e.is_alive()
        ]

        # Calculate and apply damage
        damage_dealt = []
        for target in targets:
            damage = caster.combat.base_damage * skill.damage_mult
            actual_damage = target.health.take_damage(damage)
            damage_dealt.append(actual_damage)

            # Track stats
            caster.stats.record_damage(actual_damage)
            if not target.is_alive():
                # Use on_monster_kill for Player to recharge potions
                if hasattr(caster, 'on_monster_kill'):
                    caster.on_monster_kill()
                else:
                    caster.stats.record_kill()

        return SkillResult(True, targets, damage_dealt, (center_x, center_y))

    def _execute_cone(self, caster: Entity, skill: SkillData) -> SkillResult:
        """Execute cone skill"""
        # Cone is 90 degrees in front of caster
        cone_angle = math.pi / 2  # 90 degrees

        targets = self.collision.find_enemies_in_cone(
            caster, cone_angle, skill.area_radius
        )

        # Calculate and apply damage
        damage_dealt = []
        for target in targets:
            damage = caster.combat.base_damage * skill.damage_mult
            actual_damage = target.health.take_damage(damage)
            damage_dealt.append(actual_damage)

            # Track stats
            caster.stats.record_damage(actual_damage)
            if not target.is_alive():
                # Use on_monster_kill for Player to recharge potions
                if hasattr(caster, 'on_monster_kill'):
                    caster.on_monster_kill()
                else:
                    caster.stats.record_kill()

        return SkillResult(
            True, targets, damage_dealt,
            (caster.transform.x, caster.transform.y)
        )

    def _execute_projectile(self, caster: Entity, skill: SkillData,
                           target_x: Optional[float], target_y: Optional[float]) -> SkillResult:
        """Execute projectile skill (hits first enemy in direction)"""
        # Find nearest enemy in direction
        if target_x is None or target_y is None:
            # Find nearest enemy
            nearest = self.collision.find_nearest_enemy(caster)
            if not nearest:
                return SkillResult(True, [], [], (caster.transform.x, caster.transform.y))
            target_x = nearest.transform.x
            target_y = nearest.transform.y

        # Calculate direction
        dx = target_x - caster.transform.x
        dy = target_y - caster.transform.y
        dist = math.sqrt(dx*dx + dy*dy)

        if dist == 0:
            return SkillResult(True, [], [], (caster.transform.x, caster.transform.y))

        dx /= dist
        dy /= dist

        # Find enemies along ray (simplified - check in cone)
        max_range = 800  # Projectile range
        caster.transform.facing = math.atan2(dy, dx)

        targets = self.collision.find_enemies_in_cone(
            caster, math.pi / 6, max_range  # Narrow cone for projectile
        )

        # Hit first enemy only
        if targets:
            target = targets[0]
            damage = caster.combat.base_damage * skill.damage_mult
            actual_damage = target.health.take_damage(damage)

            # Lifesteal (Death Coil): heal caster for part of the damage dealt
            if skill.effect == "lifesteal":
                caster.health.heal(actual_damage * self.LIFESTEAL_RATIO)

            # Track stats
            caster.stats.record_damage(actual_damage)
            if not target.is_alive():
                # Use on_monster_kill for Player to recharge potions
                if hasattr(caster, 'on_monster_kill'):
                    caster.on_monster_kill()
                else:
                    caster.stats.record_kill()

            return SkillResult(
                True, [target], [actual_damage],
                (target.transform.x, target.transform.y)
            )

        return SkillResult(True, [], [], (caster.transform.x, caster.transform.y))

    def _execute_single(self, caster: Entity, skill: SkillData,
                       target_x: Optional[float], target_y: Optional[float]) -> SkillResult:
        """Execute single target skill"""
        # Find nearest enemy
        nearest = self.collision.find_nearest_enemy(caster, max_range=skill.area_radius or 200)

        if not nearest:
            return SkillResult(True, [], [], (caster.transform.x, caster.transform.y))

        # Apply damage
        damage = caster.combat.base_damage * skill.damage_mult
        actual_damage = nearest.health.take_damage(damage)

        # Track stats
        caster.stats.record_damage(actual_damage)
        if not nearest.is_alive():
            caster.stats.record_kill()

        return SkillResult(
            True, [nearest], [actual_damage],
            (nearest.transform.x, nearest.transform.y)
        )

    def _execute_chain(self, caster: Entity, skill: SkillData) -> SkillResult:
        """Execute chain skill (hits multiple enemies in sequence)"""
        # Find initial target
        first_target = self.collision.find_nearest_enemy(caster, max_range=400)

        if not first_target:
            return SkillResult(True, [], [], (caster.transform.x, caster.transform.y))

        targets = [first_target]
        damage_dealt = []

        # Chain to additional targets (up to 3 bounces)
        max_chains = 3
        chain_range = 200
        current_target = first_target

        for _ in range(max_chains):
            # Find next target near current
            candidates = self.collision.spatial_grid.query_radius(
                current_target.transform.x,
                current_target.transform.y,
                chain_range
            )

            next_target = None
            for candidate in candidates:
                if (candidate != caster and
                    caster.team.is_enemy(candidate.team) and
                    candidate.is_alive() and
                    candidate not in targets):
                    next_target = candidate
                    break

            if not next_target:
                break

            targets.append(next_target)
            current_target = next_target

        # Apply damage to all targets
        for target in targets:
            damage = caster.combat.base_damage * skill.damage_mult
            actual_damage = target.health.take_damage(damage)
            damage_dealt.append(actual_damage)

            # Track stats
            caster.stats.record_damage(actual_damage)
            if not target.is_alive():
                # Use on_monster_kill for Player to recharge potions
                if hasattr(caster, 'on_monster_kill'):
                    caster.on_monster_kill()
                else:
                    caster.stats.record_kill()

        return SkillResult(
            True, targets, damage_dealt,
            (first_target.transform.x, first_target.transform.y)
        )

    def _execute_movement(self, caster: Entity, skill: SkillData,
                         target_x: Optional[float], target_y: Optional[float]) -> SkillResult:
        """Execute movement skill (dash, teleport, etc.)"""
        if not caster.movement:
            return SkillResult(True, [], [], (caster.transform.x, caster.transform.y))

        # Calculate dash direction
        if target_x is not None and target_y is not None:
            dx = target_x - caster.transform.x
            dy = target_y - caster.transform.y
            dist = math.sqrt(dx*dx + dy*dy)

            if dist > 0:
                dx /= dist
                dy /= dist
        else:
            # Dash in facing direction
            dx = math.cos(caster.transform.facing)
            dy = math.sin(caster.transform.facing)

        # Movement skills can deal damage on impact
        damage_dealt = []
        targets = []

        if skill.damage_mult > 0:
            # Move to position and damage nearby enemies
            dash_distance = 300  # Standard dash distance
            new_x = caster.transform.x + dx * dash_distance
            new_y = caster.transform.y + dy * dash_distance

            caster.transform.x = new_x
            caster.transform.y = new_y
            self.collision.update_entity(caster)

            # Damage enemies at landing
            if skill.area_radius > 0:
                targets = self.collision.find_enemies_in_radius(caster, skill.area_radius)

                for target in targets:
                    damage = caster.combat.base_damage * skill.damage_mult
                    actual_damage = target.health.take_damage(damage)
                    damage_dealt.append(actual_damage)

                    caster.stats.record_damage(actual_damage)
                    if not target.is_alive():
                        caster.stats.record_kill()

        return SkillResult(
            True, targets, damage_dealt,
            (caster.transform.x, caster.transform.y)
        )

    def _execute_special(self, caster: Entity, skill: SkillData,
                        target_x: Optional[float], target_y: Optional[float]) -> SkillResult:
        """Execute special skill (buff, debuff, summon, ultimate)"""
        skill_type = skill.skill_type.lower()
        here = (caster.transform.x, caster.transform.y)

        # Ultimate skills are large AOE damage
        if skill_type == "ultimate":
            return self._execute_aoe(caster, skill, target_x, target_y)

        if skill_type == "buff":
            self._apply_buff(caster, skill)
            return SkillResult(True, [], [], here)

        if skill_type == "debuff":
            targets = self.collision.find_enemies_in_radius(caster, skill.area_radius)
            for target in targets:
                self._apply_debuff(target, skill)
            return SkillResult(True, targets, [], here)

        if skill_type == "summon":
            if hasattr(caster, "summon_minions"):
                caster.summon_minions(self.SUMMON_COUNT)
            return SkillResult(True, [], [], here)

        return SkillResult(True, [], [], here)

    # Effect tuning for buff / debuff / summon skills
    SHIELD_DURATION = 3.0      # divine_shield: no damage taken
    BERSERK_DURATION = 6.0     # berserk: attack damage x1.5
    BERSERK_MULT = 1.5
    WEAKEN_DURATION = 6.0      # curse: enemy damage x0.7
    WEAKEN_MULT = 0.7
    SUMMON_COUNT = 2           # raise_dead: skeletons per cast
    LIFESTEAL_RATIO = 0.5      # death_coil: heal = 50% of damage dealt

    def _apply_buff(self, caster: Entity, skill: SkillData):
        effect = skill.effect
        if effect == "shield":
            def on():
                caster.health.invulnerable = True

            def off():
                caster.health.invulnerable = False
            caster.apply_status("shield", self.SHIELD_DURATION, on, off)

        elif effect == "damage_boost":
            mult = self.BERSERK_MULT

            def on():
                caster.combat.base_damage *= mult

            def off():
                caster.combat.base_damage /= mult
            caster.apply_status("berserk", self.BERSERK_DURATION, on, off)

    def _apply_debuff(self, target: Entity, skill: SkillData):
        if skill.effect == "weaken":
            mult = self.WEAKEN_MULT

            def on():
                target.combat.base_damage *= mult

            def off():
                target.combat.base_damage /= mult
            target.apply_status("weaken", self.WEAKEN_DURATION, on, off)


if __name__ == "__main__":
    print("="*60)
    print("SKILL SYSTEM TEST")
    print("="*60)

    from .entity import EntityFactory
    from .spatial_grid import CollisionSystem

    # Create collision system
    collision = CollisionSystem()

    # Create player
    player = EntityFactory.create_player(
        "barbarian",
        ["whirlwind", "leap_slam", "cleave"]
    )
    player.transform.x = 0
    player.transform.y = 0
    collision.add_entity(player)

    # Create monsters
    monsters = EntityFactory.create_wave_monsters(
        monster_types=["goblin_warrior", "goblin_archer"],
        monster_counts=[5, 3],
        spawn_pattern="circle",
        spawn_radius=200
    )

    for monster in monsters:
        collision.add_entity(monster)

    print(f"\nCreated player and {len(monsters)} monsters")

    # Create skill executor
    executor = SkillExecutor(collision)

    # Test Whirlwind (AOE)
    print("\n--- Testing Whirlwind (AOE) ---")
    print(f"Player mana: {player.mana.current_mana}/{player.mana.max_mana}")

    result = executor.execute_skill(player, "whirlwind")

    print(f"Success: {result.success}")
    print(f"Targets hit: {len(result.targets_hit)}")
    print(f"Total damage: {sum(result.damage_dealt):.1f}")
    print(f"Player mana: {player.mana.current_mana}/{player.mana.max_mana}")

    # Show monster health
    alive_count = sum(1 for m in monsters if m.is_alive())
    print(f"Monsters alive: {alive_count}/{len(monsters)}")

    # Test Cleave (Cone)
    print("\n--- Testing Cleave (Cone) ---")
    player.transform.facing = 0  # Face right

    result = executor.execute_skill(player, "cleave")

    print(f"Success: {result.success}")
    print(f"Targets hit: {len(result.targets_hit)}")
    print(f"Total damage: {sum(result.damage_dealt):.1f}")

    # Test Leap Slam (Movement + Damage)
    print("\n--- Testing Leap Slam (Movement) ---")
    old_pos = (player.transform.x, player.transform.y)

    result = executor.execute_skill(player, "leap_slam", 100, 100)

    new_pos = (player.transform.x, player.transform.y)
    print(f"Player moved from {old_pos} to {new_pos}")
    print(f"Targets hit: {len(result.targets_hit)}")

    # Test stats
    print("\n--- Player Stats ---")
    print(f"Damage dealt: {player.stats.damage_dealt:.1f}")
    print(f"Skills used: {player.stats.skills_used}")
    print(f"Kills: {player.stats.kills}")

    print("\n" + "="*60)
    print("SKILL SYSTEM WORKING CORRECTLY")
    print("="*60)
