from dataclasses import dataclass, field
from typing import Dict

ATTR_NAMES = [
    "max_hp", "defense", "hp_regen", "life_steal",
    "move_speed", "attack_power", "attack_tempo",
    "projectile_count", "area", "pierce",
    "critical", "economy",
]


@dataclass
class PlayerStats:
    # —— 基础属性（含默认值） ——
    max_hp: int = 100
    defense: int = 0
    hp_regen: float = 0.0
    life_steal: float = 0.0
    move_speed: float = 220.0
    attack_power: float = 1.0       # 伤害倍率
    attack_tempo: float = 1.0       # 攻速倍率（>1 更快）
    projectile_count: int = 1
    area_factor: float = 1.0        # 范围倍率
    pierce: int = 0
    crit_chance: float = 0.0
    crit_damage: float = 1.5
    economy_xp_mult: float = 1.0
    economy_gold_mult: float = 1.0
    economy_pickup_mult: float = 1.0
    luck: int = 0

    # 升级等级表（0~5）
    levels: Dict[str, int] = field(default_factory=dict)

    # —— 升级入口（加一层级并应用） ——
    def add_level(self, attr: str):
        if attr not in ATTR_NAMES:
            return
        cur = self.levels.get(attr, 0)
        if cur >= 5:
            return
        self.levels[attr] = cur + 1
        apply = getattr(self, f"apply_{attr}", None)
        if callable(apply):
            apply()

    # —— 各属性的派生计算 —— 
    def apply_max_hp(self):
        lvl = self.levels.get("max_hp", 0)
        self.max_hp = 100 + 20 * lvl

    def apply_defense(self):
        lvl = self.levels.get("defense", 0)
        self.defense = 2 * lvl

    def apply_hp_regen(self):
        lvl = self.levels.get("hp_regen", 0)
        self.hp_regen = 0.2 * lvl

    def apply_life_steal(self):
        seq = [0.01, 0.02, 0.03, 0.04, 0.06]
        lvl = self.levels.get("life_steal", 0)
        self.life_steal = 0.0 if lvl == 0 else seq[lvl - 1]

    def apply_move_speed(self):
        lvl = self.levels.get("move_speed", 0)
        self.move_speed = 220.0 * (1 + 0.08 * lvl)

    def apply_attack_power(self):
        lvl = self.levels.get("attack_power", 0)
        self.attack_power = (1.1 ** lvl)

    def apply_attack_tempo(self):
        inc = [0.12, 0.10, 0.08, 0.06, 0.04]  # 叠加（与武器冷却联动）
        lvl = self.levels.get("attack_tempo", 0)
        self.attack_tempo = 1.0 + sum(inc[:lvl])

    def apply_projectile_count(self):
        lvl = self.levels.get("projectile_count", 0)
        self.projectile_count = 1 + lvl

    def apply_area(self):
        inc = [0.20, 0.20, 0.15, 0.15, 0.10]
        lvl = self.levels.get("area", 0)
        f = 1.0
        for i in range(lvl):
            f *= (1 + inc[i])
        self.area_factor = f

    def apply_pierce(self):
        lvl = self.levels.get("pierce", 0)
        self.pierce = lvl

    def apply_critical(self):
        lvl = self.levels.get("critical", 0)
        chance, damage = 0.0, 1.5
        for i in range(lvl):
            if i % 2 == 0:
                chance += 0.05
            else:
                damage += 0.25
        self.crit_chance, self.crit_damage = chance, damage

    def apply_economy(self):
        lvl = self.levels.get("economy", 0)
        mult = (1.1 ** lvl)
        self.economy_xp_mult = mult
        self.economy_gold_mult = mult
        self.economy_pickup_mult = mult
        self.luck = lvl

    def recalc_all(self):
        """
        读档和升级基础属性后调用此函数以更新
        """
        self.apply_max_hp()
        self.apply_defense()
        self.apply_hp_regen()
        self.apply_life_steal()
        self.apply_move_speed()
        self.apply_attack_power()
        self.apply_attack_tempo()
        self.apply_projectile_count()
        self.apply_area()
        self.apply_pierce()
        self.apply_critical()
        self.apply_economy()
