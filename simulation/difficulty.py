"""
Difficulty System - Adjust game difficulty with scaling parameters
"""

from dataclasses import dataclass
from typing import Dict


@dataclass
class DifficultySettings:
    """Difficulty configuration"""
    name: str
    description: str

    # Wave scaling
    monster_count_multiplier: float  # Multiply monster counts
    monster_hp_multiplier: float  # Multiply monster HP
    monster_damage_multiplier: float  # Multiply monster damage
    monster_speed_multiplier: float  # Multiply monster speed

    # Player scaling
    player_damage_multiplier: float  # Multiply player damage
    skill_cooldown_multiplier: float  # Multiply skill cooldowns (higher = longer)
    mana_regen_multiplier: float  # Multiply mana regen

    # Rewards
    exp_multiplier: float
    gold_multiplier: float


# Predefined difficulty levels
DIFFICULTIES: Dict[str, DifficultySettings] = {
    "easy": DifficultySettings(
        name="Easy",
        description="Relaxed experience, good for learning",
        monster_count_multiplier=0.7,
        monster_hp_multiplier=0.8,
        monster_damage_multiplier=0.7,
        monster_speed_multiplier=0.9,
        player_damage_multiplier=1.3,
        skill_cooldown_multiplier=0.8,
        mana_regen_multiplier=1.5,
        exp_multiplier=0.7,
        gold_multiplier=0.8
    ),

    "normal": DifficultySettings(
        name="Normal",
        description="Balanced difficulty for standard play",
        monster_count_multiplier=1.0,
        monster_hp_multiplier=1.0,
        monster_damage_multiplier=1.0,
        monster_speed_multiplier=1.0,
        player_damage_multiplier=1.0,
        skill_cooldown_multiplier=1.0,
        mana_regen_multiplier=1.0,
        exp_multiplier=1.0,
        gold_multiplier=1.0
    ),

    "hard": DifficultySettings(
        name="Hard",
        description="Challenging experience for skilled players",
        monster_count_multiplier=1.3,
        monster_hp_multiplier=1.2,
        monster_damage_multiplier=1.3,
        monster_speed_multiplier=1.1,
        player_damage_multiplier=0.9,
        skill_cooldown_multiplier=1.2,
        mana_regen_multiplier=0.8,
        exp_multiplier=1.5,
        gold_multiplier=1.3
    ),

    "extreme": DifficultySettings(
        name="Extreme",
        description="Brutal difficulty for masochists",
        monster_count_multiplier=1.5,
        monster_hp_multiplier=1.5,
        monster_damage_multiplier=1.5,
        monster_speed_multiplier=1.2,
        player_damage_multiplier=0.8,
        skill_cooldown_multiplier=1.5,
        mana_regen_multiplier=0.6,
        exp_multiplier=2.0,
        gold_multiplier=1.5
    )
}


def get_difficulty(difficulty_name: str) -> DifficultySettings:
    """
    Get difficulty settings by name

    Args:
        difficulty_name: Name of difficulty (easy, normal, hard, extreme)

    Returns:
        DifficultySettings for that difficulty

    Raises:
        ValueError if difficulty doesn't exist
    """
    difficulty_name = difficulty_name.lower()

    if difficulty_name not in DIFFICULTIES:
        raise ValueError(f"Unknown difficulty: {difficulty_name}. "
                        f"Available: {', '.join(DIFFICULTIES.keys())}")

    return DIFFICULTIES[difficulty_name]


def list_difficulties() -> list:
    """Get list of available difficulties"""
    return list(DIFFICULTIES.keys())


def apply_difficulty_to_monster(monster, difficulty: DifficultySettings):
    """
    Apply difficulty scaling to a monster

    Args:
        monster: Monster entity to scale
        difficulty: Difficulty settings
    """
    # Scale stats
    monster.health.max_health *= difficulty.monster_hp_multiplier
    monster.health.current_health = monster.health.max_health

    monster.combat.base_damage *= difficulty.monster_damage_multiplier
    monster.movement.move_speed *= difficulty.monster_speed_multiplier

    # Update original data too
    monster.monster_data.max_health *= difficulty.monster_hp_multiplier
    monster.monster_data.attack_damage *= difficulty.monster_damage_multiplier
    monster.monster_data.move_speed *= difficulty.monster_speed_multiplier


def apply_difficulty_to_player(player, difficulty: DifficultySettings):
    """
    Apply difficulty scaling to player

    Args:
        player: Player entity to scale
        difficulty: Difficulty settings
    """
    # Scale combat
    player.combat.base_damage *= difficulty.player_damage_multiplier

    # Scale mana regen
    player.mana.regen_per_second *= difficulty.mana_regen_multiplier

    # Scale skill cooldowns
    for skill_slot in player.skills.skill_slots:
        skill_slot.cooldown *= difficulty.skill_cooldown_multiplier

    # Update character data
    player.char_data.attack_damage *= difficulty.player_damage_multiplier
    player.char_data.mana_regen *= difficulty.mana_regen_multiplier


if __name__ == "__main__":
    print("="*60)
    print("DIFFICULTY SYSTEM")
    print("="*60)

    for diff_name in list_difficulties():
        diff = get_difficulty(diff_name)

        print(f"\n{diff.name.upper()}")
        print(f"  {diff.description}")
        print(f"  Monster Count: x{diff.monster_count_multiplier}")
        print(f"  Monster HP: x{diff.monster_hp_multiplier}")
        print(f"  Monster Damage: x{diff.monster_damage_multiplier}")
        print(f"  Player Damage: x{diff.player_damage_multiplier}")
        print(f"  Skill Cooldown: x{diff.skill_cooldown_multiplier}")
        print(f"  Mana Regen: x{diff.mana_regen_multiplier}")
        print(f"  Rewards: x{diff.exp_multiplier} EXP, x{diff.gold_multiplier} Gold")
