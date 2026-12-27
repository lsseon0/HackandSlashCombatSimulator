"""
Test Skill Priority - Verify AI uses skills before retreating
"""

from simulation.combat_simulator import CombatSimulator


def test_skill_priority():
    """Test that AI prioritizes skills over movement"""

    print("="*60)
    print("SKILL PRIORITY TEST")
    print("="*60)

    # Test with Barbarian - should use AOE skills aggressively
    print("\n--- Barbarian Skill Priority Test ---")

    sim = CombatSimulator(
        character_id="barbarian",
        skill_ids=["whirlwind", "cleave", "ground_slam", "leap_slam"],
        ai_aggression=0.8,
        difficulty="normal"
    )

    print(f"Character: {sim.player.name}")
    print(f"Skills: {[s.skill_id for s in sim.player.skills.skill_slots]}")
    print(f"HP: {sim.player.health.max_health}")
    print(f"Mana: {sim.player.mana.max_mana}")

    print("\n" + "="*60)
    print("Running short simulation to check skill usage...")
    print("="*60)

    # Run for 30 seconds to see skill usage
    result = sim.run_simulation(max_time=30.0, verbose=True)

    print("\n" + "="*60)
    print("SKILL USAGE ANALYSIS")
    print("="*60)

    print(f"Skills Used: {result.skills_used}")
    print(f"Time: {result.total_time:.1f}s")
    print(f"Skills per second: {result.skills_used / result.total_time:.2f}")

    if result.skills_used > 10:
        print("[OK] AI is actively using skills (not just running away)")
    else:
        print("[WARNING] AI might be avoiding combat")

    # Test with Wizard - ranged character
    print("\n\n" + "="*60)
    print("--- Wizard Skill Priority Test ---")
    print("="*60)

    sim2 = CombatSimulator(
        character_id="wizard",
        skill_ids=["meteor", "fireball", "frost_nova", "chain_lightning"],
        ai_aggression=0.7,
        difficulty="normal"
    )

    print(f"\nCharacter: {sim2.player.name}")
    print(f"Skills: {[s.skill_id for s in sim2.player.skills.skill_slots]}")

    result2 = sim2.run_simulation(max_time=30.0, verbose=True)

    print("\n" + "="*60)
    print("SKILL USAGE ANALYSIS")
    print("="*60)

    print(f"Skills Used: {result2.skills_used}")
    print(f"Time: {result2.total_time:.1f}s")
    print(f"Skills per second: {result2.skills_used / result2.total_time:.2f}")

    if result2.skills_used > 8:
        print("[OK] Wizard is actively casting spells")
    else:
        print("[WARNING] Wizard might be avoiding combat")

    print("\n" + "="*60)
    print("PRIORITY TEST SUMMARY")
    print("="*60)

    total_skills = result.skills_used + result2.skills_used
    total_time = result.total_time + result2.total_time

    print(f"Total Skills: {total_skills}")
    print(f"Average Skills/sec: {total_skills / total_time:.2f}")

    if total_skills > 20:
        print("\n[SUCCESS] AI is prioritizing skill usage over movement")
    else:
        print("\n[FAIL] AI is not using skills enough")


if __name__ == "__main__":
    test_skill_priority()
