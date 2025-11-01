import arcade

class UIHud:

    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        # 仅存储要显示的值
        self._score = 0
        self._hp_pct = 100
        self._xp_pct = 0
        self._level = 1
        self._time_left = 0
        self._best_score = 0

    def update(self, hp_ratio: float, xp_ratio: float, level: int, score: int, time_left: int, highscore: dict):
        # 防止 NaN / 负值
        self._hp_pct = max(0, min(100, int(hp_ratio * 100)))
        self._xp_pct = max(0, min(100, int(xp_ratio * 100)))
        self._level = int(level)
        self._score = int(score)
        self._time_left = max(0, int(time_left))
        self._best_score = int(highscore.get("best_score", 0))

    def draw(self):
        # 顶部信息
        arcade.draw_text(f"Score: {self._score}", 10, self.h - 28, arcade.color.WHITE, 14)
        arcade.draw_text(f"HP: {self._hp_pct}%", 10, self.h - 48, arcade.color.WHITE, 14)
        arcade.draw_text(f"LV {self._level} | XP: {self._xp_pct}%", 10, self.h - 68, arcade.color.WHITE, 14)
        arcade.draw_text(f"Time Left: {self._time_left}s", 10, self.h - 88, arcade.color.WHITE, 14)
        arcade.draw_text(f"Best: {self._best_score}", self.w - 180, self.h - 28, arcade.color.LIGHT_GRAY, 14)
