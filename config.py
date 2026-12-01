from utils import ActionKey, WeaponType, WeaponKey

VERSION = '0.1.0'

""" Основные константы """

# Игра
ROUND_OVER_DURATION = 2
GRAVITY = 1.5
ROUND_START_DURATION = 3.0
WINS_TO_WIN = 10

# Экран
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720

# Уровень
TILE_SIZE = 32
STAND_COOLDOWN = 15

# Игрок
PLAYER_WIDTH = TILE_SIZE
PLAYER_HEIGHT = PLAYER_WIDTH * 2
PLAYER_MAX_SPEED_X = 15
PLAYER_MAX_SPEED_Y = 10
PLAYER_ACCELERATION_X = 2
PLAYER_ACCELERATION_Y = GRAVITY
PLAYER_JUMP_SPEED = 25
PLAYER_DIRECTION = {
    ActionKey.LEFT: False,
    ActionKey.RIGHT: False,
    ActionKey.UP: False,
    ActionKey.DOWN: False,
    ActionKey.PICKUP_SEQ: 0,
    ActionKey.SHOOT: False,
    ActionKey.SHOT: 0
}

# Оружие
WEAPON_CONFIG = {
    WeaponType.PISTOL: {
        WeaponKey.SIZE: (16, 8),
        WeaponKey.IS_AUTO: False,
        WeaponKey.NEEDS_PUMP: False,
        WeaponKey.AMMO: 8,
        WeaponKey.COOLDOWN: 0.2,
        WeaponKey.BULLET_SPEED: 30,
        WeaponKey.BULLET_LIFETIME: 2,
        WeaponKey.COLOR: (100, 100, 100),
        WeaponKey.RECOIL: 2,
        WeaponKey.NUMBER_OF_BULLETS: 1
    },
    
    WeaponType.ASSAULT_RIFLE: {
        WeaponKey.SIZE: (32, 10),
        WeaponKey.IS_AUTO: True,
        WeaponKey.NEEDS_PUMP: False,
        WeaponKey.AMMO: 30,
        WeaponKey.COOLDOWN: 0.1,
        WeaponKey.BULLET_SPEED: 40,
        WeaponKey.BULLET_LIFETIME: 1.5,
        WeaponKey.COLOR: (150, 70, 0),
        WeaponKey.RECOIL: 4,
        WeaponKey.NUMBER_OF_BULLETS: 1
    },
    
    WeaponType.RIFLE: {
        WeaponKey.SIZE: (40, 8),
        WeaponKey.IS_AUTO: False,
        WeaponKey.NEEDS_PUMP: True,
        WeaponKey.AMMO: 5,
        WeaponKey.COOLDOWN: 0.5,
        WeaponKey.BULLET_SPEED: 70,
        WeaponKey.BULLET_LIFETIME: 1.5,
        WeaponKey.COLOR: (120, 0, 0),
        WeaponKey.RECOIL: 0,
        WeaponKey.NUMBER_OF_BULLETS: 1,
        WeaponKey.BULLET_SIZE: (40, 3)
    },
    WeaponType.SHOTGUN: {
        WeaponKey.SIZE: (26, 7),
        WeaponKey.IS_AUTO: False,
        WeaponKey.NEEDS_PUMP: True,
        WeaponKey.AMMO: 8,
        WeaponKey.COOLDOWN: 0.1,
        WeaponKey.BULLET_SPEED: 30,
        WeaponKey.BULLET_LIFETIME: 0.8,
        WeaponKey.COLOR: (100, 50, 0),
        WeaponKey.NUMBER_OF_BULLETS: 8,
        WeaponKey.RECOIL: 10,
        WeaponKey.BULLET_SIZE: (3, 2),
    }
}
BULLET_SIZE = (10, 4)