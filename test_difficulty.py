"""
Difficulty test - scaling must apply once per entity and never touch the
shared CSV data, no matter how many monsters spawn or simulations run.
"""

import copy
import random

from simulation.combat_simulator import CombatSimulator
from simulation.data_loader import get_data_loader
from simulation.difficulty import get_difficulty, list_difficulties

SKILLS = ["whirlwind", "cleave", "ground_slam", "leap_slam"]


def check(name: str):
    """Run one fight and compare every spawned monster with its CSV stats"""
    loader = get_data_loader()
    before = copy.deepcopy((loader.monsters, loader.characters))
    diff = get_difficulty(name)

    random.seed(0)
    sim = CombatSimulator("barbarian", SKILLS, 0.7, name)
    base = loader.get_character("barbarian")
    assert abs(sim.player.combat.base_damage
               - base.attack_damage * diff.player_damage_multiplier) < 1e-6

    sim.start_simulation()
    seen = set()
    running = True
    while running and sim.current_time < 180:
        running = sim.update()
        for ai in sim.monster_ais:
            monster = ai.monster
            if monster in seen:
                continue
            seen.add(monster)
            stats = loader.get_monster(monster.entity_id)
            expected = stats.max_health * diff.monster_hp_multiplier
            assert abs(monster.health.max_health - expected) < 1e-6, (
                name, monster.entity_id, monster.health.max_health, expected)

    # Every kill must be a monster that was scaled first
    assert sim.player.stats.kills <= len(seen), "killed an unscaled monster"
    assert (loader.monsters, loader.characters) == before, "shared data changed"
    print(f"RESULT {name}: {len(seen)} monsters checked, "
          f"wave {sim.wave_manager.current_wave_number}, "
          f"{'survived' if sim.player.is_alive() else 'died'}")


if __name__ == "__main__":
    for difficulty in list_difficulties() + ["normal"]:
        check(difficulty)
    print("RESULT difficulty scaling OK")
