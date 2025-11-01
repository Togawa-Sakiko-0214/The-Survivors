import random
from dataclasses import dataclass
from typing import Callable, List, Literal


@dataclass
class UpgradeOption:
    id: str
    kind: Literal["base", "weapon", "unlock"]
    name: str
    desc: str
    apply_fn: Callable  # (gm) -> None


class UpgradeSystem:
    def __init__(self, gm: "GameManager"):
        self.gm = gm

    def roll_choices(self, n: int = 3) -> List[UpgradeOption]:
        opts: List[UpgradeOption] = []
        opts += self._collect_base_options()
        opts += self._collect_weapon_options()
        opts += self._collect_unlock_options()
        random.shuffle(opts)
        return opts[:n]

    # ---------- 属性升级 ----------
    def _collect_base_options(self) -> List[UpgradeOption]:
        s = self.gm.player_stats
        taken_types = set(s.levels.keys())
        can_add_new = len(taken_types) < self.gm.max_weapon_slots  # 属性槽上限与武器槽同（可调）

        defs = [
            ("max_hp", "Max HP +20", "Increase max health."),
            ("defense", "Defense +2", "Reduce damage taken."),
            ("hp_regen", "HP Regen +0.2/s", "Regenerate health over time."),
            ("life_steal", "Life Steal +1%", "Heal when dealing damage."),
            ("move_speed", "Move Speed +8%", "Move faster."),
            ("attack_power", "Attack Power +10%", "Increase total damage."),
            ("attack_tempo", "Attack Tempo +10%", "Attack faster."),
            ("projectile_count", "Projectile +1", "Shoot more projectiles."),
            ("area", "Area +20%", "Expand AoE."),
            ("pierce", "Pierce +1", "Projectiles pass more enemies."),
            ("critical", "Critical", "Increase crit chance/damage."),
            ("economy", "Economy +10%", "Boost XP/Gold/Luck."),
        ]
        result = []
        for attr, name, desc in defs:
            lvl = s.levels.get(attr, 0)
            if lvl >= 5:
                continue
            if attr not in taken_types and not can_add_new:
                continue
            result.append(
                UpgradeOption(
                    id=f"base_{attr}",
                    kind="base",
                    name=name,
                    desc=desc,
                    apply_fn=lambda gm, a=attr: gm.player_stats.add_level(a)
                )
            )
        return result

    # ---------- 已拥有武器升级 ----------
    def _collect_weapon_options(self) -> List[UpgradeOption]:
        result = []
        for w in self.gm.weapons:
            if w.level < w.MAX_LEVEL:
                result.append(
                    UpgradeOption(
                        id=f"weapon_{w.NAME}",
                        kind="weapon",
                        name=f"{w.NAME} Lv{w.level+1}",
                        desc="Upgrade existing weapon.",
                        apply_fn=lambda gm, wn=w.NAME: gm.upgrade_weapon(wn)
                    )
                )
        return result

    # ---------- 新武器解锁 ----------
    def _collect_unlock_options(self) -> List[UpgradeOption]:
        result = []
        free = self.gm.max_weapon_slots - len(self.gm.weapons)
        if free <= 0:
            return result
        for name in self.gm.all_unlockable_weapon_names():
            result.append(
                UpgradeOption(
                    id=f"unlock_{name}",
                    kind="unlock",
                    name=f"Unlock: {name}",
                    desc=f"Obtain a new weapon ({len(self.gm.weapons)+1}/6).",
                    apply_fn=lambda gm, wn=name: gm.add_weapon(wn, level=1)
                )
            )
        return result
