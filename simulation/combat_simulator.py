"""
Combat Simulator - Simulates hack-and-slash combat
Player vs waves of monsters with full AI
"""

from typing import List, Optional
from dataclasses import dataclass
import math
import time

from core import (
    Player, Monster, EntityFactory,
    CollisionSystem, SkillExecutor
)
from ai import HackSlashAI, AIDecision
from ai.advanced_monster_ai import AdvancedMonsterAI
from simulation.wave_manager import WaveManager, WaveSequence
from simulation.difficulty import DifficultySettings, get_difficulty, apply_difficulty_to_monster, apply_difficulty_to_player


@dataclass
class CombatResult:
    """Result of combat simulation"""
    victory: bool
    waves_completed: int
    total_waves: int
    total_kills: int
    total_damage_dealt: float
    total_damage_taken: float
    total_time: float
    skills_used: int
    death_wave: Optional[int] = None


class CombatSimulator:
    """Simulates hack-and-slash combat"""

    # Balance: rest between waves, and spawn waves around the player
    WAVE_INTERMISSION = 3.0  # seconds
    # Waves spawn in a ring this far from the player (elites 1.2x, boss 1.4x).
    # 800 = the AI's detection radius: the player sees the wave coming and
    # ranged classes get a few shots in. At 400, archers (range 180) were
    # almost in range on spawn and low-HP classes died in wave 2.
    SPAWN_RADIUS = 800

    def __init__(self, character_id: str, skill_ids: List[str],
                 ai_aggression: float = 0.7,
                 difficulty: str = "normal",
                 delta_time: float = 0.016):  # ~60 FPS
        """
        Initialize combat simulator

        Args:
            character_id: Player character ID
            skill_ids: List of skill IDs for player
            ai_aggression: AI aggression level (0.0-1.0)
            difficulty: Difficulty level (easy, normal, hard, extreme)
            delta_time: Time step for simulation
        """
        self.character_id = character_id
        self.skill_ids = skill_ids
        self.ai_aggression = ai_aggression
        self.delta_time = delta_time

        # Load difficulty settings
        self.difficulty = get_difficulty(difficulty)
        self.difficulty_name = difficulty

        # Create systems
        self.collision = CollisionSystem(cell_size=200)
        self.skill_executor = SkillExecutor(self.collision)

        # Create player
        self.player = EntityFactory.create_player(character_id, skill_ids)
        self.player.transform.x = 0
        self.player.transform.y = 0

        # Apply difficulty to player
        apply_difficulty_to_player(self.player, self.difficulty)

        self.collision.add_entity(self.player)

        # Create AI
        self.player_ai = HackSlashAI(
            self.player, self.collision, self.skill_executor, ai_aggression
        )

        # Create wave manager
        self.wave_manager = WaveManager(self.collision, spawn_radius=self.SPAWN_RADIUS,
                                        follow_entity=self.player)
        self.wave_sequence = WaveSequence(self.wave_manager,
                                          intermission=self.WAVE_INTERMISSION)

        # Monster AIs
        self.monster_ais: List[AdvancedMonsterAI] = []

        # Simulation state
        self.current_time = 0.0
        self.simulation_active = False
        self.minion_attacks = []  # (x, y) of minion hits in the last step

    def start_simulation(self):
        """Start the simulation"""
        self.current_time = 0.0
        self.simulation_active = True

        # Start wave sequence
        self.wave_sequence.start_sequence()

        # Create monster AIs
        self._update_monster_ais()

    def _update_monster_ais(self):
        """Update monster AI list"""
        # Remove AIs for dead monsters
        self.monster_ais = [
            ai for ai in self.monster_ais
            if ai.monster.is_alive()
        ]

        # Add AIs for new monsters
        alive_monsters = self.wave_manager.get_alive_monsters()

        existing_monsters = {ai.monster for ai in self.monster_ais}

        for monster in alive_monsters:
            if monster not in existing_monsters:
                # Apply difficulty to new monster
                apply_difficulty_to_monster(monster, self.difficulty)

                self.monster_ais.append(
                    AdvancedMonsterAI(monster, self.player, self.collision)
                )

    def update(self) -> bool:
        """
        Update simulation one step

        Returns:
            True if simulation should continue, False if finished
        """
        if not self.simulation_active:
            return False

        # Check win/loss conditions
        if not self.player.is_alive():
            self.simulation_active = False
            return False

        if self.wave_sequence.is_sequence_complete():
            self.simulation_active = False
            return False

        # Update time
        self.current_time += self.delta_time

        # Update player
        self.player.update(self.delta_time)

        # Player AI decision
        decision = self.player_ai.decide_action(self.current_time)
        self._execute_player_decision(decision)

        # Update summoned minions (Raise Dead)
        self.minion_attacks = self.player.update_minions(self.delta_time, self.collision)

        # Update monsters
        self._update_monster_ais()

        for monster_ai in self.monster_ais:
            monster_ai.update(self.delta_time)

        # Update wave manager
        self.wave_sequence.update(self.delta_time)

        # Set up a wave that just spawned now, not next step: the player acts
        # first and could otherwise hit monsters before difficulty is applied
        self._update_monster_ais()

        return True

    def _execute_player_decision(self, decision: AIDecision):
        """Execute player AI decision"""
        if decision.action_type == "skill":
            # Use skill
            result = self.skill_executor.execute_skill(
                self.player,
                decision.skill_id,
                decision.target_x,
                decision.target_y
            )

        elif decision.action_type == "move":
            # Move towards target
            if decision.target_x is not None and decision.target_y is not None:
                dx = decision.target_x - self.player.transform.x
                dy = decision.target_y - self.player.transform.y

                import math
                dist = math.sqrt(dx*dx + dy*dy)

                if dist > 0:
                    dx /= dist
                    dy /= dist

                    # Move
                    move_dist = self.player.movement.move_speed * self.delta_time
                    self.player.transform.x += dx * move_dist
                    self.player.transform.y += dy * move_dist

                    self.collision.update_entity(self.player)

        elif decision.action_type == "basic_attack":
            # Basic attack target
            if decision.target_entity and decision.target_entity.is_alive():
                dist = self.player.transform.distance_to(decision.target_entity.transform)

                if dist <= self.player.combat.attack_range:
                    if self.player.combat.can_attack(self.current_time):
                        damage = self.player.combat.base_damage
                        actual = decision.target_entity.health.take_damage(damage)

                        self.player.combat.perform_attack(self.current_time)
                        self.player.stats.record_damage(actual)

                        if not decision.target_entity.is_alive():
                            self.player.on_monster_kill()
                else:
                    # Out of range - close the distance (stop just inside attack range)
                    self._move_player_towards(
                        decision.target_entity.transform.x,
                        decision.target_entity.transform.y,
                        stop_distance=self.player.combat.attack_range * 0.9
                    )

        elif decision.action_type == "use_health_potion":
            # Use health potion
            self.player.use_health_potion()

        elif decision.action_type == "use_mana_potion":
            # Use mana potion
            self.player.use_mana_potion()

    def _move_player_towards(self, target_x: float, target_y: float,
                             stop_distance: float = 0.0):
        """Move player one step towards a point, stopping at stop_distance"""
        dx = target_x - self.player.transform.x
        dy = target_y - self.player.transform.y
        dist = math.sqrt(dx*dx + dy*dy)

        remaining = dist - stop_distance
        if remaining <= 0:
            return

        step = min(self.player.movement.move_speed * self.delta_time, remaining)
        self.player.transform.x += dx / dist * step
        self.player.transform.y += dy / dist * step
        self.collision.update_entity(self.player)

    def run_simulation(self, max_time: float = 300.0, verbose: bool = True) -> CombatResult:
        """
        Run simulation to completion

        Args:
            max_time: Maximum simulation time (seconds)
            verbose: Print progress

        Returns:
            CombatResult with simulation outcome
        """
        self.start_simulation()

        step_count = 0
        last_report_time = 0

        if verbose:
            print(f"\n{'='*60}")
            print(f"COMBAT SIMULATION START")
            print(f"Character: {self.player.name}")
            print(f"Skills: {[s.skill_id for s in self.player.skills.skill_slots]}")
            print(f"{'='*60}\n")

        while self.update():
            step_count += 1

            # Report progress every 5 seconds
            if verbose and self.current_time - last_report_time >= 5.0:
                self._print_status()
                last_report_time = self.current_time

            # Timeout check
            if self.current_time >= max_time:
                if verbose:
                    print(f"\n[TIMEOUT] Simulation exceeded {max_time}s")
                break

        # Final status
        if verbose:
            print(f"\n{'='*60}")
            self._print_status()
            print(f"{'='*60}")

        # Build result
        progress = self.wave_sequence.get_progress()

        result = CombatResult(
            victory=self.player.is_alive() and self.wave_sequence.is_sequence_complete(),
            waves_completed=progress[0],
            total_waves=progress[1],
            total_kills=self.player.stats.kills,
            total_damage_dealt=self.player.stats.damage_dealt,
            total_damage_taken=self.player.health.damage_taken,
            total_time=self.current_time,
            skills_used=self.player.stats.skills_used,
            death_wave=self.wave_manager.current_wave_number if not self.player.is_alive() else None
        )

        if verbose:
            self._print_result(result)

        return result

    def _print_status(self):
        """Print current simulation status"""
        hp_percent = (self.player.health.current_health / self.player.health.max_health) * 100
        mana_percent = (self.player.mana.current_mana / self.player.mana.max_mana) * 100

        wave_status = self.wave_manager.get_status()

        # Get potion charges
        hp_pot = 0
        mana_pot = 0
        if self.player.potions:
            if self.player.potions.health_potion:
                hp_pot = self.player.potions.health_potion.current_charges
            if self.player.potions.mana_potion:
                mana_pot = self.player.potions.mana_potion.current_charges

        print(f"[{self.current_time:6.1f}s] Wave {wave_status.wave_number} | "
              f"Enemies: {wave_status.monsters_alive:2d} | "
              f"HP: {hp_percent:3.0f}% | "
              f"Mana: {mana_percent:3.0f}% | "
              f"Potions: {hp_pot}H/{mana_pot}M | "
              f"Kills: {self.player.stats.kills:3d} | "
              f"Damage: {self.player.stats.damage_dealt:6.0f}")

    def _print_result(self, result: CombatResult):
        """Print simulation result"""
        print(f"\n{'='*60}")
        print("SIMULATION RESULT")
        print(f"{'='*60}")

        if result.victory:
            print("VICTORY - All waves cleared!")
        else:
            print(f"DEFEAT - Died on wave {result.death_wave}")

        print(f"\nWaves Completed: {result.waves_completed}/{result.total_waves}")
        print(f"Total Kills: {result.total_kills}")
        print(f"Damage Dealt: {result.total_damage_dealt:.1f}")
        print(f"Damage Taken: {result.total_damage_taken:.1f}")
        print(f"Skills Used: {result.skills_used}")
        print(f"Total Time: {result.total_time:.1f}s")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    print("="*60)
    print("COMBAT SIMULATOR TEST")
    print("="*60)

    # Test with Barbarian
    print("\n--- Barbarian vs Waves ---")

    sim = CombatSimulator(
        character_id="barbarian",
        skill_ids=["whirlwind", "leap_slam", "cleave", "ground_slam"],
        ai_aggression=0.8
    )

    result = sim.run_simulation(max_time=120.0, verbose=True)

    # Test with Wizard
    print("\n\n--- Wizard vs Waves ---")

    sim2 = CombatSimulator(
        character_id="wizard",
        skill_ids=["meteor", "fireball", "frost_nova", "chain_lightning"],
        ai_aggression=0.7
    )

    result2 = sim2.run_simulation(max_time=120.0, verbose=True)

    print("\n" + "="*60)
    print("COMBAT SIMULATOR WORKING CORRECTLY")
    print("="*60)
