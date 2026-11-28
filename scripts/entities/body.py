import arcade

from config import *

class Body(arcade.Sprite):
    def __init__(self,  id: int, path_or_texture = None, scale = 1, center_x = 0, center_y = 0, angle = 0, color = (111, 111, 111)):
        super().__init__(path_or_texture, scale, center_x, center_y, angle)
        
        self.id = id
        
        self.texture = self.texture = arcade.make_soft_square_texture(
            size=50,
            color=color,
            outer_alpha=255
        )
        
        self.width = PLAYER_HEIGHT
        self.height = PLAYER_WIDTH