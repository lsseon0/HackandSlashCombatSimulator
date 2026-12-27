"""
Web bridge - drives CombatSimulator from the browser (Pyodide).

The game logic is the same Python code as the desktop version; this module
only wraps it so the HTML page can step the simulation and draw each frame.
Every call returns JSON text so JavaScript can parse it in one go.

Also runs under normal CPython, which is handy for testing:
    python -c "import sys; sys.path.insert(0,'web'); import bridge; print(bridge.catalog()[:200])"
"""

import contextlib
import io
import json
import random
from dataclasses import asdict

from simulation.combat_simulator import CombatSimulator
from simulation.data_loader import get_data_loader
from simulation.difficulty import DIFFICULTIES
from ai.advanced_monster_ai import AdvancedMonsterAI


# ---------------------------------------------------------------------------
# Event capture
# ---------------------------------------------------------------------------

# Events from the step in progress land here (None when nobody listens).
_SINK = None

_orig_monster_update = AdvancedMonsterAI.update


def _monster_update(self, delta_time):
    """Record a hit whenever this monster's update hurt the player."""
    before = self.player.health.damage_taken
    _orig_monster_update(self, delta_time)
    dealt = self.player.health.damage_taken - before
    if dealt > 0 and _SINK is not None:
        m = self.monster
        _SINK.append({
            "t": "hit",
            "x": round(m.transform.x, 1), "y": round(m.transform.y, 1),
            "dmg": round(dealt, 1),
            "ranged": m.combat.attack_range > 120,
        })


AdvancedMonsterAI.update = _monster_update


def _quiet():
    return contextlib.redirect_stdout(io.StringIO())


# ---------------------------------------------------------------------------
# Static data for the menus
# ---------------------------------------------------------------------------

def catalog() -> str:
    """Characters, skills, monsters, waves and difficulties as JSON."""
    with _quiet():
        loader = get_data_loader()
    return json.dumps({
        "characters": [asdict(c) for c in loader.characters.values()],
        "skills": [asdict(s) for s in loader.skills.values()],
        "monsters": [asdict(m) for m in loader.monsters.values()],
        "waves": [asdict(w) for w in sorted(loader.waves.values(), key=lambda w: w.wave_number)],
        "difficulties": [
            {"id": k, "name": d.name, "description": d.description}
            for k, d in DIFFICULTIES.items()
        ],
    })


# ---------------------------------------------------------------------------
# Simulation session
# ---------------------------------------------------------------------------

class WebSim:
    """One simulation run that the page steps frame by frame."""

    def __init__(self, character_id, skill_ids, difficulty="normal",
                 seed=0, aggression=0.7, record=True):
        random.seed(seed)
        self.record = record
        self.events = []
        self.log = []

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.sim = CombatSimulator(character_id, list(skill_ids),
                                       aggression, difficulty)
            self.sim.start_simulation()
        self._collect_log(out)

        self.loader = get_data_loader()
        self.finished = False

        if record:
            self._wrap_player_actions()

    # -- wrapping ----------------------------------------------------------

    def _wrap_player_actions(self):
        sim = self.sim
        player = sim.player
        executor = sim.skill_executor
        orig_exec = executor.execute_skill
        orig_decide = sim._execute_player_decision

        def execute_skill(caster, skill_id, target_x=None, target_y=None):
            px, py = caster.transform.x, caster.transform.y
            hp_before = caster.health.current_health
            result = orig_exec(caster, skill_id, target_x, target_y)
            if result.success and caster is player:
                data = self.loader.get_skill(skill_id)
                self.events.append({
                    "t": "skill", "id": skill_id,
                    "kind": data.skill_type.lower(),
                    "x": round(result.position[0], 1), "y": round(result.position[1], 1),
                    "px": round(px, 1), "py": round(py, 1),
                    "nx": round(caster.transform.x, 1), "ny": round(caster.transform.y, 1),
                    "face": round(caster.transform.facing, 3),
                    "r": data.area_radius,
                    "hits": [[round(e.transform.x, 1), round(e.transform.y, 1)]
                             for e in result.targets_hit],
                    "dmg": round(sum(result.damage_dealt), 1),
                    "heal": round(max(0.0, caster.health.current_health - hp_before), 1),
                })
            return result

        def execute_decision(decision):
            last_attack = player.combat.last_attack_time
            hp_charges = player.potions.health_potion.current_charges
            mp_charges = player.potions.mana_potion.current_charges
            orig_decide(decision)
            if (decision.action_type == "basic_attack" and decision.target_entity
                    and player.combat.last_attack_time != last_attack):
                tgt = decision.target_entity.transform
                self.events.append({"t": "basic", "x": round(tgt.x, 1), "y": round(tgt.y, 1)})
            if player.potions.health_potion.current_charges < hp_charges:
                self.events.append({"t": "potion", "kind": "health"})
                self.log.append([round(sim.current_time, 1), "potion", "체력 포션 사용"])
            if player.potions.mana_potion.current_charges < mp_charges:
                self.events.append({"t": "potion", "kind": "mana"})
                self.log.append([round(sim.current_time, 1), "potion", "마나 포션 사용"])

        executor.execute_skill = execute_skill
        sim._execute_player_decision = execute_decision

    def _collect_log(self, out):
        for line in out.getvalue().splitlines():
            line = line.strip()
            if line.startswith("Wave") or line.startswith("All waves"):
                self.log.append([round(self.sim.current_time, 1), "wave", line])

    # -- stepping ----------------------------------------------------------

    def step(self, frames=1) -> bool:
        """Advance up to `frames` simulation steps. False once finished."""
        global _SINK
        if self.finished:
            return False
        _SINK = self.events if self.record else None
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                for _ in range(frames):
                    if not self.sim.update():
                        self.finished = True
                        break
                    if self.record:
                        for x, y in self.sim.minion_attacks:
                            self.events.append({"t": "minion", "x": round(x, 1), "y": round(y, 1)})
        finally:
            _SINK = None
        self._collect_log(out)
        if self.finished and self.record:
            self.log.append([round(self.sim.current_time, 1), "end",
                             "승리 - 모든 웨이브 클리어" if self.sim.player.is_alive() else "사망"])
        return not self.finished

    def advance(self, frames, max_time=300.0) -> str:
        """Step, then return the frame state (with events since last call)."""
        if self.sim.current_time >= max_time and not self.finished:
            self.finished = True
            self.log.append([round(self.sim.current_time, 1), "end", "시간 초과"])
        else:
            self.step(frames)
        return self.state()

    def state(self) -> str:
        sim = self.sim
        p = sim.player
        wave = sim.wave_manager.get_status()
        hp_pot = p.potions.health_potion
        mp_pot = p.potions.mana_potion
        monsters = [
            [round(m.transform.x, 1), round(m.transform.y, 1),
             round(m.health.current_health / m.health.max_health, 3),
             m.tier[0], m.monster_data.monster_id, 1 if m.has_status("weaken") else 0]
            for m in sim.wave_manager.get_alive_monsters()
        ]
        skills = []
        for slot in p.skills.skill_slots:
            data = self.loader.get_skill(slot.skill_id)
            skills.append([slot.skill_id, max(0.0, round(slot.current_cooldown, 2)),
                           slot.cooldown, data.mana_cost])
        progress = sim.wave_sequence.get_progress()
        state = {
            "time": round(sim.current_time, 2),
            "finished": self.finished,
            "victory": p.is_alive() and sim.wave_sequence.is_sequence_complete(),
            "alive": p.is_alive(),
            "player": {
                "x": round(p.transform.x, 1), "y": round(p.transform.y, 1),
                "face": round(p.transform.facing, 3),
                "hp": round(p.health.current_health, 1), "maxHp": p.health.max_health,
                "mana": round(p.mana.current_mana, 1), "maxMana": p.mana.max_mana,
                "range": p.combat.attack_range,
                "hpPot": hp_pot.current_charges, "mpPot": mp_pot.current_charges,
                "potMax": hp_pot.max_charges,
                "status": {k: round(v[0], 1) for k, v in p.status.items()},
                "minions": [[round(m.transform.x, 1), round(m.transform.y, 1),
                             round(m.lifetime / m.LIFETIME, 2)] for m in p.minions],
            },
            "skills": skills,
            "wave": wave.wave_number,
            "rest": round(sim.wave_sequence.intermission_timer, 1) if sim.wave_sequence.waiting else 0,
            "waves": progress[1],
            "wavesDone": progress[0],
            "alive_monsters": wave.monsters_alive,
            "kills": p.stats.kills,
            "skillsUsed": p.stats.skills_used,
            "dealt": round(p.stats.damage_dealt, 1),
            "taken": round(p.health.damage_taken, 1),
            "monsters": monsters,
            "events": self.events,
            "log": self.log,
        }
        self.events = []
        self.log = []
        return json.dumps(state)

    def summary(self) -> str:
        sim = self.sim
        progress = sim.wave_sequence.get_progress()
        alive = len(sim.wave_manager.get_alive_monsters())
        if sim.player.is_alive() and sim.wave_sequence.is_sequence_complete():
            status = "victory"
        elif not sim.player.is_alive():
            status = "died"
        else:
            status = "stuck" if alive <= 3 else "timeout"
        return json.dumps({
            "status": status,
            "wave": sim.wave_manager.current_wave_number,
            "cleared": progress[0],
            "kills": sim.player.stats.kills,
            "skills": sim.player.stats.skills_used,
            "time": round(sim.current_time, 1),
            "dealt": round(sim.player.stats.damage_dealt),
            "taken": round(sim.player.health.damage_taken),
        })


def new_sim(character_id, skill_ids_json, difficulty, seed, record=True):
    """Factory for JavaScript (lists arrive as JSON text)."""
    return WebSim(character_id, json.loads(skill_ids_json), difficulty,
                  int(seed), record=bool(record))
