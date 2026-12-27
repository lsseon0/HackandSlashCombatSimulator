"""
Advanced Monster AI - Different attack patterns and special abilities
"""

import math
import random
from typing import Optional

from core import Monster, Player, Entity, CollisionSystem
from simulation.data_loader import get_data_loader


class AdvancedMonsterAI:
    """Advanced monster AI with attack patterns and special abilities"""

    SPAWN_GRACE = 1.0  # seconds before a new monster may attack

    def __init__(self, monster: Monster, player: Player, collision_system: CollisionSystem):
        """
        Initialize advanced monster AI

        Args:
            monster: Monster to control
            player: Player target
            collision_system: Collision system
        """
        self.monster = monster
        self.player = player
        self.collision = collision_system

        # AI state. Freshly spawned monsters wait SPAWN_GRACE seconds before
        # their first attack or ability, so a wave can't open with an instant
        # volley from every ranged monster at once.
        self.attack_cooldown = self.SPAWN_GRACE
        self.ability_cooldown = self.SPAWN_GRACE
        self.kite_direction = 1  # For kiting behavior
        self.last_player_pos = (player.transform.x, player.transform.y)

        # Pattern-specific timers
        self.charge_cooldown = self.SPAWN_GRACE
        self.teleport_cooldown = self.SPAWN_GRACE
        self.regen_timer = 0.0
        self.shield_active = False
        self.shield_timer = 0.0

    def update(self, delta_time: float):
        """
        Update monster AI with advanced patterns

        Args:
            delta_time: Time step
        """
        if not self.monster.is_alive() or not self.player.is_alive():
            return

        # Update cooldowns
        self.attack_cooldown = max(0, self.attack_cooldown - delta_time)
        self.ability_cooldown = max(0, self.ability_cooldown - delta_time)
        self.charge_cooldown = max(0, self.charge_cooldown - delta_time)
        self.teleport_cooldown = max(0, self.teleport_cooldown - delta_time)
        self.shield_timer = max(0, self.shield_timer - delta_time)

        if self.shield_timer <= 0:
            self.shield_active = False

        # Execute special ability
        self._execute_special_ability(delta_time)

        # Execute attack pattern
        pattern = self.monster.monster_data.attack_pattern

        if pattern == "melee":
            self._melee_pattern(delta_time)
        elif pattern == "ranged":
            self._ranged_pattern(delta_time)
        elif pattern == "aggressive":
            self._aggressive_pattern(delta_time)
        elif pattern == "defensive":
            self._defensive_pattern(delta_time)
        elif pattern == "caster":
            self._caster_pattern(delta_time)
        elif pattern == "boss":
            self._boss_pattern(delta_time)
        else:
            self._melee_pattern(delta_time)  # Default

    def _melee_pattern(self, delta_time: float):
        """Basic melee - chase and attack"""
        dist = self.monster.transform.distance_to(self.player.transform)

        if dist <= self.monster.combat.attack_range:
            self._basic_attack()
        else:
            self._move_to_player(delta_time)

    def _ranged_pattern(self, delta_time: float):
        """Ranged - maintain distance and attack"""
        dist = self.monster.transform.distance_to(self.player.transform)

        optimal_range = self.monster.combat.attack_range * 0.8

        if dist < optimal_range - 50:
            # Too close - back away
            self._move_away_from_player(delta_time)
        elif dist > self.monster.combat.attack_range:
            # Too far - get closer
            self._move_to_player(delta_time)
        else:
            # In range - attack
            self._basic_attack()

    def _aggressive_pattern(self, delta_time: float):
        """Aggressive - rush player and attack rapidly"""
        dist = self.monster.transform.distance_to(self.player.transform)

        # Move faster when aggressive
        speed_mult = 1.3

        if dist <= self.monster.combat.attack_range:
            self._basic_attack()
        else:
            self._move_to_player(delta_time, speed_mult)

    def _defensive_pattern(self, delta_time: float):
        """Defensive - slow approach, high defense"""
        dist = self.monster.transform.distance_to(self.player.transform)

        # Move slower but steadily
        speed_mult = 0.7

        if dist <= self.monster.combat.attack_range:
            self._basic_attack()
        else:
            self._move_to_player(delta_time, speed_mult)

    def _caster_pattern(self, delta_time: float):
        """Caster - keep distance and use abilities"""
        dist = self.monster.transform.distance_to(self.player.transform)

        # Keep safe distance inside attack range so there is a band to cast from.
        # (A fixed 250 exceeded the 200 range, so the caster never cast and kept fleeing.)
        safe_distance = self.monster.combat.attack_range * 0.6

        if dist < safe_distance:
            # Too close - back off slower than the player can walk, so it can be caught
            self._move_away_from_player(delta_time, 0.8)
        elif dist > self.monster.combat.attack_range:
            # Too far - approach slowly
            self._move_to_player(delta_time, 0.5)
        else:
            # In range - cast spell
            if self.attack_cooldown <= 0:
                self._magic_attack()

    def _boss_pattern(self, delta_time: float):
        """Boss - complex behavior mixing all patterns"""
        dist = self.monster.transform.distance_to(self.player.transform)

        # Bosses are more intelligent
        hp_percent = self.monster.health.current_health / self.monster.health.max_health

        if hp_percent < 0.3:
            # Low HP - aggressive
            self._aggressive_pattern(delta_time)
        elif hp_percent < 0.6:
            # Medium HP - balanced
            self._melee_pattern(delta_time)
        else:
            # High HP - confident
            if dist > 150:
                self._move_to_player(delta_time)
            else:
                self._basic_attack()

    def _execute_special_ability(self, delta_time: float):
        """Execute monster's special ability"""
        ability = self.monster.monster_data.special_ability

        if ability == "none":
            return

        elif ability == "kiting":
            # Already handled in ranged pattern
            pass

        elif ability == "swarm":
            # Move faster when near allies
            self._swarm_behavior(delta_time)

        elif ability == "tank":
            # Reduce incoming damage (passive)
            pass

        elif ability == "teleport":
            self._teleport_ability(delta_time)

        elif ability == "charge":
            self._charge_ability(delta_time)

        elif ability == "aoe_attack":
            self._aoe_attack_ability()

        elif ability == "shield":
            self._shield_ability()

        elif ability == "regen":
            self._regen_ability(delta_time)

        elif ability == "summon":
            # Boss ability - not implemented yet
            pass

        elif ability == "breath_attack":
            self._breath_attack_ability()

    def _swarm_behavior(self, delta_time: float):
        """Move faster when near other monsters"""
        # Check for nearby allies
        nearby = self.collision.spatial_grid.query_radius(
            self.monster.transform.x,
            self.monster.transform.y,
            100
        )

        ally_count = len([
            e for e in nearby
            if isinstance(e, Monster) and e.is_alive() and e != self.monster
        ])

        if ally_count >= 2:
            # Speed boost when swarming
            self.monster.movement.move_speed = self.monster.monster_data.move_speed * 1.2

    def _teleport_ability(self, delta_time: float):
        """Teleport behind or away from player"""
        if self.teleport_cooldown > 0:
            return

        dist = self.monster.transform.distance_to(self.player.transform)

        if dist < 80 or dist > 300:
            # Teleport to optimal range
            angle = random.uniform(0, math.pi * 2)
            target_dist = 150

            new_x = self.player.transform.x + math.cos(angle) * target_dist
            new_y = self.player.transform.y + math.sin(angle) * target_dist

            self.monster.transform.x = new_x
            self.monster.transform.y = new_y
            self.collision.update_entity(self.monster)

            self.teleport_cooldown = 5.0  # 5 second cooldown

    def _charge_ability(self, delta_time: float):
        """Charge at player for extra damage"""
        if self.charge_cooldown > 0:
            return

        dist = self.monster.transform.distance_to(self.player.transform)

        if 100 < dist < 300:
            # Charge conditions met
            dx = self.player.transform.x - self.monster.transform.x
            dy = self.player.transform.y - self.monster.transform.y
            distance = math.sqrt(dx*dx + dy*dy)

            if distance > 0:
                dx /= distance
                dy /= distance

                # Fast charge
                charge_dist = 200
                self.monster.transform.x += dx * charge_dist
                self.monster.transform.y += dy * charge_dist
                self.collision.update_entity(self.monster)

                # Deal extra damage if in range after charge
                if self.monster.transform.distance_to(self.player.transform) <= self.monster.combat.attack_range:
                    damage = self.monster.combat.base_damage * 1.5
                    actual = self.player.health.take_damage(damage)
                    self.monster.stats.record_damage(actual)

                self.charge_cooldown = 8.0  # 8 second cooldown

    def _aoe_attack_ability(self):
        """AOE attack around monster"""
        if self.ability_cooldown > 0:
            return

        # Check if player is in AOE range
        dist = self.monster.transform.distance_to(self.player.transform)

        if dist <= 150:  # AOE radius
            # Deal AOE damage
            damage = self.monster.combat.base_damage * 0.8
            actual = self.player.health.take_damage(damage)
            self.monster.stats.record_damage(actual)

            self.ability_cooldown = 6.0  # 6 second cooldown

    def _shield_ability(self):
        """Activate defensive shield"""
        if self.shield_timer <= 0:
            hp_percent = self.monster.health.current_health / self.monster.health.max_health

            if hp_percent < 0.5:
                # Activate shield at low HP
                self.shield_active = True
                self.shield_timer = 3.0  # 3 second shield
                # Increase defense temporarily
                self.monster.health.defense = self.monster.monster_data.defense * 2

    def _regen_ability(self, delta_time: float):
        """Regenerate health over time"""
        self.regen_timer += delta_time

        if self.regen_timer >= 2.0:  # Regen every 2 seconds
            regen_amount = self.monster.health.max_health * 0.02  # 2% max HP
            self.monster.health.heal(regen_amount)
            self.regen_timer = 0.0

    def _breath_attack_ability(self):
        """Cone breath attack (boss ability)"""
        if self.ability_cooldown > 0:
            return

        # Face player
        dx = self.player.transform.x - self.monster.transform.x
        dy = self.player.transform.y - self.monster.transform.y
        self.monster.transform.facing = math.atan2(dy, dx)

        # Check if player is in cone
        dist = self.monster.transform.distance_to(self.player.transform)

        if dist <= 300:  # Breath range
            angle_to_player = math.atan2(dy, dx)
            angle_diff = abs(angle_to_player - self.monster.transform.facing)

            # Normalize angle
            while angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            while angle_diff < -math.pi:
                angle_diff += 2 * math.pi

            if abs(angle_diff) <= math.pi / 4:  # 90 degree cone
                # Hit by breath
                damage = self.monster.combat.base_damage * 1.8
                actual = self.player.health.take_damage(damage)
                self.monster.stats.record_damage(actual)

        self.ability_cooldown = 10.0  # 10 second cooldown

    def _move_to_player(self, delta_time: float, speed_mult: float = 1.0):
        """Move towards player"""
        dx = self.player.transform.x - self.monster.transform.x
        dy = self.player.transform.y - self.monster.transform.y

        dist = math.sqrt(dx*dx + dy*dy)
        if dist > 0:
            dx /= dist
            dy /= dist

            move_dist = self.monster.movement.move_speed * speed_mult * delta_time
            self.monster.transform.x += dx * move_dist
            self.monster.transform.y += dy * move_dist

            self.monster.transform.facing = math.atan2(dy, dx)
            self.monster.stats.distance_traveled += move_dist

            self.collision.update_entity(self.monster)

    def _move_away_from_player(self, delta_time: float, speed_mult: float = 1.0):
        """Move away from player"""
        dx = self.monster.transform.x - self.player.transform.x
        dy = self.monster.transform.y - self.player.transform.y

        dist = math.sqrt(dx*dx + dy*dy)
        if dist > 0:
            dx /= dist
            dy /= dist

            move_dist = self.monster.movement.move_speed * speed_mult * delta_time
            self.monster.transform.x += dx * move_dist
            self.monster.transform.y += dy * move_dist

            self.monster.transform.facing = math.atan2(-dy, -dx)
            self.monster.stats.distance_traveled += move_dist

            self.collision.update_entity(self.monster)

    def _basic_attack(self):
        """Perform basic attack"""
        if self.attack_cooldown <= 0:
            damage = self.monster.combat.base_damage
            actual = self.player.health.take_damage(damage)
            self.monster.stats.record_damage(actual)

            self.attack_cooldown = 1.0 / self.monster.combat.attack_speed

    def _magic_attack(self):
        """Perform magic attack (higher damage, slower)"""
        if self.attack_cooldown <= 0:
            damage = self.monster.combat.base_damage * 1.3
            actual = self.player.health.take_damage(damage)
            self.monster.stats.record_damage(actual)

            self.attack_cooldown = 2.0  # Slower than basic attack


if __name__ == "__main__":
    print("Advanced Monster AI system created")
    print("\nAttack Patterns:")
    print("  - melee: Basic chase and attack")
    print("  - ranged: Maintain distance")
    print("  - aggressive: Fast rush")
    print("  - defensive: Slow tank")
    print("  - caster: Keep distance, magic attacks")
    print("  - boss: Complex adaptive behavior")
    print("\nSpecial Abilities:")
    print("  - swarm: Speed boost near allies")
    print("  - kiting: Maintain optimal range")
    print("  - teleport: Blink to optimal position")
    print("  - charge: Rush attack with bonus damage")
    print("  - aoe_attack: Area damage around self")
    print("  - shield: Temporary defense boost")
    print("  - regen: Heal over time")
    print("  - breath_attack: Cone attack (boss)")
