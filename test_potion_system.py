"""
Test Potion System - Verify potion mechanics work correctly
"""

from simulation.combat_simulator import CombatSimulator


def test_potion_system():
    """Test potion system with low health scenarios"""

    print("="*60)
    print("POTION SYSTEM TEST")
    print("="*60)

    # Test with Wizard (lower HP, should use potions more)
    print("\n--- Wizard with Potions (Normal Difficulty) ---")

    sim = CombatSimulator(
        character_id="wizard",
        skill_ids=["meteor", "fireball", "frost_nova", "chain_lightning"],
        ai_aggression=0.7,
        difficulty="normal"  # Normal difficulty to test potion mechanics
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
        print(f"  Charges: {hp_pot.current_charges}/{hp_pot.max_charges}")
        print(f"  Cooldown: {hp_pot.cooldown}s")

        print(f"\nMana Potion:")
        print(f"  Instant: {mana_pot.instant_amount:.0f} Mana ({mana_pot.instant_amount/sim.player.mana.max_mana*100:.0f}%)")
        print(f"  HoT: {mana_pot.hot_per_second:.1f} Mana/sec for {mana_pot.duration}s")
        print(f"  Charges: {mana_pot.current_charges}/{mana_pot.max_charges}")
        print(f"  Cooldown: {mana_pot.cooldown}s")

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

        hp_used = hp_pot.max_charges - hp_pot.current_charges
        mana_used = mana_pot.max_charges - mana_pot.current_charges

        # Account for recharges from kills
        hp_recharged = min(result.total_kills, hp_pot.max_charges)
        mana_recharged = min(result.total_kills, mana_pot.max_charges)

        print(f"\nEstimated Potions Used:")
        print(f"  Health Potions: ~{hp_used} times")
        print(f"  Mana Potions: ~{mana_used} times")
        print(f"  (Recharged from {result.total_kills} kills)")

    print("\n" + "="*60)

    if result.victory:
        print("SUCCESS - Potion system helped player survive!")
    else:
        print("Player died - Potion system may need balancing")

    print("="*60)


if __name__ == "__main__":
    test_potion_system()
