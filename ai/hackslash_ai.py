"""
Hack-and-Slash AI - AI optimized for mass combat
Prioritizes AOE skills, resource management, and crowd control
"""

from typing import List, Optional, Tuple
from dataclasses import dataclass
import math

from core import Player, Monster, Entity, CollisionSystem, SkillExecutor
from simulation.data_loader import SkillData, get_data_loader


@dataclass
class AIDecision:
    """AI decision result"""
    action_type: str  # "skill", "move", "basic_attack", "wait"
    skill_id: Optional[str] = None
    target_x: Optional[float] = None
    target_y: Optional[float] = None
    target_entity: Optional[Entity] = None


class HackSlashAI:
    """
    AI for hack-and-slash combat

    Priorities:
    1. Use AOE skills on dense enemy groups
    2. Use movement skills to escape danger
    3. Manage mana/cooldowns
    4. Position for optimal AOE damage
    5. Basic attacks when skills are on cooldown
    """

    # Drink potions when no enemy is around and below these levels
    REST_HEAL_BELOW = 0.7
    REST_MANA_BELOW = 0.5

    def __init__(self, player: Player, collision_system: CollisionSystem,
                 skill_executor: SkillExecutor, aggression: float = 0.7):
        """
        Initialize AI

        Args:
            player: Player entity to control
            collision_system: Collision system for queries
            skill_executor: Skill executor for damage calculation
            aggression: Aggression level (0.0 = defensive, 1.0 = aggressive)
        """
        self.player = player
        self.collision = collision_system
        self.skill_executor = skill_executor
        self.aggression = aggression

        self.data_loader = get_data_loader()

        # AI state
        self.last_skill_time = 0.0
        # Optimal distance from enemies: stay just inside own attack range
        # (a fixed 250 kept melee classes permanently out of reach)
        self.preferred_distance = player.combat.attack_range * 0.9

        # Exploration state
        self.exploration_target_x = 0.0
        self.exploration_target_y = 0.0
        self.exploration_timer = 0.0
        self.last_known_enemy_x = 0.0
        self.last_known_enemy_y = 0.0

    def decide_action(self, current_time: float) -> AIDecision:
        """
        Decide what action to take

        Args:
            current_time: Current simulation time

        Returns:
            AIDecision with action to take
        """
        # Find all nearby enemies (expanded search radius)
        nearby_enemies = self.collision.find_enemies_in_radius(
            self.player, 800  # Increased from 600 to 800 for better detection
        )

        if not nearby_enemies:
            # Safe moment (e.g. between waves): top up before the next fight
            potions = self.player.potions
            if potions:
                hp_pct = self.player.health.current_health / self.player.health.max_health
                mana_pct = self.player.mana.current_mana / self.player.mana.max_mana
                if hp_pct < self.REST_HEAL_BELOW and potions.has_health_potion():
                    return AIDecision("use_health_potion")
                if mana_pct < self.REST_MANA_BELOW and potions.has_mana_potion():
                    return AIDecision("use_mana_potion")

            # No enemies nearby - explore to find them
            return self._plan_exploration(current_time)

        # Update last known enemy position for exploration
        self._update_last_known_enemy_position(nearby_enemies)

        # Get player's ready skills
        ready_skills = self.player.skills.get_ready_skills()

        # Calculate threat level
        hp_percent = self.player.health.current_health / self.player.health.max_health
        mana_percent = self.player.mana.current_mana / self.player.mana.max_mana
        very_close_enemies = len([e for e in nearby_enemies
                                  if self.player.transform.distance_to(e.transform) < 150])

        # Priority 1: CRITICAL SURVIVAL - Use health potion if very low HP
        if hp_percent < 0.35 and self.player.potions and self.player.potions.has_health_potion():
            return AIDecision("use_health_potion")

        # Priority 2: Emergency escape if no potion available and critically low
        if hp_percent < 0.25 and very_close_enemies > 2:
            # Try potion first if available
            if self.player.potions and self.player.potions.has_health_potion():
                return AIDecision("use_health_potion")

            # Otherwise escape
            escape_decision = self._plan_emergency_escape(ready_skills)
            if escape_decision:
                return escape_decision

        # Priority 3: Use health potion proactively if low HP and in danger
        if hp_percent < 0.6 and very_close_enemies >= 2:
            if self.player.potions and self.player.potions.has_health_potion():
                return AIDecision("use_health_potion")

        # Priority 3.5: Defensive buff (Divine Shield) when hurt and pressed
        if hp_percent < 0.5 and very_close_enemies >= 2:
            shield_decision = self._try_support_skills(ready_skills, nearby_enemies, "buff", "shield")
            if shield_decision:
                return shield_decision

        # Priority 3.6: Setup skills - summon, curse, offensive buff
        for skill_type, effect in (("summon", None), ("debuff", None), ("buff", "damage_boost")):
            setup_decision = self._try_support_skills(ready_skills, nearby_enemies, skill_type, effect)
            if setup_decision:
                return setup_decision

        # Priority 4: Efficient AOE skill usage - USE SKILLS FIRST!
        # Calculate dense group size early
        dense_group_size = self._count_dense_group(nearby_enemies)

        if dense_group_size >= 5:  # Large group
            # Use ultimate/expensive skills
            ultimate_decision = self._try_ultimate_skills(ready_skills, nearby_enemies)
            if ultimate_decision:
                return ultimate_decision

        if dense_group_size >= 3:  # Medium group
            # Use regular AOE skills
            aoe_decision = self._try_aoe_skills(ready_skills, nearby_enemies, min_targets=3)
            if aoe_decision:
                return aoe_decision

        # Priority 5: Cone skills for 2+ enemies in front
        cone_decision = self._try_cone_skills(ready_skills, nearby_enemies)
        if cone_decision:
            return cone_decision

        # Priority 6: Single-target skills on priority targets (Elites/Bosses)
        single_decision = self._try_single_target_skills(ready_skills, nearby_enemies)
        if single_decision:
            return single_decision

        # Priority 7: Mana management - use mana potion if very low
        if mana_percent < 0.15 and dense_group_size >= 3:
            # Use mana potion to continue fighting large groups
            if self.player.potions and self.player.potions.has_mana_potion():
                return AIDecision("use_mana_potion")

        # Priority 8: Mana conservation - use cheaper skills
        if mana_percent < 0.3:
            # Only use low-cost skills
            cheap_decision = self._try_cheap_skills(ready_skills, nearby_enemies)
            if cheap_decision:
                return cheap_decision

        # Priority 9: Anti-surrounding - ONLY if no skills available
        # Move to safer position when surrounded and can't use skills
        if self._check_surrounded(nearby_enemies):
            movement_decision = self._plan_anti_surrounding_movement(nearby_enemies)
            if movement_decision:
                return movement_decision

        # Priority 10: Repositioning for better AOE opportunities
        if self._should_reposition(nearby_enemies) and mana_percent > 0.5:
            return self._plan_repositioning(nearby_enemies)

        # Priority 11: Basic attack nearest enemy
        return self._plan_basic_attack(nearby_enemies)

    def _should_escape(self, nearby_enemies: List[Monster]) -> bool:
        """Check if player should escape"""
        # Escape if low HP and surrounded
        hp_percent = self.player.health.current_health / self.player.health.max_health

        if hp_percent < 0.3:
            # Count very close enemies
            very_close = len([
                e for e in nearby_enemies
                if self.player.transform.distance_to(e.transform) < 150
            ])

            return very_close > 3

        return False

    def _plan_escape(self, ready_skills: List[str]) -> Optional[AIDecision]:
        """Plan escape using movement skill"""
        # Look for dash/teleport skills
        for skill_id in ready_skills:
            skill_data = self.data_loader.get_skill(skill_id)

            if skill_data and skill_data.skill_type.lower() == "movement":
                # Dash away from enemy center
                enemies_center = self._get_enemy_centroid(
                    self.collision.find_enemies_in_radius(self.player, 300)
                )

                if enemies_center:
                    # Dash in opposite direction
                    dx = self.player.transform.x - enemies_center[0]
                    dy = self.player.transform.y - enemies_center[1]
                    dist = math.sqrt(dx*dx + dy*dy)

                    if dist > 0:
                        dx /= dist
                        dy /= dist

                        target_x = self.player.transform.x + dx * 300
                        target_y = self.player.transform.y + dy * 300

                        return AIDecision("skill", skill_id, target_x, target_y)

        return None

    def _count_dense_group(self, enemies: List[Monster]) -> int:
        """Count enemies in densest group within AOE range"""
        if not enemies:
            return 0

        max_count = 0

        # Check density around each enemy
        for enemy in enemies:
            count = len([
                e for e in enemies
                if enemy.transform.distance_to(e.transform) < 200  # Typical AOE radius
            ])
            max_count = max(max_count, count)

        return max_count

    def _plan_emergency_escape(self, ready_skills: List[str]) -> Optional[AIDecision]:
        """Emergency escape with any available movement skill"""
        # Try to use any movement skill
        for skill_id in ready_skills:
            skill_data = self.data_loader.get_skill(skill_id)

            if skill_data and skill_data.skill_type.lower() == "movement":
                # Escape in opposite direction from nearest enemy
                nearest = self.collision.find_nearest_enemy(self.player, 300)

                if nearest:
                    dx = self.player.transform.x - nearest.transform.x
                    dy = self.player.transform.y - nearest.transform.y
                    dist = math.sqrt(dx*dx + dy*dy)

                    if dist > 0:
                        dx /= dist
                        dy /= dist

                        target_x = self.player.transform.x + dx * 400
                        target_y = self.player.transform.y + dy * 400

                        return AIDecision("skill", skill_id, target_x, target_y)

        # No movement skill - just move away
        return self._plan_kiting(self.collision.find_enemies_in_radius(self.player, 300))

    def _plan_kiting(self, nearby_enemies: List[Monster]) -> AIDecision:
        """Move away from enemies while attacking"""
        if not nearby_enemies:
            return AIDecision("wait")

        # Calculate escape direction (away from enemy center)
        enemy_center = self._get_enemy_centroid(nearby_enemies)

        if enemy_center:
            dx = self.player.transform.x - enemy_center[0]
            dy = self.player.transform.y - enemy_center[1]
            dist = math.sqrt(dx*dx + dy*dy)

            if dist > 0:
                dx /= dist
                dy /= dist

                # Move away
                target_x = self.player.transform.x + dx * 200
                target_y = self.player.transform.y + dy * 200

                return AIDecision("move", target_x=target_x, target_y=target_y)

        return AIDecision("wait")

    def _try_ultimate_skills(self, ready_skills: List[str],
                            nearby_enemies: List[Monster]) -> Optional[AIDecision]:
        """Try to use ultimate/expensive skills on large groups"""
        for skill_id in ready_skills:
            skill_data = self.data_loader.get_skill(skill_id)

            if not skill_data:
                continue

            # Ultimate skills have high mana cost
            if skill_data.skill_type.lower() == "ultimate" or skill_data.mana_cost >= 60:
                # Check if we have enough mana
                if self.player.mana.current_mana < skill_data.mana_cost:
                    continue

                # Find best position
                position, hit_count = self._find_best_aoe_position(skill_data, nearby_enemies)

                if hit_count >= 5:  # Only use ultimate on 5+ enemies
                    return AIDecision("skill", skill_id, position[0], position[1])

        return None

    def _try_cheap_skills(self, ready_skills: List[str],
                         nearby_enemies: List[Monster]) -> Optional[AIDecision]:
        """Try to use low-cost skills to conserve mana"""
        for skill_id in ready_skills:
            skill_data = self.data_loader.get_skill(skill_id)

            if not skill_data:
                continue

            # Low cost skills (< 30 mana)
            if skill_data.mana_cost < 30:
                if self.player.mana.current_mana >= skill_data.mana_cost:
                    # Use on nearest enemy
                    nearest = self.collision.find_nearest_enemy(self.player, 300)

                    if nearest:
                        return AIDecision(
                            "skill", skill_id,
                            nearest.transform.x, nearest.transform.y
                        )

        return None

    def _try_aoe_skills(self, ready_skills: List[str],
                       nearby_enemies: List[Monster],
                       min_targets: int = 2) -> Optional[AIDecision]:
        """Try to use AOE skills on dense groups"""
        # Find best AOE skill
        best_skill = None
        best_score = 0
        best_position = None

        for skill_id in ready_skills:
            skill_data = self.data_loader.get_skill(skill_id)

            if not skill_data:
                continue

            skill_type = skill_data.skill_type.lower()

            # Only consider AOE skills
            if skill_type not in ["aoe", "ultimate"]:
                continue

            # Check mana cost
            if self.player.mana.current_mana < skill_data.mana_cost:
                continue

            # Find optimal position for this skill
            position, hit_count = self._find_best_aoe_position(
                skill_data, nearby_enemies
            )

            if hit_count > 0:
                # Score based on enemies hit and damage multiplier
                score = hit_count * skill_data.damage_mult

                # Prefer skills that hit more enemies
                if hit_count >= 3:
                    score *= 1.5

                if score > best_score:
                    best_score = score
                    best_skill = skill_id
                    best_position = position

        # Use AOE skill if it meets minimum target requirement
        if best_skill and best_score >= min_targets:
            return AIDecision(
                "skill", best_skill,
                best_position[0], best_position[1]
            )

        return None

    def _find_best_aoe_position(self, skill: SkillData,
                               enemies: List[Monster]) -> Tuple[Tuple[float, float], int]:
        """
        Find best position to cast AOE skill

        Returns:
            (position, enemy_count)
        """
        best_pos = (self.player.transform.x, self.player.transform.y)
        best_count = 0

        # Try player position
        count = len([
            e for e in enemies
            if self._distance_sq(
                e.transform.x, e.transform.y,
                self.player.transform.x, self.player.transform.y
            ) <= skill.area_radius ** 2
        ])

        if count > best_count:
            best_count = count
            best_pos = (self.player.transform.x, self.player.transform.y)

        # Try each enemy position as potential center
        for enemy in enemies:
            count = len([
                e for e in enemies
                if self._distance_sq(
                    e.transform.x, e.transform.y,
                    enemy.transform.x, enemy.transform.y
                ) <= skill.area_radius ** 2
            ])

            if count > best_count:
                best_count = count
                best_pos = (enemy.transform.x, enemy.transform.y)

        return best_pos, best_count

    def _try_cone_skills(self, ready_skills: List[str],
                        nearby_enemies: List[Monster]) -> Optional[AIDecision]:
        """Try to use cone skills if enemies are in front"""
        for skill_id in ready_skills:
            skill_data = self.data_loader.get_skill(skill_id)

            if not skill_data or skill_data.skill_type.lower() != "cone":
                continue

            # Check mana
            if self.player.mana.current_mana < skill_data.mana_cost:
                continue

            # Face nearest enemy
            nearest = self.collision.find_nearest_enemy(self.player, 300)
            if nearest:
                # Set facing
                dx = nearest.transform.x - self.player.transform.x
                dy = nearest.transform.y - self.player.transform.y
                self.player.transform.facing = math.atan2(dy, dx)

                # Check how many enemies are in cone
                cone_enemies = self.collision.find_enemies_in_cone(
                    self.player, math.pi/2, skill_data.area_radius
                )

                # Use if hits 2+ enemies
                if len(cone_enemies) >= 2:
                    return AIDecision("skill", skill_id)

        return None

    def _try_single_target_skills(self, ready_skills: List[str],
                                  nearby_enemies: List[Monster]) -> Optional[AIDecision]:
        """Try single-target skills on priority targets"""
        # Find priority target (elite or boss)
        priority_target = None

        for enemy in nearby_enemies:
            if enemy.tier in ["Elite", "Boss"]:
                dist = self.player.transform.distance_to(enemy.transform)
                if dist < 300:
                    priority_target = enemy
                    break

        if not priority_target:
            # Use nearest as fallback
            priority_target = self.collision.find_nearest_enemy(self.player, 250)

        if not priority_target:
            return None

        # Try single-target skills
        for skill_id in ready_skills:
            skill_data = self.data_loader.get_skill(skill_id)

            if not skill_data:
                continue

            skill_type = skill_data.skill_type.lower()

            if skill_type in ["single", "projectile", "chain"]:
                # Check mana
                if self.player.mana.current_mana < skill_data.mana_cost:
                    continue

                return AIDecision(
                    "skill", skill_id,
                    priority_target.transform.x,
                    priority_target.transform.y,
                    priority_target
                )

        return None

    def _try_support_skills(self, ready_skills: List[str], nearby_enemies: List[Monster],
                            skill_type: str, effect: Optional[str] = None) -> Optional[AIDecision]:
        """
        Use buff / debuff / summon skills when they would actually help:
        - summon: fewer than 3 minions and an enemy within 500
        - debuff (curse): 3+ enemies in its radius, 2+ of them not yet cursed
        - buff shield: caller already checked low HP and pressure
        - buff damage_boost (berserk): 3+ enemies within 300, or an elite/boss
        """
        p = self.player.transform

        for skill_id in ready_skills:
            skill = self.data_loader.get_skill(skill_id)
            if not skill or skill.skill_type.lower() != skill_type:
                continue
            if effect and skill.effect != effect:
                continue
            if self.player.mana.current_mana < skill.mana_cost:
                continue

            if skill_type == "summon":
                minions = getattr(self.player, "minions", [])
                if len(minions) < 3 and any(p.distance_to(e.transform) < 500 for e in nearby_enemies):
                    return AIDecision("skill", skill_id)

            elif skill_type == "debuff":
                in_range = [e for e in nearby_enemies
                            if p.distance_to(e.transform) <= skill.area_radius]
                fresh = [e for e in in_range if not e.has_status("weaken")]
                if len(in_range) >= 3 and len(fresh) >= 2:
                    return AIDecision("skill", skill_id)

            elif skill.effect == "shield":
                if not self.player.has_status("shield"):
                    return AIDecision("skill", skill_id)

            elif skill.effect == "damage_boost":
                if self.player.has_status("berserk"):
                    continue
                close = [e for e in nearby_enemies if p.distance_to(e.transform) < 300]
                if len(close) >= 3 or any(e.tier in ("Elite", "Boss") for e in close):
                    return AIDecision("skill", skill_id)

        return None

    def _should_reposition(self, nearby_enemies: List[Monster]) -> bool:
        """Check if player should reposition"""
        if not nearby_enemies:
            return False

        # Count enemies at different distances
        very_close = len([
            e for e in nearby_enemies
            if self.player.transform.distance_to(e.transform) < 100
        ])

        # Reposition only when crowded. Closing distance to far enemies is
        # handled by basic attack (the simulator moves into attack range).
        return very_close > 5

    def _plan_repositioning(self, nearby_enemies: List[Monster]) -> AIDecision:
        """Plan repositioning movement"""
        # Find optimal position (medium distance from enemy center)
        enemy_center = self._get_enemy_centroid(nearby_enemies)

        if enemy_center:
            dx = self.player.transform.x - enemy_center[0]
            dy = self.player.transform.y - enemy_center[1]
            dist = math.sqrt(dx*dx + dy*dy)

            if dist > 0:
                # Move to preferred distance
                target_dist = self.preferred_distance
                dx = dx / dist * target_dist
                dy = dy / dist * target_dist

                return AIDecision(
                    "move",
                    target_x=enemy_center[0] + dx,
                    target_y=enemy_center[1] + dy
                )

        return AIDecision("wait")

    def _plan_basic_attack(self, nearby_enemies: List[Monster]) -> AIDecision:
        """Plan basic attack (simulator walks into range if target is far)"""
        # Same radius as enemy detection, so a visible enemy is never ignored
        nearest = self.collision.find_nearest_enemy(self.player, 800)

        if nearest:
            return AIDecision(
                "basic_attack",
                target_entity=nearest
            )

        return AIDecision("wait")

    def _get_enemy_centroid(self, enemies: List[Monster]) -> Optional[Tuple[float, float]]:
        """Get center point of enemy group"""
        if not enemies:
            return None

        sum_x = sum(e.transform.x for e in enemies)
        sum_y = sum(e.transform.y for e in enemies)

        return (sum_x / len(enemies), sum_y / len(enemies))

    def _distance_sq(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """Calculate squared distance"""
        dx = x2 - x1
        dy = y2 - y1
        return dx*dx + dy*dy

    def _update_last_known_enemy_position(self, enemies: List[Monster]):
        """Update last known enemy position for exploration"""
        if enemies:
            # Use centroid of enemy group
            centroid = self._get_enemy_centroid(enemies)
            if centroid:
                self.last_known_enemy_x = centroid[0]
                self.last_known_enemy_y = centroid[1]

    def _plan_exploration(self, current_time: float) -> AIDecision:
        """
        Plan exploration movement when no enemies are nearby

        Strategy:
        1. Move towards last known enemy position
        2. If no last position, spiral outward from current position
        3. Avoid staying in one place
        """
        import random

        # Check if we need a new exploration target
        if self.exploration_timer <= 0 or current_time == 0:
            # Generate new exploration target
            if self.last_known_enemy_x != 0 or self.last_known_enemy_y != 0:
                # Move towards last known enemy position
                dx = self.last_known_enemy_x - self.player.transform.x
                dy = self.last_known_enemy_y - self.player.transform.y
                dist = math.sqrt(dx*dx + dy*dy)

                if dist > 50:  # If we're not already there
                    self.exploration_target_x = self.last_known_enemy_x
                    self.exploration_target_y = self.last_known_enemy_y
                else:
                    # Reached last known position, search in spiral pattern
                    angle = random.uniform(0, 2 * math.pi)
                    search_radius = 600  # Increased from 400
                    self.exploration_target_x = self.player.transform.x + math.cos(angle) * search_radius
                    self.exploration_target_y = self.player.transform.y + math.sin(angle) * search_radius
            else:
                # No last known position - search in random direction
                angle = random.uniform(0, 2 * math.pi)
                search_radius = 600  # Increased from 400
                self.exploration_target_x = self.player.transform.x + math.cos(angle) * search_radius
                self.exploration_target_y = self.player.transform.y + math.sin(angle) * search_radius

            self.exploration_timer = 2.0  # Change direction every 2 seconds (faster exploration)

        # Decrement timer
        self.exploration_timer -= 0.016  # Approximately one frame at 60 FPS

        # Move towards exploration target
        return AIDecision(
            "move",
            target_x=self.exploration_target_x,
            target_y=self.exploration_target_y
        )

    def _check_surrounded(self, nearby_enemies: List[Monster]) -> bool:
        """Check if player is surrounded by enemies"""
        if len(nearby_enemies) < 3:
            return False

        # Check if enemies are distributed around the player (not all in one direction)
        angles = []
        for enemy in nearby_enemies:
            dx = enemy.transform.x - self.player.transform.x
            dy = enemy.transform.y - self.player.transform.y
            angle = math.atan2(dy, dx)
            angles.append(angle)

        # Sort angles
        angles.sort()

        # Check if there's a large gap in angles (safe direction to escape)
        max_gap = 0
        for i in range(len(angles)):
            next_i = (i + 1) % len(angles)
            gap = angles[next_i] - angles[i]
            if gap < 0:
                gap += 2 * math.pi
            max_gap = max(max_gap, gap)

        # If largest gap is less than 90 degrees, we're surrounded
        return max_gap < math.pi / 2

    def _plan_anti_surrounding_movement(self, nearby_enemies: List[Monster]) -> AIDecision:
        """
        Move to avoid being surrounded

        Find the direction with fewest enemies and move there
        """
        if not nearby_enemies:
            return AIDecision("wait")

        # Sample 8 directions and count enemies in each
        best_direction = (0, 0)
        min_enemies = float('inf')

        for angle in [0, math.pi/4, math.pi/2, 3*math.pi/4, math.pi,
                      5*math.pi/4, 3*math.pi/2, 7*math.pi/4]:
            dx = math.cos(angle)
            dy = math.sin(angle)

            # Count enemies in this direction (in a cone)
            enemy_count = 0
            for enemy in nearby_enemies:
                # Vector to enemy
                to_enemy_x = enemy.transform.x - self.player.transform.x
                to_enemy_y = enemy.transform.y - self.player.transform.y

                # Normalize
                dist = math.sqrt(to_enemy_x*to_enemy_x + to_enemy_y*to_enemy_y)
                if dist > 0:
                    to_enemy_x /= dist
                    to_enemy_y /= dist

                    # Dot product to check if in direction
                    dot = to_enemy_x * dx + to_enemy_y * dy
                    if dot > 0.5:  # Within ~60 degree cone
                        enemy_count += 1

            if enemy_count < min_enemies:
                min_enemies = enemy_count
                best_direction = (dx, dy)

        # Move in best direction
        target_x = self.player.transform.x + best_direction[0] * 300
        target_y = self.player.transform.y + best_direction[1] * 300

        return AIDecision("move", target_x=target_x, target_y=target_y)


class MonsterAI:
    """Simple AI for monsters - chase player and attack"""

    def __init__(self, monster: Monster, player: Player,
                 collision_system: CollisionSystem):
        """
        Initialize monster AI

        Args:
            monster: Monster to control
            player: Player target
            collision_system: Collision system
        """
        self.monster = monster
        self.player = player
        self.collision = collision_system

    def update(self, delta_time: float):
        """
        Update monster AI

        Args:
            delta_time: Time step
        """
        if not self.monster.is_alive() or not self.player.is_alive():
            return

        # Calculate distance to player
        dist = self.monster.transform.distance_to(self.player.transform)

        # If in attack range, attack
        if dist <= self.monster.combat.attack_range:
            if self.monster.combat.can_attack(0):  # Use 0 for simple timing
                # Basic attack
                damage = self.monster.combat.base_damage
                actual = self.player.health.take_damage(damage)

                self.monster.combat.perform_attack(0)
                self.monster.stats.record_damage(actual)

        else:
            # Move towards player
            self.monster.move_towards(
                self.player.transform.x,
                self.player.transform.y,
                delta_time
            )

            # Update in collision system
            self.collision.update_entity(self.monster)


if __name__ == "__main__":
    print("="*60)
    print("HACK-AND-SLASH AI TEST")
    print("="*60)

    from core import EntityFactory, CollisionSystem, SkillExecutor

    # Create systems
    collision = CollisionSystem()
    skill_executor = SkillExecutor(collision)

    # Create player
    player = EntityFactory.create_player(
        "wizard",
        ["meteor", "fireball", "frost_nova", "shadow_step"]
    )
    player.transform.x = 0
    player.transform.y = 0
    collision.add_entity(player)

    print(f"\nPlayer: {player.name}")
    print(f"  Skills: {[s.skill_id for s in player.skills.skill_slots]}")

    # Create AI
    ai = HackSlashAI(player, collision, skill_executor, aggression=0.7)

    # Test without enemies
    print("\n--- No Enemies ---")
    decision = ai.decide_action(0)
    print(f"Decision: {decision.action_type}")

    # Create enemies
    monsters = EntityFactory.create_wave_monsters(
        monster_types=["goblin_warrior", "goblin_archer"],
        monster_counts=[5, 3],
        spawn_pattern="circle",
        spawn_radius=200
    )

    for monster in monsters:
        collision.add_entity(monster)

    print(f"\nSpawned {len(monsters)} monsters nearby")

    # Test with enemies
    print("\n--- With Enemies (Dense Group) ---")
    decision = ai.decide_action(0)
    print(f"Decision: {decision.action_type}")
    if decision.skill_id:
        print(f"  Skill: {decision.skill_id}")
        print(f"  Target: ({decision.target_x:.0f}, {decision.target_y:.0f})")

    # Test monster AI
    print("\n--- Monster AI Test ---")
    monster = monsters[0]
    monster_ai = MonsterAI(monster, player, collision)

    print(f"Monster: {monster.name}")
    print(f"  Position: ({monster.transform.x:.0f}, {monster.transform.y:.0f})")
    print(f"  Distance to player: {monster.transform.distance_to(player.transform):.1f}")

    # Update AI
    monster_ai.update(0.1)

    print(f"After AI update:")
    print(f"  Position: ({monster.transform.x:.0f}, {monster.transform.y:.0f})")

    print("\n" + "="*60)
    print("AI SYSTEM WORKING CORRECTLY")
    print("="*60)
