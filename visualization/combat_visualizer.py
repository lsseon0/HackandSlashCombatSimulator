"""
Combat Visualizer - Real-time visualization for hack-and-slash combat
"""

import pygame
import math
from typing import List, Optional, Tuple
from dataclasses import dataclass

from core import Player, Monster, Entity
from simulation.combat_simulator import CombatSimulator


# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
BLUE = (50, 150, 255)
YELLOW = (255, 255, 50)
ORANGE = (255, 150, 50)
PURPLE = (200, 50, 255)
DARK_RED = (150, 0, 0)
DARK_GREEN = (0, 100, 0)
GRAY = (100, 100, 100)
LIGHT_GRAY = (200, 200, 200)


@dataclass
class Particle:
    """Visual particle for effects"""
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    size: float


class Camera:
    """Smooth camera that follows action"""

    def __init__(self, width: int, height: int):
        self.x = 0.0
        self.y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0
        self.width = width
        self.height = height
        self.smoothness = 0.1
        self.zoom = 1.0

    def set_target(self, x: float, y: float):
        """Set camera target position"""
        self.target_x = x
        self.target_y = y

    def update(self, delta_time: float = 1.0):
        """Smooth camera movement"""
        lerp_factor = self.smoothness
        self.x += (self.target_x - self.x) * lerp_factor
        self.y += (self.target_y - self.y) * lerp_factor

    def world_to_screen(self, world_x: float, world_y: float) -> Tuple[int, int]:
        """Convert world coordinates to screen coordinates"""
        screen_x = int((world_x - self.x) * self.zoom + self.width / 2)
        screen_y = int((world_y - self.y) * self.zoom + self.height / 2)
        return (screen_x, screen_y)


class CombatVisualizer:
    """Real-time combat visualization"""

    def __init__(self, simulator: CombatSimulator, width: int = 1280, height: int = 720):
        """
        Initialize visualizer

        Args:
            simulator: Combat simulator to visualize
            width: Window width
            height: Window height
        """
        self.simulator = simulator
        self.width = width
        self.height = height

        # Pygame setup
        pygame.init()
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Hack-and-Slash Combat Simulator")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)

        # Camera
        self.camera = Camera(width, height)
        self.camera.zoom = 1.5

        # Particles
        self.particles: List[Particle] = []

        # Visualization state
        self.running = True
        self.paused = False
        self.show_debug = False
        self.show_balance_info = True  # Always show balance info
        self.fps = 60

        # Balance tracking
        self.damage_history = []  # Track DPS over time
        self.hp_history = []  # Track HP over time
        self.mana_history = []  # Track mana usage
        self.skill_usage_count = {}  # Track which skills are used
        self.monster_kill_times = {}  # Track time to kill by tier
        self.damage_taken_per_wave = []  # Damage taken per wave

    def run(self):
        """Run visualization loop"""
        # Start simulation
        self.simulator.start_simulation()

        while self.running:
            delta_time = self.clock.tick(self.fps) / 1000.0

            # Handle events
            self._handle_events()

            # Update simulation
            if not self.paused:
                still_running = self.simulator.update()

                # Track balance data
                self._track_balance_data()

                if not still_running:
                    # Simulation ended
                    self._show_results()
                    self.running = False

            # Update camera
            self._update_camera()

            # Update particles
            self._update_particles(delta_time)

            # Render
            self._render()

        pygame.quit()

    def _handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_d:
                    self.show_debug = not self.show_debug
                elif event.key == pygame.K_b:
                    self.show_balance_info = not self.show_balance_info
                elif event.key == pygame.K_EQUALS:
                    self.camera.zoom = min(3.0, self.camera.zoom + 0.1)
                elif event.key == pygame.K_MINUS:
                    self.camera.zoom = max(0.5, self.camera.zoom - 0.1)

    def _update_camera(self):
        """Update camera to follow player"""
        player = self.simulator.player

        if player.is_alive():
            # Camera follows player
            self.camera.set_target(player.transform.x, player.transform.y)

        self.camera.update()

    def _update_particles(self, delta_time: float):
        """Update particle effects"""
        for particle in self.particles[:]:
            particle.life -= delta_time

            if particle.life <= 0:
                self.particles.remove(particle)
            else:
                # Update position
                particle.x += particle.vx * delta_time
                particle.y += particle.vy * delta_time

                # Gravity for some particles
                particle.vy += 100 * delta_time

    def _spawn_hit_particles(self, x: float, y: float, color: Tuple[int, int, int]):
        """Spawn hit effect particles"""
        import random

        for _ in range(8):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(50, 150)

            particle = Particle(
                x=x,
                y=y,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                life=0.5,
                max_life=0.5,
                color=color,
                size=3
            )
            self.particles.append(particle)

    def _spawn_skill_particles(self, x: float, y: float, radius: float, color: Tuple[int, int, int]):
        """Spawn AOE skill particles"""
        import random

        for _ in range(int(radius / 10)):
            angle = random.uniform(0, math.pi * 2)
            dist = random.uniform(0, radius)

            px = x + math.cos(angle) * dist
            py = y + math.sin(angle) * dist

            particle = Particle(
                x=px,
                y=py,
                vx=random.uniform(-30, 30),
                vy=random.uniform(-100, -50),
                life=0.8,
                max_life=0.8,
                color=color,
                size=4
            )
            self.particles.append(particle)

    def _render(self):
        """Render everything"""
        self.screen.fill(BLACK)

        # Draw grid
        self._draw_grid()

        # Draw monsters
        for monster in self.simulator.wave_manager.get_alive_monsters():
            self._draw_monster(monster)

        # Draw player
        self._draw_player(self.simulator.player)

        # Draw particles
        self._draw_particles()

        # Draw UI
        self._draw_ui()

        # Draw debug info
        if self.show_debug:
            self._draw_debug()

        pygame.display.flip()

    def _draw_grid(self):
        """Draw background grid"""
        grid_size = 100

        # Calculate visible grid range
        cam_left = self.camera.x - self.width / (2 * self.camera.zoom)
        cam_right = self.camera.x + self.width / (2 * self.camera.zoom)
        cam_top = self.camera.y - self.height / (2 * self.camera.zoom)
        cam_bottom = self.camera.y + self.height / (2 * self.camera.zoom)

        # Vertical lines
        start_x = int(cam_left / grid_size) * grid_size
        for x in range(start_x, int(cam_right) + grid_size, grid_size):
            screen_pos1 = self.camera.world_to_screen(x, cam_top)
            screen_pos2 = self.camera.world_to_screen(x, cam_bottom)

            color = GRAY if x == 0 else (50, 50, 50)
            pygame.draw.line(self.screen, color, screen_pos1, screen_pos2, 1)

        # Horizontal lines
        start_y = int(cam_top / grid_size) * grid_size
        for y in range(start_y, int(cam_bottom) + grid_size, grid_size):
            screen_pos1 = self.camera.world_to_screen(cam_left, y)
            screen_pos2 = self.camera.world_to_screen(cam_right, y)

            color = GRAY if y == 0 else (50, 50, 50)
            pygame.draw.line(self.screen, color, screen_pos1, screen_pos2, 1)

    def _draw_player(self, player: Player):
        """Draw player"""
        if not player.is_alive():
            return

        screen_pos = self.camera.world_to_screen(
            player.transform.x,
            player.transform.y
        )

        # Draw player circle
        radius = int(30 * self.camera.zoom)
        pygame.draw.circle(self.screen, BLUE, screen_pos, radius, 0)
        pygame.draw.circle(self.screen, WHITE, screen_pos, radius, 2)

        # Draw facing direction
        facing_length = 40 * self.camera.zoom
        end_x = player.transform.x + math.cos(player.transform.facing) * facing_length / self.camera.zoom
        end_y = player.transform.y + math.sin(player.transform.facing) * facing_length / self.camera.zoom
        end_pos = self.camera.world_to_screen(end_x, end_y)

        pygame.draw.line(self.screen, WHITE, screen_pos, end_pos, 3)

        # Draw health bar
        self._draw_health_bar(screen_pos[0], screen_pos[1] - radius - 10,
                             player.health.current_health, player.health.max_health,
                             50, 6, GREEN)

        # Draw mana bar
        self._draw_health_bar(screen_pos[0], screen_pos[1] - radius - 20,
                             player.mana.current_mana, player.mana.max_mana,
                             50, 4, BLUE)

    def _draw_monster(self, monster: Monster):
        """Draw monster"""
        if not monster.is_alive():
            return

        screen_pos = self.camera.world_to_screen(
            monster.transform.x,
            monster.transform.y
        )

        # Color by tier
        if monster.tier == "Boss":
            color = PURPLE
            radius = int(40 * self.camera.zoom)
        elif monster.tier == "Elite":
            color = ORANGE
            radius = int(25 * self.camera.zoom)
        else:
            color = RED
            radius = int(20 * self.camera.zoom)

        # Draw monster
        pygame.draw.circle(self.screen, color, screen_pos, radius, 0)
        pygame.draw.circle(self.screen, DARK_RED, screen_pos, radius, 2)

        # Draw health bar
        bar_width = 30 if monster.tier == "Boss" else 20
        self._draw_health_bar(screen_pos[0], screen_pos[1] - radius - 8,
                             monster.health.current_health, monster.health.max_health,
                             bar_width, 4, RED)

    def _draw_health_bar(self, x: int, y: int, current: float, max_val: float,
                        width: int, height: int, color: Tuple[int, int, int]):
        """Draw health/mana bar"""
        # Background
        bar_rect = pygame.Rect(x - width, y, width * 2, height)
        pygame.draw.rect(self.screen, GRAY, bar_rect)

        # Current value
        if max_val > 0:
            fill_width = int((current / max_val) * width * 2)
            fill_rect = pygame.Rect(x - width, y, fill_width, height)
            pygame.draw.rect(self.screen, color, fill_rect)

        # Border
        pygame.draw.rect(self.screen, WHITE, bar_rect, 1)

    def _draw_particles(self):
        """Draw particle effects"""
        for particle in self.particles:
            screen_pos = self.camera.world_to_screen(particle.x, particle.y)

            # Fade alpha based on life
            alpha_factor = particle.life / particle.max_life
            color = tuple(int(c * alpha_factor) for c in particle.color)

            size = max(1, int(particle.size * self.camera.zoom * alpha_factor))

            pygame.draw.circle(self.screen, color, screen_pos, size)

    def _draw_ui(self):
        """Draw UI overlay"""
        player = self.simulator.player
        wave_status = self.simulator.wave_manager.get_status()

        # Top bar background
        pygame.draw.rect(self.screen, (0, 0, 0, 180), (0, 0, self.width, 100))

        # Wave info
        wave_text = f"WAVE {wave_status.wave_number}"
        self._draw_text(wave_text, 20, 20, self.font, YELLOW)

        enemies_text = f"Enemies: {wave_status.monsters_alive}"
        self._draw_text(enemies_text, 20, 50, self.font, WHITE)

        # Player stats
        hp_text = f"HP: {int(player.health.current_health)}/{int(player.health.max_health)}"
        self._draw_text(hp_text, 250, 20, self.font, GREEN)

        mana_text = f"Mana: {int(player.mana.current_mana)}/{int(player.mana.max_mana)}"
        self._draw_text(mana_text, 250, 50, self.font, BLUE)

        # Combat stats
        kills_text = f"Kills: {player.stats.kills}"
        self._draw_text(kills_text, 500, 20, self.font, ORANGE)

        damage_text = f"Damage: {int(player.stats.damage_dealt)}"
        self._draw_text(damage_text, 500, 50, self.font, ORANGE)

        # Time
        time_text = f"Time: {self.simulator.current_time:.1f}s"
        self._draw_text(time_text, self.width - 150, 20, self.font, WHITE)

        # Balance info overlay
        if self.show_balance_info:
            self._draw_balance_info()

        # Controls
        if self.paused:
            pause_text = "PAUSED - Press SPACE to resume"
            text_surf = self.font.render(pause_text, True, YELLOW)
            text_rect = text_surf.get_rect(center=(self.width/2, self.height/2))
            pygame.draw.rect(self.screen, BLACK, text_rect.inflate(20, 20))
            self.screen.blit(text_surf, text_rect)

    def _draw_debug(self):
        """Draw debug information"""
        y = 120
        debug_texts = [
            f"FPS: {int(self.clock.get_fps())}",
            f"Entities: {self.simulator.collision.spatial_grid.get_entity_count()}",
            f"Particles: {len(self.particles)}",
            f"Camera: ({self.camera.x:.0f}, {self.camera.y:.0f})",
            f"Zoom: {self.camera.zoom:.1f}x"
        ]

        for text in debug_texts:
            self._draw_text(text, 20, y, self.small_font, LIGHT_GRAY)
            y += 20

    def _draw_text(self, text: str, x: int, y: int, font: pygame.font.Font,
                   color: Tuple[int, int, int]):
        """Draw text at position"""
        text_surf = font.render(text, True, color)
        self.screen.blit(text_surf, (x, y))

    def _show_results(self):
        """Show final results screen"""
        # Build result
        progress = self.simulator.wave_sequence.get_progress()
        victory = self.simulator.player.is_alive() and progress[0] >= progress[1]

        # Clear screen
        self.screen.fill(BLACK)

        # Title
        if victory:
            title = "VICTORY!"
            title_color = GREEN
        else:
            title = "DEFEAT"
            title_color = RED

        title_font = pygame.font.Font(None, 72)
        title_surf = title_font.render(title, True, title_color)
        title_rect = title_surf.get_rect(center=(self.width/2, 150))
        self.screen.blit(title_surf, title_rect)

        # Stats
        y = 250
        stats = [
            f"Waves Completed: {progress[0]}/{progress[1]}",
            f"Total Kills: {self.simulator.player.stats.kills}",
            f"Damage Dealt: {int(self.simulator.player.stats.damage_dealt)}",
            f"Damage Taken: {int(self.simulator.player.health.damage_taken)}",
            f"Skills Used: {self.simulator.player.stats.skills_used}",
            f"Total Time: {self.simulator.current_time:.1f}s"
        ]

        for stat in stats:
            text_surf = self.font.render(stat, True, WHITE)
            text_rect = text_surf.get_rect(center=(self.width/2, y))
            self.screen.blit(text_surf, text_rect)
            y += 40

        # Press any key
        prompt = "Press any key to continue..."
        prompt_surf = self.small_font.render(prompt, True, GRAY)
        prompt_rect = prompt_surf.get_rect(center=(self.width/2, self.height - 50))
        self.screen.blit(prompt_surf, prompt_rect)

        pygame.display.flip()

        # Wait for key press
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting = False
                elif event.type == pygame.KEYDOWN:
                    waiting = False

    def _track_balance_data(self):
        """Track data for balance testing"""
        player = self.simulator.player

        # Track DPS over time (every second)
        if int(self.simulator.current_time) > len(self.damage_history):
            self.damage_history.append(player.stats.damage_dealt)

        # Track HP
        if int(self.simulator.current_time) > len(self.hp_history):
            self.hp_history.append(player.health.current_health)

        # Track mana
        if int(self.simulator.current_time) > len(self.mana_history):
            self.mana_history.append(player.mana.current_mana)

    def _draw_balance_info(self):
        """Draw detailed balance information"""
        player = self.simulator.player
        wave_status = self.simulator.wave_manager.get_status()

        # Right panel background
        panel_x = self.width - 350
        panel_width = 340
        pygame.draw.rect(self.screen, (0, 0, 0, 200), (panel_x, 0, panel_width, self.height))

        y = 120

        # Section: Combat Performance
        self._draw_text("=== COMBAT PERFORMANCE ===", panel_x + 10, y, self.font, YELLOW)
        y += 30

        # DPS calculation
        if self.simulator.current_time > 0:
            dps = player.stats.damage_dealt / self.simulator.current_time
            self._draw_text(f"DPS: {dps:.1f}", panel_x + 10, y, self.small_font, WHITE)
            y += 20

        # Damage taken
        self._draw_text(f"Damage Taken: {int(player.health.damage_taken)}", panel_x + 10, y, self.small_font, RED)
        y += 20

        # Survival rate (HP %)
        hp_percent = (player.health.current_health / player.health.max_health) * 100
        hp_color = GREEN if hp_percent > 50 else ORANGE if hp_percent > 25 else RED
        self._draw_text(f"HP: {hp_percent:.0f}%", panel_x + 10, y, self.small_font, hp_color)
        y += 20

        # Efficiency (damage dealt vs taken ratio)
        if player.health.damage_taken > 0:
            efficiency = player.stats.damage_dealt / player.health.damage_taken
            self._draw_text(f"Efficiency: {efficiency:.1f}x", panel_x + 10, y, self.small_font, BLUE)
            y += 25

        # Section: Resource Management
        self._draw_text("=== RESOURCES ===", panel_x + 10, y, self.font, YELLOW)
        y += 30

        # Mana usage rate
        mana_percent = (player.mana.current_mana / player.mana.max_mana) * 100
        mana_color = BLUE if mana_percent > 30 else ORANGE
        self._draw_text(f"Mana: {mana_percent:.0f}%", panel_x + 10, y, self.small_font, mana_color)
        y += 20

        # Skills used
        self._draw_text(f"Skills Used: {player.stats.skills_used}", panel_x + 10, y, self.small_font, WHITE)
        y += 20

        # Skills per minute
        if self.simulator.current_time > 0:
            skills_per_min = (player.stats.skills_used / self.simulator.current_time) * 60
            self._draw_text(f"Skills/Min: {skills_per_min:.1f}", panel_x + 10, y, self.small_font, PURPLE)
            y += 25

        # Section: Wave Progress
        self._draw_text("=== WAVE ANALYSIS ===", panel_x + 10, y, self.font, YELLOW)
        y += 30

        # Time in wave
        self._draw_text(f"Wave Time: {self.simulator.current_time:.1f}s", panel_x + 10, y, self.small_font, WHITE)
        y += 20

        # Kill rate
        if self.simulator.current_time > 0:
            kill_rate = player.stats.kills / self.simulator.current_time
            self._draw_text(f"Kills/Sec: {kill_rate:.2f}", panel_x + 10, y, self.small_font, ORANGE)
            y += 20

        # Monster composition
        monsters = self.simulator.wave_manager.get_alive_monsters()
        trash_count = sum(1 for m in monsters if m.tier == "Trash")
        elite_count = sum(1 for m in monsters if m.tier == "Elite")
        boss_count = sum(1 for m in monsters if m.tier == "Boss")

        self._draw_text(f"Trash: {trash_count}", panel_x + 10, y, self.small_font, GRAY)
        y += 18
        self._draw_text(f"Elite: {elite_count}", panel_x + 10, y, self.small_font, ORANGE)
        y += 18
        self._draw_text(f"Boss: {boss_count}", panel_x + 10, y, self.small_font, PURPLE)
        y += 25

        # Section: Difficulty Assessment
        self._draw_text("=== DIFFICULTY ===", panel_x + 10, y, self.font, YELLOW)
        y += 30

        # Threat level (based on HP loss rate)
        if self.simulator.current_time > 0:
            hp_loss_rate = player.health.damage_taken / self.simulator.current_time
            if hp_loss_rate == 0:
                threat = "EASY"
                threat_color = GREEN
            elif hp_loss_rate < 5:
                threat = "MODERATE"
                threat_color = YELLOW
            elif hp_loss_rate < 15:
                threat = "HARD"
                threat_color = ORANGE
            else:
                threat = "EXTREME"
                threat_color = RED

            self._draw_text(f"Threat: {threat}", panel_x + 10, y, self.small_font, threat_color)
            y += 20
            self._draw_text(f"HP Loss/Sec: {hp_loss_rate:.1f}", panel_x + 10, y, self.small_font, threat_color)
            y += 25

        # Performance rating
        if player.stats.kills > 0:
            time_per_kill = self.simulator.current_time / player.stats.kills

            if time_per_kill < 2.0:
                rating = "S - EXCELLENT"
                rating_color = PURPLE
            elif time_per_kill < 3.0:
                rating = "A - GOOD"
                rating_color = BLUE
            elif time_per_kill < 5.0:
                rating = "B - AVERAGE"
                rating_color = GREEN
            elif time_per_kill < 8.0:
                rating = "C - BELOW AVG"
                rating_color = ORANGE
            else:
                rating = "D - POOR"
                rating_color = RED

            self._draw_text("Performance:", panel_x + 10, y, self.small_font, WHITE)
            y += 20
            self._draw_text(rating, panel_x + 10, y, self.small_font, rating_color)
            y += 25

        # Controls hint at bottom
        y = self.height - 60
        self._draw_text("Controls:", panel_x + 10, y, self.small_font, GRAY)
        y += 18
        self._draw_text("B - Toggle Balance Info", panel_x + 10, y, self.small_font, GRAY)


if __name__ == "__main__":
    # Test visualizer
    from core import EntityFactory

    print("Starting combat visualizer...")
    print("Controls:")
    print("  SPACE - Pause/Resume")
    print("  D - Toggle debug info")
    print("  B - Toggle balance info")
    print("  +/- - Zoom in/out")
    print("  ESC - Exit")

    # Create simulator
    sim = CombatSimulator(
        character_id="wizard",
        skill_ids=["meteor", "fireball", "frost_nova", "chain_lightning"],
        ai_aggression=0.75
    )

    # Create and run visualizer
    viz = CombatVisualizer(sim)
    viz.run()
