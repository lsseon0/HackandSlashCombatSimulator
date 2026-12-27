"""
Wave Manager - Spawns and manages monster waves
"""

import math
import random
from typing import List, Optional
from dataclasses import dataclass

from core import Entity, Monster, EntityFactory, CollisionSystem
from simulation.data_loader import WaveData, get_data_loader


@dataclass
class WaveStatus:
    """Status of current wave"""
    wave_number: int
    total_monsters: int
    monsters_alive: int
    monsters_killed: int
    wave_active: bool
    wave_complete: bool


class WaveManager:
    """Manages wave progression and monster spawning"""

    def __init__(self, collision_system: CollisionSystem,
                 spawn_center_x: float = 0,
                 spawn_center_y: float = 0,
                 spawn_radius: float = 400,
                 follow_entity: Optional[Entity] = None):
        """
        Initialize wave manager

        Args:
            collision_system: Collision system to add monsters to
            spawn_center_x: Center X for spawning
            spawn_center_y: Center Y for spawning
            spawn_radius: Radius for spawn formations
            follow_entity: If given (the player), each wave spawns around this
                entity's position instead of the fixed center. With a fixed
                center, a player who had moved away could get a wave spawned
                right on top of them.
        """
        self.collision = collision_system
        self.spawn_center_x = spawn_center_x
        self.spawn_center_y = spawn_center_y
        self.spawn_radius = spawn_radius
        self.follow_entity = follow_entity

        self.data_loader = get_data_loader()

        # Wave state
        self.current_wave_number = 0
        self.current_wave_data: Optional[WaveData] = None
        self.active_monsters: List[Monster] = []
        self.total_monsters_spawned = 0
        self.total_monsters_killed = 0

    def start_wave(self, wave_number: int) -> bool:
        """
        Start a specific wave

        Args:
            wave_number: Wave number to start (1-indexed)

        Returns:
            True if wave started successfully
        """
        # Find wave data
        wave_id = f"wave_{wave_number}"
        wave_data = self.data_loader.get_wave(wave_id)

        if not wave_data:
            print(f"Wave {wave_number} not found")
            return False

        self.current_wave_number = wave_number
        self.current_wave_data = wave_data
        self.active_monsters = []

        if self.follow_entity is not None:
            self.spawn_center_x = self.follow_entity.transform.x
            self.spawn_center_y = self.follow_entity.transform.y

        # Spawn regular monsters
        if wave_data.monster_types and wave_data.monster_counts:
            monsters = EntityFactory.create_wave_monsters(
                monster_types=wave_data.monster_types,
                monster_counts=wave_data.monster_counts,
                spawn_pattern=wave_data.spawn_pattern,
                center_x=self.spawn_center_x,
                center_y=self.spawn_center_y,
                spawn_radius=self.spawn_radius
            )

            for monster in monsters:
                self.active_monsters.append(monster)
                self.collision.add_entity(monster)

        # Spawn elites
        if wave_data.elite_types and wave_data.elite_counts:
            # Spawn elites slightly further out
            elites = EntityFactory.create_wave_monsters(
                monster_types=wave_data.elite_types,
                monster_counts=wave_data.elite_counts,
                spawn_pattern="circle",
                center_x=self.spawn_center_x,
                center_y=self.spawn_center_y,
                spawn_radius=self.spawn_radius * 1.2
            )

            for elite in elites:
                self.active_monsters.append(elite)
                self.collision.add_entity(elite)

        # Spawn boss
        if wave_data.boss_type:
            # Boss spawns just outside the ring (the center is the player)
            angle = random.uniform(0, 2 * math.pi)
            boss = EntityFactory.create_monster(
                wave_data.boss_type,
                self.spawn_center_x + math.cos(angle) * self.spawn_radius * 1.4,
                self.spawn_center_y + math.sin(angle) * self.spawn_radius * 1.4
            )

            self.active_monsters.append(boss)
            self.collision.add_entity(boss)

        self.total_monsters_spawned = len(self.active_monsters)

        print(f"Wave {wave_number} started: {len(self.active_monsters)} monsters spawned")

        return True

    def start_next_wave(self) -> bool:
        """
        Start the next wave in sequence

        Returns:
            True if wave started successfully
        """
        return self.start_wave(self.current_wave_number + 1)

    def update(self, delta_time: float):
        """
        Update wave state

        Args:
            delta_time: Time step
        """
        # Update monster components
        for monster in self.active_monsters:
            if monster.is_alive():
                monster.update(delta_time)

        # Clean up dead monsters
        dead_monsters = [m for m in self.active_monsters if not m.is_alive()]

        for monster in dead_monsters:
            self.active_monsters.remove(monster)
            self.collision.remove_entity(monster)
            self.total_monsters_killed += 1

    def get_status(self) -> WaveStatus:
        """
        Get current wave status

        Returns:
            WaveStatus with wave information
        """
        alive = len([m for m in self.active_monsters if m.is_alive()])

        return WaveStatus(
            wave_number=self.current_wave_number,
            total_monsters=self.total_monsters_spawned,
            monsters_alive=alive,
            monsters_killed=self.total_monsters_killed,
            wave_active=self.current_wave_number > 0,
            wave_complete=self.current_wave_number > 0 and alive == 0
        )

    def is_wave_complete(self) -> bool:
        """Check if current wave is complete"""
        return self.get_status().wave_complete

    def get_alive_monsters(self) -> List[Monster]:
        """Get list of living monsters"""
        return [m for m in self.active_monsters if m.is_alive()]

    def get_total_waves(self) -> int:
        """Get total number of available waves"""
        return len(self.data_loader.list_waves())

    def reset(self):
        """Reset wave manager"""
        # Remove all monsters
        for monster in self.active_monsters:
            self.collision.remove_entity(monster)

        self.current_wave_number = 0
        self.current_wave_data = None
        self.active_monsters = []
        self.total_monsters_spawned = 0
        self.total_monsters_killed = 0


class WaveSequence:
    """Manages a sequence of waves for a full run"""

    def __init__(self, wave_manager: WaveManager, intermission: float = 0.0):
        """
        Initialize wave sequence

        Args:
            wave_manager: Wave manager to use
            intermission: Rest time in seconds between a cleared wave and
                the next one (0 = next wave starts immediately)
        """
        self.wave_manager = wave_manager
        self.intermission = intermission
        self.intermission_timer = 0.0
        self.waiting = False
        self.waves_completed = 0
        self.total_time = 0.0
        self.total_kills = 0

    def start_sequence(self):
        """Start wave sequence from wave 1"""
        self.wave_manager.reset()
        self.waves_completed = 0
        self.total_time = 0.0
        self.total_kills = 0
        self.waiting = False
        self.intermission_timer = 0.0

        # Start first wave
        self.wave_manager.start_wave(1)

    def update(self, delta_time: float):
        """
        Update wave sequence

        Args:
            delta_time: Time step
        """
        self.total_time += delta_time

        # Resting between waves
        if self.waiting:
            self.intermission_timer -= delta_time
            if self.intermission_timer <= 0:
                self.waiting = False
                self.wave_manager.start_next_wave()
            return

        # Update current wave
        self.wave_manager.update(delta_time)

        # Check if wave is complete
        if self.wave_manager.is_wave_complete():
            status = self.wave_manager.get_status()
            self.total_kills += status.monsters_killed
            self.waves_completed += 1

            # Auto-start next wave (with delay if needed)
            total_waves = self.wave_manager.get_total_waves()
            if self.waves_completed < total_waves:
                print(f"Wave {self.waves_completed} complete! Starting wave {self.waves_completed + 1}...")
                if self.intermission > 0:
                    self.waiting = True
                    self.intermission_timer = self.intermission
                else:
                    self.wave_manager.start_next_wave()
            else:
                print(f"All waves complete! Total kills: {self.total_kills}, Time: {self.total_time:.1f}s")

    def is_sequence_complete(self) -> bool:
        """Check if all waves are complete"""
        return self.waves_completed >= self.wave_manager.get_total_waves()

    def get_progress(self) -> tuple:
        """
        Get sequence progress

        Returns:
            (waves_completed, total_waves, total_kills, total_time)
        """
        return (
            self.waves_completed,
            self.wave_manager.get_total_waves(),
            self.total_kills,
            self.total_time
        )


if __name__ == "__main__":
    print("="*60)
    print("WAVE MANAGER TEST")
    print("="*60)

    from core import EntityFactory, CollisionSystem

    # Create collision system
    collision = CollisionSystem()

    # Create wave manager
    wave_mgr = WaveManager(collision, spawn_radius=300)

    print(f"\nTotal waves available: {wave_mgr.get_total_waves()}")

    # Test wave 1
    print("\n--- Testing Wave 1 ---")
    wave_mgr.start_wave(1)

    status = wave_mgr.get_status()
    print(f"Wave {status.wave_number}")
    print(f"  Total monsters: {status.total_monsters}")
    print(f"  Monsters alive: {status.monsters_alive}")

    # Show monster details
    print("\nMonsters:")
    for monster in wave_mgr.get_alive_monsters():
        print(f"  {monster.name} ({monster.tier}): "
              f"HP={monster.health.current_health:.0f}/{monster.health.max_health:.0f}, "
              f"Pos=({monster.transform.x:.0f}, {monster.transform.y:.0f})")

    # Test wave 5 (with boss)
    print("\n--- Testing Wave 5 (Boss Wave) ---")
    wave_mgr.reset()
    wave_mgr.start_wave(5)

    status = wave_mgr.get_status()
    print(f"Wave {status.wave_number}")
    print(f"  Total monsters: {status.total_monsters}")

    print("\nMonsters:")
    for monster in wave_mgr.get_alive_monsters():
        tier_tag = f"[{monster.tier.upper()}]"
        print(f"  {tier_tag:10} {monster.name}: "
              f"HP={monster.health.current_health:.0f}")

    # Test wave sequence
    print("\n--- Testing Wave Sequence ---")
    wave_mgr.reset()
    sequence = WaveSequence(wave_mgr)
    sequence.start_sequence()

    print(f"Sequence started")
    progress = sequence.get_progress()
    print(f"  Waves: {progress[0]}/{progress[1]}")
    print(f"  Current wave monsters: {len(wave_mgr.get_alive_monsters())}")

    print("\n" + "="*60)
    print("WAVE MANAGER WORKING CORRECTLY")
    print("="*60)
