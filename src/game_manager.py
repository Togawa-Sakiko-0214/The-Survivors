from __future__ import annotations
import json, math, random
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Optional

import arcade
from pyglet.window import mouse

from src.player_stats import PlayerStats
from src.upgrade_system import UpgradeSystem, UpgradeOption
from src.weapon import WEAPON_REGISTRY, BasicRifle, Weapon
from src.player import Player
from src.enemy import Enemy
from src.projectile import Projectile
from src.ui import UIHud


class _Button:
    def __init__(self, text: str, x: float, y: float, w: float = 220, h: float = 40,
                 bg=(40, 40, 40), fg=arcade.color.WHITE):
        self.text, self.x, self.y, self.w, self.h = text, x, y, w, h
        self.bg, self.fg = bg, fg
        self.hover = False
        self.disabled = False

    def contains(self, mx, my) -> bool:
        return self.x <= mx <= self.x + self.w and self.y <= my <= self.y + self.h

    def draw(self):
        color = (80, 80, 80) if self.hover else self.bg
        if self.disabled:
            color = (60, 60, 60)
        arcade.draw_lbwh_rectangle_filled(self.x, self.y, self.w, self.h, color)
        arcade.draw_lbwh_rectangle_outline(self.x, self.y, self.w, self.h, arcade.color.LIGHT_GRAY, 2)
        arcade.draw_text(self.text, self.x + self.w/2, self.y + self.h/2 - 9,
                         self.fg if not self.disabled else arcade.color.GRAY, 18, anchor_x="center")


class GameManager:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h

        # —— 玩家 / 属性 ——
        self.player_stats = PlayerStats()
        if hasattr(self.player_stats, 'recalc_all'):
            self.player_stats.recalc_all()
        self.player = Player(w / 2, h / 2, self.player_stats)

        # —— 输入状态 ——
        self._keys = set()
        self.mouse_pos: Tuple[float, float] = (w / 2, h / 2)

        # —— 武器 ——
        self.base_weapon: Weapon = BasicRifle(self, level=1)
        self.weapons: List[Weapon] = []
        self.max_weapon_slots = 6
        self._all_weapon_names = [n for n in WEAPON_REGISTRY if n != "Basic Rifle"]

        # —— 敌人 / 子弹 ——
        self.enemies: List[Enemy] = []
        self.projectiles: List[Projectile] = []

        # —— 进度 / 计时 ——
        self.elapsed = 0.0
        self.spawn_timer = 0.0
        self.score = 0

        self.level = 1
        self.xp = 0
        self.xp_to_next = 20
        self._recalc_xp_needed()

        # —— 升级系统 ——
        self.upgrade = UpgradeSystem(self)
        self.choosing = False
        self.choices: List[UpgradeOption] = []

        # —— 暂停 / 游戏结束 / UI —— 
        self.paused = False
        self.game_over = False
        self._request_back_to_menu = False  

        self._build_pause_ui()
        self._build_gameover_ui()
        self.hud = UIHud(w, h)

        # —— 存档路径（用于暂停面板 Save/Load） ——
        self._current_slot_path: Optional[Path] = None

    # ---------- 外部可设置 ----------
    def set_current_slot_path(self, p: Path):
        self._current_slot_path = p

    # ---------- HUD ----------
    def _update_hud(self):
        hp_ratio = 0 if self.player.max_hp <= 0 else self.player.hp / self.player.max_hp
        xp_ratio = 0 if self.xp_to_next <= 0 else self.xp / self.xp_to_next
        self.hud.update(
            score=self.score,
            hp_ratio=hp_ratio,
            xp_ratio=xp_ratio,
            level=self.level,
            time_left=max(0, int(600 - self.elapsed)),  # 游戏时间设置，初始设为了10分钟
            highscore={"best_score": 0},
        )

    # ---------- 敌人 / 掉落 ----------
    def _spawn_enemy_wave(self, dt: float):
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return
        self.spawn_timer = max(0.15, 1.6 - self.elapsed * 0.02)
        # 在屏幕四周随机生成
        side = random.choice(["l", "r", "t", "b"])
        margin = 24
        if side == "l":
            x, y = -margin, random.uniform(0, self.h)
        elif side == "r":
            x, y = self.w + margin, random.uniform(0, self.h)
        elif side == "t":
            x, y = random.uniform(0, self.w), self.h + margin
        else:
            x, y = random.uniform(0, self.w), -margin

        hp = 20 + int(self.elapsed * 0.5)
        spd = 90 + self.elapsed * 0.4
        dmg = 5 + self.level // 2
        self.enemies.append(Enemy(x, y, hp=hp, speed=spd, damage=dmg))

    # ---------- 经验 / 升级 ----------
    def _recalc_xp_needed(self):
        self.xp_to_next = int(20 + (self.level - 1) * (15 + 5 * (self.level - 1) * 0.6))

    def add_xp(self, amount: int):
        amount = int(amount * self.player_stats.economy_xp_mult)
        self.xp += amount
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self._recalc_xp_needed()
            self._enter_upgrade()

    def _enter_upgrade(self):
        self.choosing = True
        self.choices = self.upgrade.roll_choices(3)

    def _apply_choice(self, idx: int):
        if not self.choosing or idx < 0 or idx >= len(self.choices):
            return
        opt = self.choices[idx]
        # 1) 执行选项定义的 apply
        opt.apply_fn(self)
        # 2) 统一重算派生值
        if hasattr(self.player_stats, "recalc_all"):
            self.player_stats.recalc_all()
        # 3) 同步到玩家上限
        self.player.max_hp = self.player_stats.max_hp
        self.player.hp = min(self.player.hp, self.player_stats.max_hp)
        # 4) 关闭选择
        self.choosing = False
        self.choices = []

    # ---------- 武器 / 子弹 ----------
    def add_weapon(self, name: str, level: int = 1):
        if name not in WEAPON_REGISTRY:
            return False
        if len(self.weapons) >= self.max_weapon_slots:
            return False
        cls = WEAPON_REGISTRY[name]
        self.weapons.append(cls(self, level=max(1, min(7, level))))
        return True

    def all_unlockable_weapon_names(self) -> List[str]:
        owned = {w.NAME for w in self.weapons}
        return [n for n in self._all_weapon_names if n not in owned]

    def spawn_projectile(self, ndx: float, ndy: float, speed: float,
                         damage: float, pierce: int, color):
        """从玩家中心发射一个可见弹丸。"""
        px, py = self.player.cx, self.player.cy
        self.projectiles.append(
            Projectile(px - 4, py - 4, ndx, ndy, speed, damage, pierce, color=color)
        )

    # ---------- 存档 ----------
    def save_slot(self, path: Path):
        try:
            data = {
                "saved_at": datetime.now().isoformat(timespec="seconds"),
                "level": self.level,
                "score": self.score,
                "player": {"hp": self.player.hp, "stats_levels": self.player_stats.levels},
                "weapons": [{"name": w.NAME, "level": w.level} for w in self.weapons],
            }
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def load_slot(self, path: Path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return
        self.level = int(data.get("level", 1))
        self.score = int(data.get("score", 0))
        self.xp = 0
        self._recalc_xp_needed()

        # 读取升级等级
        stats_lv = data.get("player", {}).get("stats_levels", {})
        self.player_stats.levels.clear()
        for k, v in stats_lv.items():
            for _ in range(int(v)):
                self.player_stats.add_level(k)

        if hasattr(self.player_stats, "recalc_all"):
            self.player_stats.recalc_all()

        self.player.max_hp = self.player_stats.max_hp
        hp = float(data.get("player", {}).get("hp", self.player_stats.max_hp))
        self.player.hp = max(0.0, min(hp, self.player_stats.max_hp))

        self.weapons.clear()
        for wdata in data.get("weapons", []):
            name = wdata.get("name")
            lvl = int(wdata.get("level", 1))
            if name in WEAPON_REGISTRY and name != "Basic Rifle":
                self.add_weapon(name, level=max(1, min(7, lvl)))

        self.enemies.clear()
        self.projectiles.clear()
        self.elapsed = 0.0
        self.spawn_timer = 0.0
        self.choosing = False
        self.paused = False
        self.game_over = False

    # ---------- 暂停 / 游戏结束 UI ----------
    def _build_pause_ui(self):
        cx = self.w // 2 - 110
        base_y = self.h // 2 + 40
        gap = 56
        self._pu_panel = (self.w // 2 - 160, self.h // 2 - 140, 320, 260)
        self.btn_resume = _Button("Resume", cx, base_y)
        self.btn_save = _Button("Save", cx, base_y - gap)
        self.btn_load = _Button("Load", cx, base_y - 2 * gap)
        self.btn_back_menu = _Button("Back to Menu", cx, base_y - 3 * gap)
        self._pause_buttons = [self.btn_resume, self.btn_save, self.btn_load, self.btn_back_menu]

    def _build_gameover_ui(self):
        cx = self.w // 2 - 90
        base_y = self.h // 2 - 70
        self._gm_panel = (self.w // 2 - 200, self.h // 2 - 120, 400, 220)
        self.btn_gm_back = _Button("Back to Menu", cx, base_y)

    # ---------- 输入 ----------
    def on_key_press(self, symbol, modifiers=0):
        if self.game_over:
            if symbol in (arcade.key.ENTER, arcade.key.RETURN, arcade.key.ESCAPE):
                self._request_back_to_menu = True
            return

        if self.choosing:
            if symbol in (arcade.key.KEY_1, arcade.key.NUM_1):
                self._apply_choice(0); return
            if symbol in (arcade.key.KEY_2, arcade.key.NUM_2):
                self._apply_choice(1); return
            if symbol in (arcade.key.KEY_3, arcade.key.NUM_3):
                self._apply_choice(2); return

        if symbol == arcade.key.ESCAPE:
            self.paused = not self.paused
            return

        if symbol in (arcade.key.W, arcade.key.UP):
            self._keys.add("up")
        if symbol in (arcade.key.S, arcade.key.DOWN):
            self._keys.add("down")
        if symbol in (arcade.key.A, arcade.key.LEFT):
            self._keys.add("left")
        if symbol in (arcade.key.D, arcade.key.RIGHT):
            self._keys.add("right")

    def on_key_release(self, symbol, modifiers=0):
        if symbol in (arcade.key.W, arcade.key.UP):
            self._keys.discard("up")
        if symbol in (arcade.key.S, arcade.key.DOWN):
            self._keys.discard("down")
        if symbol in (arcade.key.A, arcade.key.LEFT):
            self._keys.discard("left")
        if symbol in (arcade.key.D, arcade.key.RIGHT):
            self._keys.discard("right")

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse_pos = (x, y)
        if self.paused:
            for b in self._pause_buttons:
                b.hover = b.contains(x, y)
        if self.game_over:
            self.btn_gm_back.hover = self.btn_gm_back.contains(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if button != mouse.LEFT:
            return
        if self.choosing and self.choices:
            for i, rect in enumerate(self._choice_rects()):
                x0, y0, w, h = rect
                if x0 <= x <= x0 + w and y0 <= y <= y0 + h:
                    self._apply_choice(i)
                    return

        if self.paused:
            if self.btn_resume.contains(x, y):
                self.paused = False
                return
            if self.btn_save.contains(x, y) and self._current_slot_path:
                self.save_slot(self._current_slot_path)
                self.paused = False
                return
            if self.btn_load.contains(x, y) and self._current_slot_path and self._current_slot_path.exists():
                self.load_slot(self._current_slot_path)
                self.paused = False
                return
            if self.btn_back_menu.contains(x, y):
                self._request_back_to_menu = True
                return

        if self.game_over and self.btn_gm_back.contains(x, y):
            self._request_back_to_menu = True

    # ---------- 主循环 ----------
    def update(self, dt: float):
        if self.game_over or self.choosing or self.paused:
            return

        self.elapsed += dt
        self._spawn_enemy_wave(dt)

        move_x = ("right" in self._keys) - ("left" in self._keys)
        move_y = ("up" in self._keys) - ("down" in self._keys)
        if move_x or move_y:
            d = math.hypot(move_x, move_y)
            if d > 0:
                vx = move_x / d * self.player_stats.move_speed
                vy = move_y / d * self.player_stats.move_speed
                self.player.x = max(0, min(self.w - self.player.w, self.player.x + vx * dt))
                self.player.y = max(0, min(self.h - self.player.h, self.player.y + vy * dt))

        self.player.update(dt)

        # 武器更新
        self.base_weapon.update(dt)
        for w in self.weapons:
            w.update(dt)

        for p in self.projectiles:
            p.update(dt)
        self.projectiles = [p for p in self.projectiles if p.alive]

        for e in self.enemies:
            dx, dy = self.player.cx - e.cx, self.player.cy - e.cy
            d = max(1.0, math.hypot(dx, dy))
            e.x += (dx / d) * e.speed * dt
            e.y += (dy / d) * e.speed * dt

        # 子弹 ↔ 敌人
        for p in list(self.projectiles):
            for e in list(self.enemies):
                if p.alive and e.hp > 0 and p.intersects(e):
                    e.hp -= p.damage
                    if e.hp <= 0:
                        self.score += 10
                        self.add_xp(5)
                    if p.pierce > 0:
                        p.pierce -= 1
                    else:
                        p.alive = False

        # 敌人 ↔ 玩家
        for e in self.enemies:
            if e.hp > 0 and self.player.intersects(e):
                self.player.take_damage(e.damage * dt * 0.9)
                if self.player.hp <= 0:
                    self._on_player_death()
                    break

        self.enemies = [e for e in self.enemies if e.hp > 0]
        self._update_hud()

    def _on_player_death(self):
        self.game_over = True
        self.paused = False
        self.choosing = False

    # ---------- 绘制 ----------
    def draw(self):
        arcade.draw_lbwh_rectangle_filled(0, 0, self.w, self.h, (24, 24, 26))
        self.player.draw()
        for e in self.enemies:
            e.draw()
        for p in self.projectiles:
            p.draw()

        # 武器可视化
        self.base_weapon.draw()
        for w in self.weapons:
            w.draw()

        self.hud.draw()

        if self.choosing and self.choices:
            self._draw_levelup_overlay()
        if self.paused:
            self._draw_pause_overlay()
        if self.game_over:
            self._draw_gameover_overlay()

    # —— 升级面板 —— 
    def _choice_rects(self):
        w, h = 260, 120
        gap = 22
        total_w = w * 3 + gap * 2
        x0 = (self.w - total_w) // 2
        y0 = self.h // 2 - h // 2
        return [(x0 + i * (w + gap), y0, w, h) for i in range(3)]

    def _draw_levelup_overlay(self):
        arcade.draw_lbwh_rectangle_filled(0, 0, self.w, self.h, (0, 0, 0, 180))
        for (x, y, w, h), opt in zip(self._choice_rects(), self.choices):
            arcade.draw_lbwh_rectangle_filled(x, y, w, h, (60, 60, 62, 230))
            arcade.draw_lbwh_rectangle_outline(x, y, w, h, arcade.color.LIGHT_GRAY, 2)
            arcade.draw_text(opt.name, x + 12, y + h - 32, arcade.color.SPRING_BUD, 18)
            arcade.draw_text(opt.desc, x + 12, y + h - 60, arcade.color.WHITE, 12)
        arcade.draw_text("Choose an upgrade (1/2/3 or click)",
                         self.w // 2, self.h // 2 + 90, arcade.color.GOLD, 16, anchor_x="center")

    # —— 暂停面板 —— 
    def _draw_pause_overlay(self):
        arcade.draw_lbwh_rectangle_filled(0, 0, self.w, self.h, (0, 0, 0, 190))
        px, py, pw, ph = self._pu_panel
        arcade.draw_lbwh_rectangle_filled(px, py, pw, ph, (32, 32, 36, 230))
        arcade.draw_lbwh_rectangle_outline(px, py, pw, ph, arcade.color.LIGHT_GRAY, 2)
        arcade.draw_text("PAUSED", self.w // 2, py + ph - 46, arcade.color.SPRING_BUD, 26, anchor_x="center")

        has_slot = self._current_slot_path is not None
        has_loadable = has_slot and self._current_slot_path.exists()
        self.btn_save.disabled = not has_slot
        self.btn_load.disabled = not has_loadable

        for b in self._pause_buttons:
            b.draw()

    # —— 结束面板 —— 
    def _draw_gameover_overlay(self):
        arcade.draw_lbwh_rectangle_filled(0, 0, self.w, self.h, (0, 0, 0, 190))
        px, py, pw, ph = self._gm_panel
        arcade.draw_lbwh_rectangle_filled(px, py, pw, ph, (40, 20, 20, 230))
        arcade.draw_lbwh_rectangle_outline(px, py, pw, ph, arcade.color.LIGHT_GRAY, 2)
        arcade.draw_text("GAME OVER", self.w // 2, py + ph - 52, arcade.color.SALMON, 26, anchor_x="center")
        arcade.draw_text(f"Score: {self.score}   Level: {self.level}",
                         self.w // 2, py + ph - 90, arcade.color.WHITE, 16, anchor_x="center")
        self.btn_gm_back.draw()
