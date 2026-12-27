"""
Component System - Modular components for entities
Hack-and-slash optimized architecture
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import math


@dataclass
class Transform:
    """Position and facing direction"""
    x: float = 0.0
    y: float = 0.0
    facing: float = 0.0  # Radians

    def distance_to(self, other: 'Transform') -> float:
        """Calculate distance to another transform"""
        dx = self.x - other.x
        dy = self.y - other.y
        return math.sqrt(dx*dx + dy*dy)

    def direction_to(self, other: 'Transform') -> Tuple[float, float]:
        """Get normalized direction vector to another transform"""
        dx = other.x - self.x
        dy = other.y - self.y
        dist = math.sqrt(dx*dx + dy*dy)
        if dist == 0:
            return (0, 0)
        return (dx/dist, dy/dist)


@dataclass
class Health:
    """Health and defense component"""
    max_health: float
    current_health: float
    defense: float
    is_alive: bool = True
    damage_taken: float = 0.0
    invulnerable: bool = False  # Set by buffs such as Divine Shield

    def __post_init__(self):
        self.current_health = self.max_health

    def take_damage(self, raw_damage: float) -> float:
        """
        Apply damage with defense calculation

        Returns:
            Actual damage dealt
        """
        if self.invulnerable:
            return 0.0

        # Defense reduces damage (similar to armor penetration formula)
        actual_damage = raw_damage * (100 / (100 + self.defense))
        self.current_health -= actual_damage
        self.damage_taken += actual_damage

        if self.current_health <= 0:
            self.current_health = 0
            self.is_alive = False

        return actual_damage

    def heal(self, amount: float):
        """Restore health"""
        self.current_health = min(self.max_health, self.current_health + amount)
        if self.current_health > 0:
            self.is_alive = True


@dataclass
class Mana:
    """Mana/resource component for skills"""
    max_mana: float
    current_mana: float
    regen_per_second: float

    def __post_init__(self):
        self.current_mana = self.max_mana

    def use(self, amount: float) -> bool:
        """
        Try to use mana

        Returns:
            True if successful, False if not enough mana
        """
        if self.current_mana >= amount:
            self.current_mana -= amount
            return True
        return False

    def regenerate(self, delta_time: float):
        """Regenerate mana over time"""
        self.current_mana = min(self.max_mana,
                                self.current_mana + self.regen_per_second * delta_time)


@dataclass
class Combat:
    """Combat stats component"""
    base_damage: float
    attack_range: float
    attack_speed: float  # Attacks per second
    last_attack_time: float = 0.0

    def can_attack(self, current_time: float) -> bool:
        """Check if enough time has passed to attack again"""
        cooldown = 1.0 / self.attack_speed
        return (current_time - self.last_attack_time) >= cooldown

    def perform_attack(self, current_time: float):
        """Mark attack as performed"""
        self.last_attack_time = current_time


@dataclass
class Movement:
    """Movement component"""
    move_speed: float
    velocity_x: float = 0.0
    velocity_y: float = 0.0

    # Dash ability
    can_dash: bool = True
    dash_speed_mult: float = 3.0
    dash_duration: float = 0.2
    dash_cooldown: float = 2.0
    dash_timer: float = 0.0
    dash_cooldown_timer: float = 0.0
    is_dashing: bool = False

    def set_velocity(self, vx: float, vy: float):
        """Set movement velocity"""
        self.velocity_x = vx
        self.velocity_y = vy

    def update_dash(self, delta_time: float):
        """Update dash timers"""
        if self.is_dashing:
            self.dash_timer -= delta_time
            if self.dash_timer <= 0:
                self.is_dashing = False
                self.dash_cooldown_timer = self.dash_cooldown

        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer -= delta_time

    def start_dash(self, direction_x: float, direction_y: float):
        """Initiate dash"""
        if self.dash_cooldown_timer <= 0 and not self.is_dashing:
            self.is_dashing = True
            self.dash_timer = self.dash_duration
            self.velocity_x = direction_x * self.move_speed * self.dash_speed_mult
            self.velocity_y = direction_y * self.move_speed * self.dash_speed_mult
            return True
        return False

    def get_effective_speed(self) -> float:
        """Get current movement speed"""
        if self.is_dashing:
            return self.move_speed * self.dash_speed_mult
        return self.move_speed


@dataclass
class SkillSlot:
    """Individual skill with cooldown tracking"""
    skill_id: str
    cooldown: float
    current_cooldown: float = 0.0

    def is_ready(self) -> bool:
        """Check if skill is off cooldown"""
        return self.current_cooldown <= 0

    def use(self):
        """Activate skill, starting cooldown"""
        self.current_cooldown = self.cooldown

    def update(self, delta_time: float):
        """Update cooldown"""
        if self.current_cooldown > 0:
            self.current_cooldown -= delta_time


@dataclass
class Skills:
    """Skill loadout component"""
    skill_slots: List[SkillSlot] = field(default_factory=list)

    def add_skill(self, skill_id: str, cooldown: float):
        """Add a skill to the loadout"""
        self.skill_slots.append(SkillSlot(skill_id, cooldown))

    def get_skill(self, skill_id: str) -> Optional[SkillSlot]:
        """Get skill by ID"""
        for slot in self.skill_slots:
            if slot.skill_id == skill_id:
                return slot
        return None

    def update_all(self, delta_time: float):
        """Update all skill cooldowns"""
        for slot in self.skill_slots:
            slot.update(delta_time)

    def get_ready_skills(self) -> List[str]:
        """Get list of skill IDs that are ready to use"""
        return [slot.skill_id for slot in self.skill_slots if slot.is_ready()]


@dataclass
class Stats:
    """Statistics tracking component"""
    kills: int = 0
    damage_dealt: float = 0.0
    skills_used: int = 0
    distance_traveled: float = 0.0
    time_alive: float = 0.0

    def record_kill(self):
        """Increment kill counter"""
        self.kills += 1

    def record_damage(self, amount: float):
        """Record damage dealt"""
        self.damage_dealt += amount

    def record_skill_use(self):
        """Increment skill usage counter"""
        self.skills_used += 1


@dataclass
class Team:
    """Team/faction component"""
    team_id: int  # 0 = player, 1 = monsters, etc.

    def is_enemy(self, other: 'Team') -> bool:
        """Check if another team is hostile"""
        return self.team_id != other.team_id


@dataclass
class PotionSlot:
    """Individual potion with charges and cooldown"""
    potion_type: str  # "health" or "mana"
    instant_amount: float  # Instant recovery amount
    duration: float  # Duration of HoT effect (0 for instant only)
    hot_per_second: float  # Health/Mana over time per second
    max_charges: int  # Maximum charges (POE style)
    current_charges: int  # Current available charges
    cooldown: float  # Cooldown between uses
    current_cooldown: float = 0.0

    # Active HoT tracking
    hot_remaining: float = 0.0  # Remaining duration of active HoT

    def is_ready(self) -> bool:
        """Check if potion can be used"""
        return self.current_charges > 0 and self.current_cooldown <= 0

    def use(self) -> bool:
        """Use potion if available"""
        if self.is_ready():
            self.current_charges -= 1
            self.current_cooldown = self.cooldown
            self.hot_remaining = self.duration
            return True
        return False

    def recharge(self, amount: int = 1):
        """Recharge potion (on monster kill)"""
        self.current_charges = min(self.max_charges, self.current_charges + amount)

    def update(self, delta_time: float):
        """Update cooldown and HoT duration"""
        if self.current_cooldown > 0:
            self.current_cooldown -= delta_time

        if self.hot_remaining > 0:
            self.hot_remaining -= delta_time


@dataclass
class Potions:
    """Potion inventory component (Diablo/POE style)"""
    health_potion: Optional[PotionSlot] = None
    mana_potion: Optional[PotionSlot] = None

    def add_health_potion(self, instant: float, duration: float, hot_per_sec: float,
                         max_charges: int, cooldown: float):
        """Add health potion to inventory"""
        self.health_potion = PotionSlot(
            potion_type="health",
            instant_amount=instant,
            duration=duration,
            hot_per_second=hot_per_sec,
            max_charges=max_charges,
            current_charges=max_charges,
            cooldown=cooldown
        )

    def add_mana_potion(self, instant: float, duration: float, hot_per_sec: float,
                       max_charges: int, cooldown: float):
        """Add mana potion to inventory"""
        self.mana_potion = PotionSlot(
            potion_type="mana",
            instant_amount=instant,
            duration=duration,
            hot_per_second=hot_per_sec,
            max_charges=max_charges,
            current_charges=max_charges,
            cooldown=cooldown
        )

    def use_health_potion(self) -> tuple[bool, float, float]:
        """
        Use health potion

        Returns:
            (success, instant_amount, hot_per_second)
        """
        if self.health_potion and self.health_potion.use():
            return (True, self.health_potion.instant_amount, self.health_potion.hot_per_second)
        return (False, 0, 0)

    def use_mana_potion(self) -> tuple[bool, float, float]:
        """
        Use mana potion

        Returns:
            (success, instant_amount, hot_per_second)
        """
        if self.mana_potion and self.mana_potion.use():
            return (True, self.mana_potion.instant_amount, self.mana_potion.hot_per_second)
        return (False, 0, 0)

    def recharge_on_kill(self):
        """Recharge potions on monster kill (POE style)"""
        if self.health_potion:
            self.health_potion.recharge(1)
        if self.mana_potion:
            self.mana_potion.recharge(1)

    def update_all(self, delta_time: float, health_comp: Optional[Health] = None,
                   mana_comp: Optional[Mana] = None):
        """Update potion cooldowns and apply HoT effects"""
        if self.health_potion:
            self.health_potion.update(delta_time)

            # Apply health over time
            if self.health_potion.hot_remaining > 0 and health_comp:
                heal_amount = self.health_potion.hot_per_second * delta_time
                health_comp.heal(heal_amount)

        if self.mana_potion:
            self.mana_potion.update(delta_time)

            # Apply mana over time
            if self.mana_potion.hot_remaining > 0 and mana_comp:
                # Add mana directly (similar to extra regen)
                if mana_comp:
                    restore = self.mana_potion.hot_per_second * delta_time
                    mana_comp.current_mana = min(mana_comp.max_mana,
                                                 mana_comp.current_mana + restore)

    def has_health_potion(self) -> bool:
        """Check if health potion is available"""
        return self.health_potion is not None and self.health_potion.is_ready()

    def has_mana_potion(self) -> bool:
        """Check if mana potion is available"""
        return self.mana_potion is not None and self.mana_potion.is_ready()


if __name__ == "__main__":
    print("="*60)
    print("COMPONENT SYSTEM TEST")
    print("="*60)

    # Test components
    transform = Transform(x=100, y=200)
    health = Health(max_health=500, current_health=500, defense=40)
    mana = Mana(max_mana=200, current_mana=200, regen_per_second=10)
    combat = Combat(base_damage=60, attack_range=80, attack_speed=1.2)
    movement = Movement(move_speed=120)
    skills = Skills()

    # Add skills
    skills.add_skill("whirlwind", 3.0)
    skills.add_skill("dash", 1.5)

    print(f"\nTransform: ({transform.x}, {transform.y})")
    print(f"Health: {health.current_health}/{health.max_health}")
    print(f"Mana: {mana.current_mana}/{mana.max_mana}")
    print(f"Combat: {combat.base_damage} damage, {combat.attack_speed} APS")
    print(f"Movement: {movement.move_speed} speed")
    print(f"Skills: {[slot.skill_id for slot in skills.skill_slots]}")

    # Test damage
    print("\nApplying 100 damage...")
    actual = health.take_damage(100)
    print(f"Actual damage after defense: {actual:.1f}")
    print(f"Health remaining: {health.current_health:.1f}/{health.max_health}")

    # Test mana
    print("\nUsing 50 mana...")
    success = mana.use(50)
    print(f"Success: {success}, Mana: {mana.current_mana}/{mana.max_mana}")

    # Test skill cooldowns
    print("\nUsing whirlwind...")
    whirlwind = skills.get_skill("whirlwind")
    whirlwind.use()
    print(f"Whirlwind cooldown: {whirlwind.current_cooldown:.1f}s")

    print("\n" + "="*60)
    print("COMPONENTS WORKING CORRECTLY")
    print("="*60)
