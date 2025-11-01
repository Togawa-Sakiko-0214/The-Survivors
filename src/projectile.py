import arcade


class Projectile:
    """子弹 / 投射体。"""
    def __init__(self, x: float, y: float, dx: float, dy: float, speed: float,
                 damage: float, pierce: int = 0, ttl: float = 2.0,
                 color=arcade.color.YELLOW):
        self.x, self.y = float(x), float(y)
        self.w, self.h = 8.0, 8.0
        self.vx = float(dx) * float(speed)
        self.vy = float(dy) * float(speed)
        self.damage = float(damage)
        self.pierce = int(pierce)
        self.ttl = float(ttl)
        self.alive = True
        self.color = color

    @property
    def cx(self): return self.x + self.w / 2
    @property
    def cy(self): return self.y + self.h / 2

    def update(self, dt: float):
        if not self.alive:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.ttl -= dt
        if self.ttl <= 0:
            self.alive = False

    def intersects(self, other) -> bool:
        return (self.x < other.x + other.w and self.x + self.w > other.x and
                self.y < other.y + other.h and self.y + self.h > other.y)

    def draw(self):
        arcade.draw_lbwh_rectangle_filled(self.x, self.y, self.w, self.h, self.color)
