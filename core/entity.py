"""
Entity System - Base entities for hack-and-slash combat
Uses component-based architecture for flexibility
"""

import math
from dataclasses import replace
from typing import Callable, Dict, Optional, List
from .components import (
    Transform, Health, Mana, Combat, Movement,
    Skills, Stats, Team, Potions
)
from simulation.data_loader import CharacterStats, MonsterStats, get_data_loader


class Entity:
    """Base entity class with core components"""

    def __init__(self, entity_id: str, name: str):
        self.entity_id = entity_id
        self.name = name

        # Core components (all entities have these)
        self.transform = Transform()
        self.health = Health(max_health=100, current_health=100, defense=0)
        self.combat = Combat(base_damage=10, attack_range=60, attack_speed=1.0)
        self.team = Team(team_id=0)
        self.stats = Stats()

        # Optional components (subclasses add as needed)
        self.mana: Optional[Mana] = None
        self.movement: Optional[Movement] = None

        # Timed status effects: name -> [remaining_seconds, on_expire]
        self.status: Dict[str, list] = {}
        self.skills: Optional[Skills] = None
        self.potions: Optional[Potions] = None

    def is_alive(self) -> bool:
        """Check if entity is alive"""
        return self.health.is_alive

    def apply_status(self, name: str, duration: float,
                     on_apply: Optional[Callable[[], None]] = None,
                     on_expire: Optional[Callable[[], None]] = None):
        """
        Apply a timed status effect. Re-applying an active effect only
        refreshes its duration, so stat changes never stack.
        """
        if name in self.status:
            self.status[name][0] = max(self.status[name][0], duration)
            return
        if on_apply:
            on_apply()
        self.status[name] = [duration, on_expire]

    def has_status(self, name: str) -> bool:
        return name in self.status

    def update_status(self, delta_time: float):
        """Tick status effects and undo the ones that ran out"""
        for name in list(self.status):
            entry = self.status[name]
            entry[0] -= delta_time
            if entry[0] <= 0:
                del self.status[name]
                if entry[1]:
                    entry[1]()

    def update(self, delta_time: float):
        """Update entity components"""
        self.update_status(delta_time)

        # Update mana regen
        if self.mana:
            self.mana.regenerate(delta_time)

        # Update skill cooldowns
        if self.skills:
            self.skills.update_all(delta_time)

        # Update movement
        if self.movement:
            self.movement.update_dash(delta_time)

        # Update potions (cooldowns and HoT effects)
        if self.potions:
            self.potions.update_all(delta_time, self.health, self.mana)

        # Update stats
        self.stats.time_alive += delta_time


class Player(Entity):
    """Player character with full combat capabilities"""

    def __init__(self, character_id: str):
        """
        Initialize player from character data

        Args:
            character_id: ID from character_stats.csv
        """
        loader = get_data_loader()
        char_data = loader.get_character(character_id)

        if not char_data:
            raise ValueError(f"Character {character_id} not found in data")

        super().__init__(character_id, char_data.character_name)

        # Store character data
        # Own copy: the loader shares one object per character, and difficulty
        # scaling modifies it
        self.char_data = replace(char_data)
        self.class_type = char_data.class_type

        # Initialize components from character data
        self.health = Health(
            max_health=char_data.max_health,
            current_health=char_data.max_health,
            defense=char_data.defense
        )

        self.mana = Mana(
            max_mana=char_data.max_mana,
            current_mana=char_data.max_mana,
            regen_per_second=char_data.mana_regen
        )

        self.combat = Combat(
            base_damage=char_data.attack_damage,
            attack_range=char_data.attack_range,
            attack_speed=char_data.attack_speed
        )

        self.movement = Movement(
            move_speed=char_data.move_speed
        )

        self.skills = Skills()

        # Initialize potions (Diablo/POE style)
        self.potions = Potions()
        # Default health potion: 30% instant + 10% over 5 seconds, 5 charges, 3s cooldown
        instant_heal = self.health.max_health * 0.3
        hot_heal = self.health.max_health * 0.02  # 2% per second for 5 seconds = 10% total
        self.potions.add_health_potion(
            instant=instant_heal,
            duration=5.0,
            hot_per_sec=hot_heal,
            max_charges=5,
            cooldown=3.0
        )
        # Default mana potion: 40% instant + 15% over 4 seconds, 5 charges, 2s cooldown
        instant_mana = self.mana.max_mana * 0.4
        hot_mana = self.mana.max_mana * 0.0375  # 3.75% per second for 4 seconds = 15% total
        self.potions.add_mana_potion(
            instant=instant_mana,
            duration=4.0,
            hot_per_sec=hot_mana,
            max_charges=5,
            cooldown=2.0
        )

        # Team 0 = player
        self.team = Team(team_id=0)

        # Summoned allies (Raise Dead)
        self.minions: List['Minion'] = []

    def add_skill(self, skill_id: str):
        """
        Add a skill to player's loadout

        Args:
            skill_id: ID from skills.csv
        """
        loader = get_data_loader()
        skill_data = loader.get_skill(skill_id)

        if skill_data:
            # Check if skill is compatible with character class
            if skill_data.class_type != "Any" and skill_data.class_type != self.class_type:
                print(f"Warning: Skill {skill_id} ({skill_data.class_type}) is not compatible with {self.class_type} class")
                return

            self.skills.add_skill(skill_id, skill_data.cooldown)
        else:
            print(f"Warning: Skill {skill_id} not found")

    def can_use_skill(self, skill_id: str) -> bool:
        """Check if skill can be used (off cooldown and enough mana)"""
        skill_slot = self.skills.get_skill(skill_id)
        if not skill_slot or not skill_slot.is_ready():
            return False

        # Check mana cost
        loader = get_data_loader()
        skill_data = loader.get_skill(skill_id)
        if skill_data and self.mana:
            return self.mana.current_mana >= skill_data.mana_cost

        return False

    def use_skill(self, skill_id: str) -> bool:
        """
        Use a skill (consumes mana, starts cooldown)

        Returns:
            True if skill was used successfully
        """
        if not self.can_use_skill(skill_id):
            return False

        # Get skill data
        loader = get_data_loader()
        skill_data = loader.get_skill(skill_id)

        if not skill_data:
            return False

        # Consume mana
        if self.mana.use(skill_data.mana_cost):
            # Start cooldown
            skill_slot = self.skills.get_skill(skill_id)
            skill_slot.use()

            # Track usage
            self.stats.record_skill_use()

            return True

        return False

    def use_health_potion(self) -> bool:
        """
        Use health potion

        Returns:
            True if potion was used successfully
        """
        if not self.potions:
            return False

        success, instant, hot_per_sec = self.potions.use_health_potion()

        if success:
            # Apply instant heal
            self.health.heal(instant)
            return True

        return False

    def use_mana_potion(self) -> bool:
        """
        Use mana potion

        Returns:
            True if potion was used successfully
        """
        if not self.potions:
            return False

        success, instant, hot_per_sec = self.potions.use_mana_potion()

        if success:
            # Apply instant mana restore
            if self.mana:
                self.mana.current_mana = min(self.mana.max_mana,
                                            self.mana.current_mana + instant)
            return True

        return False

    def summon_minions(self, count: int, max_minions: int = 4):
        """Raise skeleton minions around the player (oldest replaced past the cap)"""
        for i in range(count):
            angle = self.transform.facing + (i - (count - 1) / 2) * 1.2
            minion = Minion(self,
                            self.transform.x + math.cos(angle) * 40,
                            self.transform.y + math.sin(angle) * 40)
            self.minions.append(minion)
        while len(self.minions) > max_minions:
            self.minions.pop(0)

    def update_minions(self, delta_time: float, collision) -> list:
        """Update minions; returns the attacks made this step for visuals"""
        attacks = []
        for minion in self.minions:
            hit = minion.update_ai(delta_time, collision)
            if hit:
                attacks.append(hit)
        self.minions = [m for m in self.minions if m.lifetime > 0]
        return attacks

    def on_monster_kill(self):
        """Called when player kills a monster - recharge potions (POE style)"""
        if self.potions:
            self.potions.recharge_on_kill()
        self.stats.record_kill()


class Minion(Entity):
    """
    Summoned skeleton that fights for its owner.

    Monsters only target the player, so minions are not attacked; they
    expire after a fixed lifetime instead. Damage scales with the owner's
    attack, and their kills count as the owner's (potion recharge included).
    """

    LIFETIME = 12.0
    DAMAGE_RATIO = 0.6
    ATTACK_RANGE = 60.0
    ATTACK_SPEED = 1.0
    MOVE_SPEED = 130.0

    def __init__(self, owner: 'Player', x: float, y: float):
        super().__init__("skeleton_minion", "Skeleton Minion")
        self.owner = owner
        self.transform.x = x
        self.transform.y = y
        self.team = Team(team_id=owner.team.team_id)
        self.combat = Combat(base_damage=owner.combat.base_damage * self.DAMAGE_RATIO,
                             attack_range=self.ATTACK_RANGE,
                             attack_speed=self.ATTACK_SPEED)
        self.lifetime = self.LIFETIME
        self.attack_timer = 0.0

    def update_ai(self, delta_time: float, collision) -> Optional[tuple]:
        """Chase the nearest monster and hit it. Returns (x, y) of a hit, if any"""
        self.lifetime -= delta_time
        self.attack_timer -= delta_time
        if self.lifetime <= 0:
            return None

        target = collision.find_nearest_enemy(self, 600)
        if not target:
            # Nothing to fight: stay near the owner
            dx = self.owner.transform.x - self.transform.x
            dy = self.owner.transform.y - self.transform.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 80:
                step = min(self.MOVE_SPEED * delta_time, dist - 80)
                self.transform.x += dx / dist * step
                self.transform.y += dy / dist * step
            return None

        dx = target.transform.x - self.transform.x
        dy = target.transform.y - self.transform.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist > self.ATTACK_RANGE:
            step = min(self.MOVE_SPEED * delta_time, dist - self.ATTACK_RANGE * 0.8)
            self.transform.x += dx / dist * step
            self.transform.y += dy / dist * step
            self.transform.facing = math.atan2(dy, dx)
            return None

        if self.attack_timer > 0:
            return None
        self.attack_timer = 1.0 / self.ATTACK_SPEED
        actual = target.health.take_damage(self.combat.base_damage)
        self.owner.stats.record_damage(actual)
        if not target.is_alive():
            self.owner.on_monster_kill()
        return (target.transform.x, target.transform.y)


class Monster(Entity):
    """Monster entity with simplified AI"""

    def __init__(self, monster_id: str, spawn_x: float = 0, spawn_y: float = 0):
        """
        Initialize monster from monster data

        Args:
            monster_id: ID from monsters.csv
            spawn_x: Spawn position X
            spawn_y: Spawn position Y
        """
        loader = get_data_loader()
        monster_data = loader.get_monster(monster_id)

        if not monster_data:
            raise ValueError(f"Monster {monster_id} not found in data")

        super().__init__(monster_id, monster_data.monster_name)

        # Store monster data
        # Own copy: the loader shares one object per monster type, so scaling
        # the shared one would compound with every spawn
        self.monster_data = replace(monster_data)
        self.tier = monster_data.tier
        self.exp_value = monster_data.exp_value
        self.gold_drop = monster_data.gold_drop

        # Set spawn position
        self.transform.x = spawn_x
        self.transform.y = spawn_y

        # Initialize components from monster data
        self.health = Health(
            max_health=monster_data.max_health,
            current_health=monster_data.max_health,
            defense=monster_data.defense
        )

        self.combat = Combat(
            base_damage=monster_data.attack_damage,
            attack_range=monster_data.attack_range,
            attack_speed=1.0  # Standard attack speed
        )

        self.movement = Movement(
            move_speed=monster_data.move_speed,
            can_dash=False  # Monsters don't dash
        )

        # Team 1 = monsters
        self.team = Team(team_id=1)

    def move_towards(self, target_x: float, target_y: float, delta_time: float):
        """
        Move towards target position

        Args:
            target_x: Target X position
            target_y: Target Y position
            delta_time: Time step
        """
        # Calculate direction
        dx = target_x - self.transform.x
        dy = target_y - self.transform.y

        # Normalize
        import math
        dist = math.sqrt(dx*dx + dy*dy)
        if dist > 0:
            dx /= dist
            dy /= dist

        # Move
        move_dist = self.movement.move_speed * delta_time
        self.transform.x += dx * move_dist
        self.transform.y += dy * move_dist

        # Update facing
        self.transform.facing = math.atan2(dy, dx)

        # Track distance
        self.stats.distance_traveled += move_dist


class EntityFactory:
    """Factory for creating entities"""

    @staticmethod
    def create_player(character_id: str, skill_ids: List[str]) -> Player:
        """
        Create a player with skills

        Args:
            character_id: Character ID from character_stats.csv
            skill_ids: List of skill IDs to add to loadout

        Returns:
            Configured Player entity
        """
        player = Player(character_id)

        # Add skills to loadout
        for skill_id in skill_ids:
            player.add_skill(skill_id)

        return player

    @staticmethod
    def create_monster(monster_id: str, spawn_x: float = 0, spawn_y: float = 0) -> Monster:
        """
        Create a monster at position

        Args:
            monster_id: Monster ID from monsters.csv
            spawn_x: Spawn X position
            spawn_y: Spawn Y position

        Returns:
            Monster entity
        """
        return Monster(monster_id, spawn_x, spawn_y)

    @staticmethod
    def create_wave_monsters(monster_types: List[str],
                           monster_counts: List[int],
                           spawn_pattern: str,
                           center_x: float = 0,
                           center_y: float = 0,
                           spawn_radius: float = 400) -> List[Monster]:
        """
        Create a wave of monsters with spawn pattern

        Args:
            monster_types: List of monster IDs
            monster_counts: Count for each monster type
            spawn_pattern: "circle", "line", "random"
            center_x: Center of spawn area
            center_y: Center of spawn area
            spawn_radius: Radius of spawn area

        Returns:
            List of spawned monsters
        """
        import math
        import random

        monsters = []

        # Calculate total monsters
        total = sum(monster_counts)

        if spawn_pattern == "circle":
            # Spawn in circle formation
            angle_step = (2 * math.pi) / total
            current_angle = 0

            for monster_type, count in zip(monster_types, monster_counts):
                for _ in range(count):
                    x = center_x + math.cos(current_angle) * spawn_radius
                    y = center_y + math.sin(current_angle) * spawn_radius

                    monster = EntityFactory.create_monster(monster_type, x, y)
                    monsters.append(monster)

                    current_angle += angle_step

        elif spawn_pattern == "line":
            # Spawn in line formation
            line_spacing = spawn_radius * 2 / max(total - 1, 1)
            current_pos = -spawn_radius

            for monster_type, count in zip(monster_types, monster_counts):
                for _ in range(count):
                    x = center_x + current_pos
                    y = center_y

                    monster = EntityFactory.create_monster(monster_type, x, y)
                    monsters.append(monster)

                    current_pos += line_spacing

        elif spawn_pattern == "random":
            # Spawn randomly in area
            for monster_type, count in zip(monster_types, monster_counts):
                for _ in range(count):
                    # Random position within radius
                    angle = random.uniform(0, 2 * math.pi)
                    distance = random.uniform(spawn_radius * 0.5, spawn_radius)

                    x = center_x + math.cos(angle) * distance
                    y = center_y + math.sin(angle) * distance

                    monster = EntityFactory.create_monster(monster_type, x, y)
                    monsters.append(monster)

        return monsters


if __name__ == "__main__":
    print("="*60)
    print("ENTITY SYSTEM TEST")
    print("="*60)

    # Test player creation
    print("\nCreating Barbarian player...")
    player = EntityFactory.create_player(
        character_id="barbarian",
        skill_ids=["whirlwind", "leap_slam", "berserk"]
    )

    print(f"Player: {player.name} ({player.class_type})")
    print(f"  HP: {player.health.max_health}")
    print(f"  Mana: {player.mana.max_mana}")
    print(f"  Damage: {player.combat.base_damage}")
    print(f"  Speed: {player.movement.move_speed}")
    print(f"  Skills: {[s.skill_id for s in player.skills.skill_slots]}")

    # Test monster creation
    print("\nCreating monsters...")
    goblins = EntityFactory.create_wave_monsters(
        monster_types=["goblin_warrior", "goblin_archer"],
        monster_counts=[3, 2],
        spawn_pattern="circle",
        spawn_radius=300
    )

    print(f"\nSpawned {len(goblins)} monsters:")
    for monster in goblins:
        print(f"  {monster.name}: HP={monster.health.max_health}, "
              f"Pos=({monster.transform.x:.0f}, {monster.transform.y:.0f})")

    # Test skill usage
    print("\nTesting skill usage...")
    print(f"Mana before: {player.mana.current_mana}/{player.mana.max_mana}")

    if player.use_skill("whirlwind"):
        print("Used Whirlwind!")
        print(f"Mana after: {player.mana.current_mana}/{player.mana.max_mana}")

        whirlwind = player.skills.get_skill("whirlwind")
        print(f"Whirlwind on cooldown: {whirlwind.current_cooldown:.1f}s")

    # Test update
    print("\nUpdating entities (1 second)...")
    player.update(1.0)
    print(f"Mana after regen: {player.mana.current_mana:.1f}/{player.mana.max_mana}")
    print(f"Whirlwind cooldown: {whirlwind.current_cooldown:.1f}s")

    print("\n" + "="*60)
    print("ENTITY SYSTEM WORKING CORRECTLY")
    print("="*60)
