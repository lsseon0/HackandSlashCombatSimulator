"""
Test Potion System with Barbarian - More HP, better survival
"""

from simulation.combat_simulator import CombatSimulator


def test_barbarian_with_potions():
    """Test potion system with Barbarian"""

    print("="*60)
    print("BARBARIAN POTION SYSTEM TEST")
    print("="*60)

    print("\n--- Barbarian with Potions (Normal Difficulty) ---")

    sim = CombatSimulator(
        character_id="barbarian",
        skill_ids=["whirlwind", "leap_slam", "cleave", "ground_slam"],
        ai_aggression=0.8,
        difficulty="normal"
    )

    print(f"\nPlayer: {sim.player.name}")
    print(f"HP: {sim.player.health.max_health}")
    print(f"Mana: {sim.player.mana.max_mana}")

    # Check potion setup
    if sim.player.potions:
        hp_pot = sim.player.potions.health_potion
        mana_pot = sim.player.potions.mana_potion

        print(f"\nHealth Potion:")
        print(f"  Instant: {hp_pot.instant_amount:.0f} HP ({hp_pot.instant_amount/sim.player.health.max_health*100:.0f}%)")
        print(f"  HoT: {hp_pot.hot_per_second:.1f} HP/sec for {hp_pot.duration}s")
        print(f"  Total healing: {hp_pot.instant_amount + hp_pot.hot_per_second * hp_pot.duration:.0f} HP")
        print(f"  Charges: {hp_pot.current_charges}/{hp_pot.max_charges}")

    print("\n" + "="*60)
    print("Starting Combat Simulation...")
    print("="*60)

    # Run simulation
    result = sim.run_simulation(max_time=180.0, verbose=True)

    # Check final potion state
    print("\n" + "="*60)
    print("FINAL POTION STATE")
    print("="*60)

    if sim.player.potions:
        hp_pot = sim.player.potions.health_potion
        mana_pot = sim.player.potions.mana_potion

        print(f"Health Potions Remaining: {hp_pot.current_charges}/{hp_pot.max_charges}")
        print(f"Mana Potions Remaining: {mana_pot.current_charges}/{mana_pot.max_charges}")

    print("\n" + "="*60)

    if result.victory:
        print("SUCCESS - Potion system enabled victory!")
    else:
        print(f"Survived {result.waves_completed}/{result.total_waves} waves")

    print("="*60)

    # Try hard difficulty
    print("\n\n" + "="*60)
    print("--- Barbarian with Potions (Hard Difficulty) ---")
    print("="*60)

    sim2 = CombatSimulator(
        character_id="barbarian",
        skill_ids=["whirlwind", "leap_slam", "cleave", "ground_slam"],
        ai_aggression=0.8,
        difficulty="hard"
    )

    result2 = sim2.run_simulation(max_time=180.0, verbose=True)

    if result2.victory:
        print("SUCCESS - Even hard mode cleared with potions!")
    else:
        print(f"Survived {result2.waves_completed}/{result2.total_waves} waves in hard mode")


if __name__ == "__main__":
    test_barbarian_with_potions()
