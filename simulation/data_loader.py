"""
Data Loader - Load game data from CSV files
"""

import csv
import os
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class CharacterStats:
    """Character statistics"""
    character_id: str
    character_name: str
    class_type: str
    max_health: float
    max_mana: float
    attack_damage: float
    defense: float
    move_speed: float
    attack_range: float
    attack_speed: float
    mana_regen: float


@dataclass
class SkillData:
    """Skill information"""
    skill_id: str
    skill_name: str
    skill_type: str  # AOE, Cone, Single, Movement, Ultimate, etc.
    damage_mult: float
    area_radius: float
    mana_cost: float
    cooldown: float
    effect: str
    description: str
    class_type: str = "Any"  # Melee, Ranged, Agile, Tank, Summoner, or Any


@dataclass
class MonsterStats:
    """Monster statistics"""
    monster_id: str
    monster_name: str
    tier: str  # Trash, Elite, Boss
    max_health: float
    attack_damage: float
    defense: float
    move_speed: float
    attack_range: float
    attack_pattern: str  # melee, ranged, aggressive, defensive, caster, boss
    special_ability: str  # none, kiting, swarm, tank, teleport, charge, aoe_attack, shield, regen, summon, breath_attack
    exp_value: int
    gold_drop: int


@dataclass
class WaveData:
    """Wave configuration"""
    wave_id: str
    wave_number: int
    spawn_pattern: str  # circle, random, line
    monster_types: List[str]
    monster_counts: List[int]
    elite_types: List[str]
    elite_counts: List[int]
    boss_type: Optional[str]


@dataclass
class ItemData:
    """Item information"""
    item_id: str
    item_name: str
    item_type: str
    slot: str
    attack_bonus: float
    defense_bonus: float
    mana_bonus: float
    special_effect: str
    description: str


class GameDataLoader:
    """Loads and manages all game data from CSV files"""

    def __init__(self, data_dir: str = "data"):
        """
        Initialize data loader

        Args:
            data_dir: Directory containing CSV files
        """
        self.data_dir = data_dir
        self.characters: Dict[str, CharacterStats] = {}
        self.skills: Dict[str, SkillData] = {}
        self.monsters: Dict[str, MonsterStats] = {}
        self.waves: Dict[str, WaveData] = {}
        self.items: Dict[str, ItemData] = {}

        # Load all data
        self.load_all()

    def load_all(self):
        """Load all CSV data files"""
        self.load_characters()
        self.load_skills()
        self.load_monsters()
        self.load_waves()
        self.load_items()

    def load_characters(self):
        """Load character stats from CSV"""
        filepath = os.path.join(self.data_dir, "character_stats.csv")

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                char = CharacterStats(
                    character_id=row['character_id'],
                    character_name=row['character_name'],
                    class_type=row['class_type'],
                    max_health=float(row['max_health']),
                    max_mana=float(row['max_mana']),
                    attack_damage=float(row['attack_damage']),
                    defense=float(row['defense']),
                    move_speed=float(row['move_speed']),
                    attack_range=float(row['attack_range']),
                    attack_speed=float(row['attack_speed']),
                    mana_regen=float(row['mana_regen'])
                )
                self.characters[char.character_id] = char

        print(f"Loaded {len(self.characters)} characters")

    def load_skills(self):
        """Load skill data from CSV"""
        filepath = os.path.join(self.data_dir, "skills.csv")

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                skill = SkillData(
                    skill_id=row['skill_id'],
                    skill_name=row['skill_name'],
                    skill_type=row['skill_type'],
                    damage_mult=float(row['damage_mult']),
                    area_radius=float(row['area_radius']),
                    mana_cost=float(row['mana_cost']),
                    cooldown=float(row['cooldown']),
                    effect=row['effect'],
                    description=row['description'],
                    class_type=row.get('class_type', 'Any')  # Default to Any if not specified
                )
                self.skills[skill.skill_id] = skill

        print(f"Loaded {len(self.skills)} skills")

    def load_monsters(self):
        """Load monster stats from CSV"""
        filepath = os.path.join(self.data_dir, "monsters.csv")

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                monster = MonsterStats(
                    monster_id=row['monster_id'],
                    monster_name=row['monster_name'],
                    tier=row['tier'],
                    max_health=float(row['max_health']),
                    attack_damage=float(row['attack_damage']),
                    defense=float(row['defense']),
                    move_speed=float(row['move_speed']),
                    attack_range=float(row['attack_range']),
                    attack_pattern=row['attack_pattern'],
                    special_ability=row['special_ability'],
                    exp_value=int(row['exp_value']),
                    gold_drop=int(row['gold_drop'])
                )
                self.monsters[monster.monster_id] = monster

        print(f"Loaded {len(self.monsters)} monster types")

    def load_waves(self):
        """Load wave configurations from CSV"""
        filepath = os.path.join(self.data_dir, "waves.csv")

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Parse monster types and counts
                monster_types = row['monster_types'].split('|') if row['monster_types'] else []
                monster_counts = [int(x) for x in row['monster_counts'].split('|')] if row['monster_counts'] else []

                # Parse elite types and counts
                elite_types = row['elite_types'].split('|') if row['elite_types'] else []
                elite_counts = [int(x) for x in row['elite_counts'].split('|')] if row['elite_counts'] else []

                # Boss type (optional)
                boss_type = row['boss_type'] if row['boss_type'] else None

                wave = WaveData(
                    wave_id=row['wave_id'],
                    wave_number=int(row['wave_number']),
                    spawn_pattern=row['spawn_pattern'],
                    monster_types=monster_types,
                    monster_counts=monster_counts,
                    elite_types=elite_types,
                    elite_counts=elite_counts,
                    boss_type=boss_type
                )
                self.waves[wave.wave_id] = wave

        print(f"Loaded {len(self.waves)} waves")

    def load_items(self):
        """Load item data from CSV"""
        filepath = os.path.join(self.data_dir, "items.csv")

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                item = ItemData(
                    item_id=row['item_id'],
                    item_name=row['item_name'],
                    item_type=row['item_type'],
                    slot=row['slot'],
                    attack_bonus=float(row['attack_bonus']),
                    defense_bonus=float(row['defense_bonus']),
                    mana_bonus=float(row['mana_bonus']),
                    special_effect=row['special_effect'],
                    description=row['description']
                )
                self.items[item.item_id] = item

        print(f"Loaded {len(self.items)} items")

    def get_character(self, character_id: str) -> Optional[CharacterStats]:
        """Get character stats by ID"""
        return self.characters.get(character_id)

    def get_skill(self, skill_id: str) -> Optional[SkillData]:
        """Get skill data by ID"""
        return self.skills.get(skill_id)

    def get_monster(self, monster_id: str) -> Optional[MonsterStats]:
        """Get monster stats by ID"""
        return self.monsters.get(monster_id)

    def get_wave(self, wave_id: str) -> Optional[WaveData]:
        """Get wave configuration by ID"""
        return self.waves.get(wave_id)

    def get_item(self, item_id: str) -> Optional[ItemData]:
        """Get item data by ID"""
        return self.items.get(item_id)

    def list_characters(self) -> List[str]:
        """Get list of all character IDs"""
        return list(self.characters.keys())

    def list_skills(self) -> List[str]:
        """Get list of all skill IDs"""
        return list(self.skills.keys())

    def list_monsters(self) -> List[str]:
        """Get list of all monster IDs"""
        return list(self.monsters.keys())

    def list_waves(self) -> List[str]:
        """Get list of all wave IDs"""
        return list(self.waves.keys())


# Global data loader instance
_data_loader: Optional[GameDataLoader] = None


def get_data_loader(data_dir: str = "data") -> GameDataLoader:
    """Get or create global data loader instance"""
    global _data_loader
    if _data_loader is None:
        _data_loader = GameDataLoader(data_dir)
    return _data_loader


if __name__ == "__main__":
    # Test data loader
    print("="*60)
    print("TESTING DATA LOADER")
    print("="*60)

    loader = GameDataLoader()

    print("\nCharacters:")
    for char_id in loader.list_characters():
        char = loader.get_character(char_id)
        print(f"  {char.character_name} ({char.class_type}): HP={char.max_health}, Mana={char.max_mana}")

    print("\nWaves:")
    for wave_id in loader.list_waves():
        wave = loader.get_wave(wave_id)
        total_monsters = sum(wave.monster_counts) + sum(wave.elite_counts)
        print(f"  Wave {wave.wave_number}: {total_monsters} monsters" +
              (f" + Boss ({wave.boss_type})" if wave.boss_type else ""))
