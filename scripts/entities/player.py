import arcade 

from config import *
from utils import lerp


class Player(arcade.Sprite):
    def __init__(self, path_or_texture=None, scale=1, center_x=0, center_y=0, id=-1, color=(255, 0, 0)):
        super().__init__(path_or_texture, scale, center_x, center_y)
        
        self.id = id
        self.color = color
        
        self.texture = arcade.make_soft_square_texture(
            size=50,
            color=color,
            outer_alpha=255
        )
        
        self.width = PLAYER_WIDTH
        self.height = PLAYER_HEIGHT
        self.target_x = center_x
        self.target_y = center_y

    def set_pos(self, x: float, y: float, snap: bool=False):
        self.target_x = x
        self.target_y = y
        
        dist_sq = (self.target_x - self.center_x) ** 2 + (self.target_y - self.center_y) ** 2
        if snap or dist_sq > 150 ** 2:
            self.center_x = x
            self.center_y = y
    
    def update(self, delta_time=1 / 60):
        """ Обнавление персонажа """
        alpha = min(1.0, 20.0 * delta_time)
        self.center_x = lerp(self.center_x, self.target_x, alpha)
        self.center_y = lerp(self.center_y, self.target_y, alpha)