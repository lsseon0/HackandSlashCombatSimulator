"""
Debug Potion System - Check why potions aren't being used
"""

from core import EntityFactory
from ai import HackSlashAI
from core import CollisionSystem, SkillExecutor


def test_potion_logic():
    """Test potion decision logic directly"""

    print("="*60)
    print("POTION LOGIC DEBUG TEST")
    print("="*60)

    # Create systems
    collision = CollisionSystem()
    skill_executor = SkillExecutor(collision)

    # Create player
    player = EntityFactory.create_player(
        "wizard",
        ["meteor", "fireball", "frost_nova", "chain_lightning"]
    )
    player.transform.x = 0
    player.transform.y = 0
    collision.add_entity(player)

    print(f"\nPlayer: {player.name}")
    print(f"HP: {player.health.current_health}/{player.health.max_health}")

    # Check potion setup
    print(f"\nPotions component exists: {player.potions is not None}")

    if player.potions:
        print(f"Health potion exists: {player.potions.health_potion is not None}")

        if player.potions.health_potion:
            hp_pot = player.potions.health_potion
            print(f"  Charges: {hp_pot.current_charges}/{hp_pot.max_charges}")
            print(f"  Cooldown: {hp_pot.current_cooldown}")
            print(f"  Is ready: {hp_pot.is_ready()}")
            print(f"  Has health potion: {player.potions.has_health_potion()}")

    # Create AI
    ai = HackSlashAI(player, collision, skill_executor, aggression=0.7)

    # Test 1: Normal HP (no potion use expected)
    print("\n--- Test 1: Normal HP (100%) ---")
    decision = ai.decide_action(0)
    print(f"Decision: {decision.action_type}")

    # Test 2: Damage player to 30% HP
    print("\n--- Test 2: Low HP (30%) ---")
    damage = player.health.max_health * 0.7
    player.health.take_damage(damage)
    hp_percent = player.health.current_health / player.health.max_health
    print(f"HP: {player.health.current_health:.0f}/{player.health.max_health:.0f} ({hp_percent*100:.0f}%)")

    # Check potion availability
    if player.potions:
        print(f"Has health potion: {player.potions.has_health_potion()}")

    # Spawn enemies nearby
    monsters = EntityFactory.create_wave_monsters(
        monster_types=["goblin_warrior"],
        monster_counts=[5],
        spawn_pattern="circle",
        spawn_radius=200
    )

    for monster in monsters:
        collision.add_entity(monster)

    print(f"Spawned {len(monsters)} enemies")

    # Get AI decision
    decision = ai.decide_action(0)
    print(f"Decision: {decision.action_type}")

    if decision.action_type == "use_health_potion":
        print("SUCCESS - AI decided to use health potion!")
    else:
        print("PROBLEM - AI did not use health potion")

    # Test 3: Actually use the potion
    print("\n--- Test 3: Use Health Potion ---")
    hp_before = player.health.current_health
    success = player.use_health_potion()
    hp_after = player.health.current_health

    print(f"Potion use success: {success}")
    print(f"HP before: {hp_before:.0f}")
    print(f"HP after: {hp_after:.0f}")
    print(f"HP gained: {hp_after - hp_before:.0f}")

    # Check potion state after use
    if player.potions and player.potions.health_potion:
        hp_pot = player.potions.health_potion
        print(f"Charges remaining: {hp_pot.current_charges}/{hp_pot.max_charges}")
        print(f"Cooldown: {hp_pot.current_cooldown}s")
        print(f"HoT remaining: {hp_pot.hot_remaining}s")

    # Test 4: Update and check HoT effect
    print("\n--- Test 4: HoT Effect (after 5 seconds) ---")
    player.update(5.0)
    print(f"HP after HoT: {player.health.current_health:.0f}/{player.health.max_health:.0f}")

    # Test 5: Kill monster and check recharge
    print("\n--- Test 5: Kill Monster and Recharge ---")
    charges_before = player.potions.health_potion.current_charges
    player.on_monster_kill()
    charges_after = player.potions.health_potion.current_charges

    print(f"Charges before: {charges_before}")
    print(f"Charges after: {charges_after}")
    print(f"Recharged: {charges_after - charges_before}")

    print("\n" + "="*60)
    print("POTION DEBUG TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_potion_logic()
