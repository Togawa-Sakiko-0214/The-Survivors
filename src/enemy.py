import arcade


class Enemy:
    """基础敌人，后续扩展为不同种类敌人，包括精英怪，boss和特殊角色"""
    def __init__(self, x: float, y: float, hp: int = 30, speed: float = 100.0,
                 damage: int = 5, w: int = 22, h: int = 22):
        self.x, self.y = float(x), float(y)
        self.w, self.h = float(w), float(h)
        self.hp = int(hp)
        self.speed = float(speed)
        self.damage = int(damage)

    @property
    def cx(self): return self.x + self.w / 2
    @property
    def cy(self): return self.y + self.h / 2

    def intersects(self, other) -> bool:
        return (self.x < other.x + other.w and self.x + self.w > other.x and
                self.y < other.y + other.h and self.y + self.h > other.y)

    def draw(self):
        arcade.draw_lbwh_rectangle_filled(self.x, self.y, self.w, self.h, arcade.color.BRICK_RED)
