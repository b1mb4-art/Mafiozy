import arcade

from config import *
from utils import lerp

class Body(arcade.Sprite):
    def __init__(self,  id: int, path_or_texture = None, scale = 1, center_x = 0, center_y = 0, angle = 0, color = (111, 111, 111)):
        super().__init__(path_or_texture, scale, center_x, center_y, angle)
        
        self.id = id
        
        self.texture = arcade.make_soft_square_texture(
            size=50,
            color=color,
            outer_alpha=255
        )
        
        self.width = PLAYER_HEIGHT
        self.height = PLAYER_WIDTH
    
    def set_target(self, x: float, y: float):
        self.target_x = x
        self.target_y = y
        if (self.target_x - self.center_x) ** 2 + (self.target_y - self.center_y) ** 2 > 150 ** 2:
            self.center_x = x
            self.center_y = y

    def update(self, delta_time: float = 1 / 60):
        alpha = min(1.0, 20.0 * delta_time)
        self.center_x = lerp(self.center_x, self.target_x, alpha)
        self.center_y = lerp(self.center_y, self.target_y, alpha)