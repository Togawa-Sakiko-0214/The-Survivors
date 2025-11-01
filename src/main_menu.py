import arcade
import json
from pathlib import Path
from pyglet.window import mouse  
from src.game_manager import GameManager

# ---------- 基础设置/游戏界面大小 ----------
W, H = 960, 540
SAVE_DIR = Path("saves")
SLOT_FILES = [SAVE_DIR / f"slot{i}.json" for i in (1, 2, 3)]


# ---------- 通用按钮/主界面的按钮设置 ----------
class Button:
    def __init__(self, text, x, y, w=260, h=42,
                 bg_color=(40, 40, 40), fg_color=arcade.color.WHITE):
        self.text = text
        self.x, self.y = x, y
        self.w, self.h = w, h
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.hover = False

    def contains(self, mx, my):
        return self.x <= mx <= self.x + self.w and self.y <= my <= self.y + self.h

    def draw(self):
        color = (80, 80, 80) if self.hover else self.bg_color
        arcade.draw_lbwh_rectangle_filled(self.x, self.y, self.w, self.h, color)
        arcade.draw_lbwh_rectangle_outline(self.x, self.y, self.w, self.h,
                                           arcade.color.LIGHT_GRAY, border_width=2)
        arcade.draw_text(
            self.text, self.x + self.w / 2, self.y + self.h / 2 - 9,
            self.fg_color, 18, anchor_x="center"
        )


# ---------- 游戏主界面（战斗） ----------
class GameView(arcade.View):
    def __init__(self, slot=None, is_new=True):
        """
        slot: 1/2/3 或 None 
        存档有三个位置 1 2 3
        is_new: True 表示新开一局（不从存档加载）
        """
        super().__init__()
        self.slot = slot
        self.is_new = is_new
        self.manager = GameManager(W, H)

        # 如果来自“加载界面”，为 GM 设置当前存档路径（暂停菜单里的 Save/Load 按钮会根据这个启用）
        if self.slot:
            self.manager.set_current_slot_path(SLOT_FILES[self.slot - 1])

        # 不是新局 -> 直接读取槽位
        if self.slot and not is_new:
            self.manager.load_slot(SLOT_FILES[self.slot - 1])

    def on_draw(self):
        self.clear()
        self.manager.draw()

    def on_update(self, dt):
        self.manager.update(dt)
        # 来自暂停菜单的“Back to Menu”请求
        if getattr(self.manager, "_request_back_to_menu", False):
            self.window.show_view(MainMenuView())

    def on_key_press(self, symbol, modifiers):
        self.manager.on_key_press(symbol, modifiers)

    def on_key_release(self, symbol, modifiers):
        # 按键抬起，移动状态复位
        self.manager.on_key_release(symbol, modifiers)

    def on_mouse_motion(self, x, y, dx, dy):
        self.manager.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        self.manager.on_mouse_press(x, y, button, modifiers)


# ---------- 主菜单 ----------
class MainMenuView(arcade.View):
    def __init__(self):
        super().__init__()
        cx = W // 2 - 130
        base_y = H // 2 + 20
        gap = 56
        self.btn_new = Button("New Game",   cx, base_y)
        self.btn_load = Button("Load Game", cx, base_y - gap)
        self.btn_gallery = Button("Gallery", cx, base_y - 2*gap)
        self.btn_settings = Button("Settings", cx, base_y - 3*gap)
        self.buttons = [self.btn_new, self.btn_load, self.btn_gallery, self.btn_settings]

    def on_draw(self):
        self.clear()
        arcade.draw_text(
            "The Survivors", W // 2, H // 2 + 140,
            arcade.color.SPRING_BUD, 32, anchor_x="center"
        )
        for b in self.buttons:
            b.draw()

    def on_mouse_motion(self, x, y, dx, dy):
        for b in self.buttons:
            b.hover = b.contains(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if button != mouse.LEFT:
            return
        if self.btn_new.contains(x, y):
            self.window.show_view(GameView(is_new=True))
        elif self.btn_load.contains(x, y):
            self.window.show_view(LoadGameView())
        elif self.btn_gallery.contains(x, y):
            self.window.show_view(ComingSoonView("Gallery", "Unlocked characters and weapons will appear here."))
        elif self.btn_settings.contains(x, y):
            self.window.show_view(ComingSoonView("Settings", "Adjust volume, fullscreen, and controls."))


# ---------- 加载界面（选择 1/2/3 槽） ----------
class LoadGameView(arcade.View):
    def __init__(self):
        super().__init__()
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        cx = W // 2 - 190
        base_y = H // 2 + 50
        gap = 56
        self.slot_buttons = []
        for i, path in enumerate(SLOT_FILES, start=1):
            label = self._slot_label(i, path)
            btn = Button(label, cx, base_y - (i - 1) * gap, w=380)
            self.slot_buttons.append((i, path, btn))
        self.btn_back = Button("Back", W // 2 - 80, H // 2 - 150, w=160)

    def _slot_label(self, idx, path):
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                level = data.get("level", 1)
                score = data.get("score", 0)
                return f"Slot {idx} | Lv {level} | Score {score}"
            except Exception:
                return f"Slot {idx} | Corrupted (will overwrite)"
        else:
            return f"Slot {idx} | Empty"

    def on_draw(self):
        self.clear()
        arcade.draw_text(
            "Select Save Slot", W // 2, H // 2 + 140,
            arcade.color.LIGHT_GRAY, 24, anchor_x="center"
        )
        for _, _, btn in self.slot_buttons:
            btn.draw()
        self.btn_back.draw()

    def on_mouse_motion(self, x, y, dx, dy):
        for _, _, btn in self.slot_buttons:
            btn.hover = btn.contains(x, y)
        self.btn_back.hover = self.btn_back.contains(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if button != mouse.LEFT:
            return
        for i, _, btn in self.slot_buttons:
            if btn.contains(x, y):
                path = SLOT_FILES[i - 1]
                is_new = not path.exists()
                self.window.show_view(GameView(slot=i, is_new=is_new))
                return
        if self.btn_back.contains(x, y):
            self.window.show_view(MainMenuView())


# ---------- 占位页面 ----------
class ComingSoonView(arcade.View):
    def __init__(self, title, message):
        super().__init__()
        self.title = title
        self.message = message
        self.btn_back = Button("Back", W // 2 - 90, H // 2 - 40, w=180)

    def on_draw(self):
        self.clear()
        arcade.draw_text(self.title, W // 2, H // 2 + 70,
                         arcade.color.SPRING_BUD, 28, anchor_x="center")
        arcade.draw_text(self.message, W // 2, H // 2 + 25,
                         arcade.color.LIGHT_GRAY, 16, anchor_x="center")
        self.btn_back.draw()

    def on_mouse_motion(self, x, y, dx, dy):
        self.btn_back.hover = self.btn_back.contains(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if button == mouse.LEFT and self.btn_back.contains(x, y):
            self.window.show_view(MainMenuView())


# ---------- 应用入口 ----------
class App(arcade.Window):
    def __init__(self):
        super().__init__(W, H, "Survivors (Menu)")
        arcade.set_background_color(arcade.color.DARK_SLATE_GRAY)

    def setup(self):
        self.show_view(MainMenuView())
