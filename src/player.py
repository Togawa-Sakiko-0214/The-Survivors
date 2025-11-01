import arcade


class Player:
    """玩家对象（位置、血量、受伤、基础属性）。"""
    def __init__(self, x: float, y: float, stats):
        # 这里的 x,y 表示左下角坐标（与碰撞和移动逻辑一致）
        self.x, self.y = float(x), float(y)
        self.w, self.h = 26.0, 26.0
        self.stats = stats
        self.max_hp = stats.max_hp
        self.hp = float(self.max_hp)
        self.move_speed = stats.move_speed

    @property
    def cx(self): return self.x + self.w / 2
    @property
    def cy(self): return self.y + self.h / 2

    def update(self, dt: float):
        """回血等持续效果。"""
        if self.stats.hp_regen > 0 and self.hp < self.max_hp:
            self.hp = min(self.max_hp, self.hp + self.stats.hp_regen * dt)

    def take_damage(self, amount: float):
        """受到伤害，怪的攻击力减去角色防御力为实际伤害数值"""
        real = max(1.0, amount - self.stats.defense)
        self.hp = max(0.0, self.hp - real)

    def intersects(self, other) -> bool:
        return (self.x < other.x + other.w and self.x + self.w > other.x and
                self.y < other.y + other.h and self.y + self.h > other.y)

    def draw(self):
        arcade.draw_lbwh_rectangle_filled(self.x, self.y, self.w, self.h, arcade.color.SPRING_GREEN)
