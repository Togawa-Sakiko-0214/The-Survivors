# src/weapon.py
import arcade
import math
import random
from typing import TYPE_CHECKING, List, Dict, Any

if TYPE_CHECKING:
    from src.game_manager import GameManager

from src.projectile import Projectile

WEAPON_REGISTRY: Dict[str, type] = {}


def register_weapon(cls):
    WEAPON_REGISTRY[cls.NAME] = cls
    return cls


class Weapon:
    NAME = "Unnamed Weapon"
    MAX_LEVEL = 7

    def __init__(self, gm: "GameManager", level: int = 1):
        self.gm = gm
        self.level = max(1, min(self.MAX_LEVEL, level))
        self.cooldown = 1.0
        self.timer = 0.0

    def update(self, dt: float):
        self.timer -= dt
        if self.timer <= 0:
            self._fire()
            cd = self.cooldown / max(0.1, self.gm.player_stats.attack_tempo)
            self.timer = cd

    def draw(self): 
        pass

    def _fire(self):
        pass


# ------------------------------------------------------------
# 基础步枪：朝鼠标方向发射可见弹丸
# ------------------------------------------------------------
@register_weapon
class BasicRifle(Weapon):
    NAME = "Basic Rifle"

    def __init__(self, gm, level=1):
        super().__init__(gm, level)
        self.cooldown = 0.25  # 步枪射速稍快一点

    def _fire(self):
        px, py = self.gm.player.cx, self.gm.player.cy
        mx, my = self.gm.mouse_pos
        dx, dy = mx - px, my - py
        dist = math.hypot(dx, dy)

        # 鼠标和玩家重合时，自动朝最近敌人；没有敌人则默认朝右
        if dist < 1e-3:
            if self.gm.enemies:
                target = min(self.gm.enemies, key=lambda e: (e.cx - px) ** 2 + (e.cy - py) ** 2)
                dx, dy = target.cx - px, target.cy - py
                dist = max(1.0, math.hypot(dx, dy))
            else:
                dx, dy, dist = 1.0, 0.0, 1.0

        ndx, ndy = dx / dist, dy / dist

        count = self.gm.player_stats.projectile_count
        spread_deg = 6 - min(4, self.level)
        dmg = 12 * self.gm.player_stats.attack_power * (1.15 ** (self.level - 1))
        pierce = self.gm.player_stats.pierce

        for i in range(count):
            off = (i - (count - 1) / 2) * math.radians(spread_deg)
            cos_off, sin_off = math.cos(off), math.sin(off)
            rx = ndx * cos_off - ndy * sin_off
            ry = ndx * sin_off + ndy * cos_off
            self.gm.spawn_projectile(rx, ry, 600, dmg, pierce, arcade.color.YELLOW)


# ------------------------------------------------------------
# 追踪短匕：对最近敌人发射可见弹丸
# ------------------------------------------------------------
@register_weapon
class HomingDagger(Weapon):
    NAME = "Homing Dagger"

    def __init__(self, gm, level=1):
        super().__init__(gm, level)
        self.cooldown = 1.6

    def _fire(self):
        if not self.gm.enemies:
            return
        p = self.gm.player
        target = min(self.gm.enemies, key=lambda e: (e.cx - p.cx) ** 2 + (e.cy - p.cy) ** 2)
        dx, dy = target.cx - p.cx, target.cy - p.cy
        dist = max(1.0, math.hypot(dx, dy))
        ndx, ndy = dx / dist, dy / dist
        dmg = 14 * self.gm.player_stats.attack_power * (1.12 ** (self.level - 1))
        pierce = 1 + self.level // 3
        count = 1 + self.level // 2
        for _ in range(count):
            angle = random.uniform(-0.2, 0.2)
            rx = ndx * math.cos(angle) - ndy * math.sin(angle)
            ry = ndx * math.sin(angle) + ndy * math.cos(angle)
            self.gm.spawn_projectile(rx, ry, 480, dmg, pierce, arcade.color.SKY_BLUE)

    # 弹丸可见，无需额外 draw()


# ------------------------------------------------------------
# 环绕之刃：围绕玩家旋转并造成持续伤害（可见蓝色旋转圆环）
# ------------------------------------------------------------
@register_weapon
class OrbitingBlade(Weapon):
    NAME = "Orbiting Blade"

    def __init__(self, gm, level=1):
        super().__init__(gm, level)
        self.cooldown = 0.2 
        self.angle = random.uniform(0, 2 * math.pi)

    def update(self, dt):
        # 只做逻辑：移动角度 + 造成伤害
        self.angle += dt * (1.5 + 0.3 * self.level)
        r = 60 + 15 * self.level
        cx = self.gm.player.cx + math.cos(self.angle) * r
        cy = self.gm.player.cy + math.sin(self.angle) * r
        dmg = 6 * self.gm.player_stats.attack_power * (1.2 ** (self.level - 1))
        size = 10 + self.level * 2
        hit_r2 = (size * 1.2) ** 2
        for e in self.gm.enemies:
            dx, dy = e.cx - cx, e.cy - cy
            if dx * dx + dy * dy <= hit_r2:
                e.hp -= dmg * dt * 4
                if e.hp <= 0:
                    self.gm.score += 1
                    self.gm.add_xp(3)

    def draw(self):
        # 画可见模型
        r = 60 + 15 * self.level
        cx = self.gm.player.cx + math.cos(self.angle) * r
        cy = self.gm.player.cy + math.sin(self.angle) * r
        size = 10 + self.level * 2
        arcade.draw_circle_outline(cx, cy, size, arcade.color.CYAN, 2)


# ------------------------------------------------------------
# 火焰光环：周期性激活的范围伤害（可见橘红色圆环）
# ------------------------------------------------------------
@register_weapon
class FireRing(Weapon):
    NAME = "Fire Ring"

    def __init__(self, gm, level=1):
        super().__init__(gm, level)
        self.cooldown = 4.5     # 间隔
        self.duration = 2.0     # 激活持续
        self.active_timer = 0.0

    def update(self, dt):
        # 逻辑：激活期间对半径内敌人持续伤害；不画
        if self.active_timer > 0:
            self.active_timer -= dt
            r = 100 + 25 * self.level
            dmg = 12 * self.gm.player_stats.attack_power * (1.18 ** (self.level - 1))
            r2 = r * r
            pcx, pcy = self.gm.player.cx, self.gm.player.cy
            for e in self.gm.enemies:
                dx, dy = e.cx - pcx, e.cy - pcy
                if dx * dx + dy * dy <= r2:
                    e.hp -= dmg * dt * 2
                    if e.hp <= 0:
                        self.gm.score += 1
                        self.gm.add_xp(3)
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.active_timer = self.duration
                self.timer = self.cooldown / max(0.1, self.gm.player_stats.attack_tempo)

    def draw(self):
        # 渲染：只在激活时画一个光环
        if self.active_timer > 0:
            r = 100 + 25 * self.level
            arcade.draw_circle_outline(self.gm.player.cx, self.gm.player.cy, r, arcade.color.ORANGE, 3)


# ------------------------------------------------------------
# 自动炮台：在玩家附近落地的炮台周期扫射（炮台有可见紫色圆点）
# ------------------------------------------------------------
@register_weapon
class AutoTurret(Weapon):
    NAME = "Auto Turret"

    def __init__(self, gm, level=1):
        super().__init__(gm, level)
        self.cooldown = 5.0
        self.turrets: List[Dict[str, Any]] = []  # {"x","y","timer","life"}

    def _fire(self):
        # 控制最大炮台数量：2 + floor(level/2)
        if len(self.turrets) >= 2 + self.level // 2:
            return
        px, py = self.gm.player.cx, self.gm.player.cy
        self.turrets.append({
            "x": px + random.uniform(-120, 120),
            "y": py + random.uniform(-120, 120),
            "timer": 0.0,
            "life": 10.0
        })

    def update(self, dt):
        # 逻辑：刷新开火计时、向最近敌人打弹
        super().update(dt)  # 维持落塔间隔
        for t in self.turrets:
            t["life"] -= dt
            if t["life"] <= 0:
                continue
            t["timer"] -= dt
            if t["timer"] <= 0:
                t["timer"] = max(0.15, 0.6 - 0.04 * self.level)
                if self.gm.enemies:
                    e = min(self.gm.enemies, key=lambda e: (e.cx - t["x"]) ** 2 + (e.cy - t["y"]) ** 2)
                    dx, dy = e.cx - t["x"], e.cy - t["y"]
                    d = max(1.0, math.hypot(dx, dy))
                    dmg = 8 * self.gm.player_stats.attack_power * (1.15 ** (self.level - 1))
                    self.gm.spawn_projectile(dx / d, dy / d, 480, dmg, 0, arcade.color.PURPLE)
        # 回收
        self.turrets = [t for t in self.turrets if t["life"] > 0]

    def draw(self):
        # 渲染：把炮台画出来（弹丸本身由 Projectile.draw 可见）
        for t in self.turrets:
            if t["life"] > 0:
                arcade.draw_circle_filled(t["x"], t["y"], 8, arcade.color.PURPLE)
