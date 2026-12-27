"""
Main Menu - Hack-and-Slash Combat Simulator
Entry point for the application
"""

import os
import sys

from simulation.combat_simulator import CombatSimulator
from simulation.data_loader import get_data_loader
from simulation.difficulty import list_difficulties, get_difficulty
from visualization.combat_visualizer import CombatVisualizer


def print_header():
    """Print main header"""
    print("\n" + "="*60)
    print("HACK-AND-SLASH COMBAT SIMULATOR")
    print("="*60)


def print_menu():
    """Print main menu"""
    print("\nMain Menu:")
    print("  1. VISUALIZATION MODE - Watch real-time combat")
    print("  2. SIMULATION MODE - Run statistical simulation")
    print("  3. CHARACTER INFO - View character stats")
    print("  4. WAVE INFO - View wave configurations")
    print("  0. EXIT")
    print()


def select_character():
    """Character selection menu"""
    loader = get_data_loader()
    characters = loader.list_characters()

    print("\n" + "="*60)
    print("SELECT CHARACTER")
    print("="*60)

    for i, char_id in enumerate(characters, 1):
        char = loader.get_character(char_id)
        print(f"\n{i}. {char.character_name} ({char.class_type})")
        print(f"   HP: {char.max_health}  Mana: {char.max_mana}")
        print(f"   Damage: {char.attack_damage}  Defense: {char.defense}")
        print(f"   Speed: {char.move_speed}  Range: {char.attack_range}")

    print("\n0. Back")

    while True:
        try:
            choice = int(input("\nSelect character (number): "))
            if choice == 0:
                return None
            if 1 <= choice <= len(characters):
                return characters[choice - 1]
            print("Invalid choice!")
        except ValueError:
            print("Please enter a number!")


def select_skills(character_id: str, max_skills: int = 4):
    """Skill selection menu"""
    loader = get_data_loader()
    char = loader.get_character(character_id)
    all_skills = loader.list_skills()

    print("\n" + "="*60)
    print(f"SELECT SKILLS FOR {char.character_name} (Choose {max_skills})")
    print("="*60)

    # Show available skills
    for i, skill_id in enumerate(all_skills, 1):
        skill = loader.get_skill(skill_id)
        print(f"\n{i}. {skill.skill_name} ({skill.skill_type})")
        print(f"   Damage: x{skill.damage_mult}  Range: {skill.area_radius}")
        print(f"   Mana: {skill.mana_cost}  Cooldown: {skill.cooldown}s")
        print(f"   {skill.description}")

    selected_skills = []

    while len(selected_skills) < max_skills:
        try:
            print(f"\nSelected: {selected_skills}")
            choice = int(input(f"Select skill {len(selected_skills)+1}/{max_skills} (number): "))

            if 1 <= choice <= len(all_skills):
                skill_id = all_skills[choice - 1]
                if skill_id not in selected_skills:
                    selected_skills.append(skill_id)
                else:
                    print("Skill already selected!")
            else:
                print("Invalid choice!")
        except ValueError:
            print("Please enter a number!")

    return selected_skills


def visualization_mode():
    """Run visualization mode"""
    print_header()
    print("\nVISUALIZATION MODE")

    # Select character
    character_id = select_character()
    if not character_id:
        return

    # Select skills
    skill_ids = select_skills(character_id, max_skills=4)

    # Difficulty selection
    print("\n" + "="*60)
    print("DIFFICULTY SELECTION")
    print("="*60)

    difficulties = list_difficulties()
    for i, diff_name in enumerate(difficulties, 1):
        diff = get_difficulty(diff_name)
        print(f"\n{i}. {diff.name.upper()}")
        print(f"   {diff.description}")
        print(f"   Monsters: {diff.monster_count_multiplier:.1f}x count, {diff.monster_hp_multiplier:.1f}x HP, {diff.monster_damage_multiplier:.1f}x damage")
        print(f"   Player: {diff.player_damage_multiplier:.1f}x damage, {diff.mana_regen_multiplier:.1f}x mana regen")

    while True:
        try:
            choice = int(input(f"\nSelect difficulty (1-{len(difficulties)}) [default: 2-Normal]: ") or "2")
            if 1 <= choice <= len(difficulties):
                difficulty = difficulties[choice - 1]
                break
            print("Invalid choice!")
        except ValueError:
            print("Please enter a number!")

    # AI aggression
    print("\n" + "="*60)
    print("AI SETTINGS")
    print("="*60)
    print("Aggression level (0.0 = Defensive, 1.0 = Very Aggressive)")

    while True:
        try:
            aggression = float(input("Enter aggression (0.0-1.0) [default: 0.7]: ") or "0.7")
            if 0.0 <= aggression <= 1.0:
                break
            print("Please enter a value between 0.0 and 1.0")
        except ValueError:
            print("Invalid input!")

    # Create simulator
    print(f"\nCreating combat simulator ({get_difficulty(difficulty).name} difficulty)...")
    sim = CombatSimulator(
        character_id=character_id,
        skill_ids=skill_ids,
        ai_aggression=aggression,
        difficulty=difficulty
    )

    # Run visualizer
    print("\nStarting visualization...")
    print("\nControls:")
    print("  SPACE - Pause/Resume")
    print("  D - Toggle debug info")
    print("  B - Toggle balance info")
    print("  +/- - Zoom in/out")
    print("  ESC - Exit")
    print("\nPress any key in the window to start...")

    viz = CombatVisualizer(sim, width=1280, height=720)
    viz.run()


def simulation_mode():
    """Run simulation mode"""
    print_header()
    print("\nSIMULATION MODE")

    # Select character
    character_id = select_character()
    if not character_id:
        return

    # Select skills
    skill_ids = select_skills(character_id, max_skills=4)

    # Difficulty selection
    print("\n" + "="*60)
    print("DIFFICULTY SELECTION")
    print("="*60)

    difficulties = list_difficulties()
    for i, diff_name in enumerate(difficulties, 1):
        diff = get_difficulty(diff_name)
        print(f"{i}. {diff.name} - {diff.description}")

    while True:
        try:
            choice = int(input(f"\nSelect difficulty (1-{len(difficulties)}) [default: 2-Normal]: ") or "2")
            if 1 <= choice <= len(difficulties):
                difficulty = difficulties[choice - 1]
                break
            print("Invalid choice!")
        except ValueError:
            print("Please enter a number!")

    # Number of runs
    print("\n" + "="*60)
    print("SIMULATION SETTINGS")
    print("="*60)

    while True:
        try:
            num_runs = int(input("Number of simulation runs [default: 10]: ") or "10")
            if num_runs > 0:
                break
            print("Please enter a positive number")
        except ValueError:
            print("Invalid input!")

    while True:
        try:
            aggression = float(input("AI aggression (0.0-1.0) [default: 0.7]: ") or "0.7")
            if 0.0 <= aggression <= 1.0:
                break
            print("Please enter a value between 0.0 and 1.0")
        except ValueError:
            print("Invalid input!")

    # Run simulations
    print(f"\nRunning {num_runs} simulations...")
    print("="*60)

    victories = 0
    total_kills = 0
    total_damage = 0
    total_time = 0
    waves_cleared = []

    for i in range(num_runs):
        print(f"\nRun {i+1}/{num_runs}...")

        sim = CombatSimulator(
            character_id=character_id,
            skill_ids=skill_ids,
            ai_aggression=aggression,
            difficulty=difficulty
        )

        result = sim.run_simulation(max_time=300.0, verbose=False)

        if result.victory:
            victories += 1

        total_kills += result.total_kills
        total_damage += result.total_damage_dealt
        total_time += result.total_time
        waves_cleared.append(result.waves_completed)

        print(f"  Result: {'VICTORY' if result.victory else 'DEFEAT'}")
        print(f"  Waves: {result.waves_completed}/{result.total_waves}")
        print(f"  Kills: {result.total_kills}")
        print(f"  Time: {result.total_time:.1f}s")

    # Results summary
    print("\n" + "="*60)
    print("SIMULATION RESULTS")
    print("="*60)

    win_rate = (victories / num_runs) * 100
    avg_kills = total_kills / num_runs
    avg_damage = total_damage / num_runs
    avg_time = total_time / num_runs
    avg_waves = sum(waves_cleared) / num_runs

    print(f"\nWin Rate: {win_rate:.1f}% ({victories}/{num_runs})")
    print(f"Average Waves Cleared: {avg_waves:.1f}/5")
    print(f"Average Kills: {avg_kills:.1f}")
    print(f"Average Damage: {avg_damage:.1f}")
    print(f"Average Time: {avg_time:.1f}s")

    print("\nWave Clear Distribution:")
    for wave_num in range(6):
        count = waves_cleared.count(wave_num)
        if count > 0:
            percentage = (count / num_runs) * 100
            bar = "#" * int(percentage / 5)
            print(f"  {wave_num} waves: {bar} {percentage:.1f}%")

    input("\nPress Enter to continue...")


def character_info():
    """Display character information"""
    loader = get_data_loader()

    print_header()
    print("\nCHARACTER INFORMATION")
    print("="*60)

    for char_id in loader.list_characters():
        char = loader.get_character(char_id)

        print(f"\n{char.character_name} ({char.class_type})")
        print(f"{'='*40}")
        print(f"Max Health: {char.max_health}")
        print(f"Max Mana: {char.max_mana}")
        print(f"Attack Damage: {char.attack_damage}")
        print(f"Defense: {char.defense}")
        print(f"Move Speed: {char.move_speed}")
        print(f"Attack Range: {char.attack_range}")
        print(f"Attack Speed: {char.attack_speed}")
        print(f"Mana Regen: {char.mana_regen}/s")

    input("\nPress Enter to continue...")


def wave_info():
    """Display wave information"""
    loader = get_data_loader()

    print_header()
    print("\nWAVE INFORMATION")
    print("="*60)

    for wave_id in loader.list_waves():
        wave = loader.get_wave(wave_id)

        print(f"\nWave {wave.wave_number}")
        print(f"{'='*40}")
        print(f"Spawn Pattern: {wave.spawn_pattern}")

        # Regular monsters
        if wave.monster_types:
            print("\nRegular Monsters:")
            for mtype, count in zip(wave.monster_types, wave.monster_counts):
                monster = loader.get_monster(mtype)
                print(f"  {count}x {monster.monster_name} (HP: {monster.max_health}, Dmg: {monster.attack_damage})")

        # Elites
        if wave.elite_types:
            print("\nElite Monsters:")
            for mtype, count in zip(wave.elite_types, wave.elite_counts):
                monster = loader.get_monster(mtype)
                print(f"  {count}x {monster.monster_name} (HP: {monster.max_health}, Dmg: {monster.attack_damage})")

        # Boss
        if wave.boss_type:
            boss = loader.get_monster(wave.boss_type)
            print("\nBoss:")
            print(f"  {boss.monster_name} (HP: {boss.max_health}, Dmg: {boss.attack_damage})")

        total = sum(wave.monster_counts) + sum(wave.elite_counts) + (1 if wave.boss_type else 0)
        print(f"\nTotal Enemies: {total}")

    input("\nPress Enter to continue...")


def main():
    """Main menu loop"""
    print_header()
    print("\nLoading game data...")

    # Initialize data loader
    loader = get_data_loader()

    while True:
        print_header()
        print_menu()

        try:
            choice = input("Select option: ").strip()

            if choice == "1":
                visualization_mode()
            elif choice == "2":
                simulation_mode()
            elif choice == "3":
                character_info()
            elif choice == "4":
                wave_info()
            elif choice == "0":
                print("\nExiting... Goodbye!")
                break
            else:
                print("\nInvalid choice! Please try again.")
                input("Press Enter to continue...")

        except KeyboardInterrupt:
            print("\n\nExiting... Goodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")
            input("Press Enter to continue...")


if __name__ == "__main__":
    main()
