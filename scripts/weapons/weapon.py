import arcade

from config import *
from utils import WeaponKey


class Weapon(arcade.Sprite):
    def __init__(self, weapon_id: int, weapon_type, path_or_texture=None, scale=1, center_x=0, center_y=0, angle=0):
        super().__init__(path_or_texture, scale, center_x, center_y, angle)
        
        self.weapon_id = weapon_id
        
        self.texture = arcade.make_soft_square_texture(
            10,
            WEAPON_CONFIG[weapon_type][WeaponKey.COLOR],
            outer_alpha=255
        )
        self.width, self.height = WEAPON_CONFIG[weapon_type][WeaponKey.SIZE]