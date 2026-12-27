"""
Test Improved AI - Test exploration, anti-surrounding, and class restrictions
"""

from simulation.combat_simulator import CombatSimulator


def test_improved_ai():
    """Test improved AI features"""

    print("="*60)
    print("IMPROVED AI TEST")
    print("="*60)

    # Test 1: Class restriction - Barbarian with wizard skills (should fail)
    print("\n--- Test 1: Class Skill Restriction ---")
    print("Trying to give Barbarian (Melee) wizard skills (Ranged)...")

    sim = CombatSimulator(
        character_id="barbarian",
        skill_ids=["meteor", "fireball"],  # Wizard skills (should be rejected)
        ai_aggression=0.8,
        difficulty="normal"
    )

    print(f"Skills loaded: {[s.skill_id for s in sim.player.skills.skill_slots]}")
    if len(sim.player.skills.skill_slots) == 0:
        print("[OK] Correctly rejected incompatible skills")
    else:
        print("[FAIL] Failed to restrict skills")

    # Test 2: Barbarian with correct Melee skills
    print("\n--- Test 2: Barbarian with Melee Skills ---")

    sim2 = CombatSimulator(
        character_id="barbarian",
        skill_ids=["whirlwind", "cleave", "ground_slam", "leap_slam"],
        ai_aggression=0.8,
        difficulty="normal"
    )

    print(f"Character: {sim2.player.name} ({sim2.player.class_type})")
    print(f"Skills loaded: {[s.skill_id for s in sim2.player.skills.skill_slots]}")
    print(f"HP: {sim2.player.health.max_health}")
    print(f"Potions: {sim2.player.potions.health_potion.current_charges}H / "
          f"{sim2.player.potions.mana_potion.current_charges}M")

    print("\n" + "="*60)
    print("Running combat simulation...")
    print("="*60)

    result = sim2.run_simulation(max_time=120.0, verbose=True)

    print("\n" + "="*60)
    print("RESULTS")
    print("="*60)

    if result.victory:
        print("[OK] VICTORY - AI successfully completed all waves")
    else:
        print(f"[PARTIAL] Survived {result.waves_completed}/{result.total_waves} waves")

    print(f"Total Kills: {result.total_kills}")
    print(f"Damage Dealt: {result.total_damage_dealt:.1f}")
    print(f"Time Survived: {result.total_time:.1f}s")

    # Test 3: Wizard with correct Ranged skills
    print("\n\n" + "="*60)
    print("--- Test 3: Wizard with Ranged Skills ---")
    print("="*60)

    sim3 = CombatSimulator(
        character_id="wizard",
        skill_ids=["meteor", "fireball", "frost_nova", "chain_lightning"],
        ai_aggression=0.7,
        difficulty="normal"
    )

    print(f"\nCharacter: {sim3.player.name} ({sim3.player.class_type})")
    print(f"Skills: {[s.skill_id for s in sim3.player.skills.skill_slots]}")

    result2 = sim3.run_simulation(max_time=120.0, verbose=True)

    if result2.victory:
        print("[OK] Wizard Victory")
    else:
        print(f"Wizard survived {result2.waves_completed}/{result2.total_waves} waves")

    # Test 4: Assassin with Agile skills
    print("\n\n" + "="*60)
    print("--- Test 4: Assassin with Agile Skills ---")
    print("="*60)

    sim4 = CombatSimulator(
        character_id="assassin",
        skill_ids=["backstab", "shadow_step", "dash"],
        ai_aggression=0.9,
        difficulty="normal"
    )

    print(f"\nCharacter: {sim4.player.name} ({sim4.player.class_type})")
    print(f"Skills: {[s.skill_id for s in sim4.player.skills.skill_slots]}")

    result3 = sim4.run_simulation(max_time=120.0, verbose=True)

    if result3.victory:
        print("[OK] Assassin Victory")
    else:
        print(f"Assassin survived {result3.waves_completed}/{result3.total_waves} waves")

    print("\n" + "="*60)
    print("IMPROVED AI TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_improved_ai()
