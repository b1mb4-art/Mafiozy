from enum import StrEnum

class MatchState(StrEnum):
    """ Константы состояния матча """
    LOBBY = 'lobby'             # Лобби
    ROUND_START = 'round_start' # Отчет 5 сек и загрузка новой локации
    PLAYING = 'playing'         # Сам раунд
    ROUND_OVER = "round_over"   # пауза 3 сек после гибели предпоследнего игрока, чтобы показать, кто выиграл раунд, начислить очки и затем перезагрузить карту для следующего раунда.
    GAME_OVER = 'game_over'     # Подсчет итогов игры


class RequestType(StrEnum):
    """ Константы для типа запроса """
    CONNECT = 'connect'
    DISCONNECT = 'disconnect'
    ID = 'id'
    MOVE = 'move'
    INFO = 'info'
    MESSAGE = 'message'
    START_GAME = 'start_game'
    READY = 'ready'
    HOST_LEFT = "host_left"
    RETURN_LOBBY = "return_lobby"


class PacketKey(StrEnum):
    """ Константы для ключей """
    REQUEST = 'request'
    TICK = 'tick'
    LAST_SEEN = 'last_seen'
    MESSAGE = 'message'
    TIMER = "timer"
    
    ID = 'id'
    HOST = "host"
    READY = 'ready'
    ACTION = 'action'
    PLAYERS = 'players'
    BODIES = 'bodies'
    X = 'x'
    Y = 'y'
    SPRITE = 'sprite'
    ENGINE = "engine"
    FACING = "facing"
    IS_ALIVE = "is_alive"
    WINS = 'wins'  # Количество побед
    LAST_PICKUP_SEQ = "last_pickup_seq"
    LAST_SHOT = 'last_shot'

    STATE = 'state'
    LEVEL_NAME = "level_name"
    STAND_ID = "stand_id"

    WEAPONS = 'weapons'
    WEAPON_ID = 'weapon_id'
    WEAPON_TYPE = 'weapon_type'
    IS_AUTO = 'is_auto'
    BULLETS = 'bullets'
    BULLET_LIFE_TIME = 'bullet_life_time'
    SPEED = "speed"
    AMMO = 'ammo'
    OWNER_ID = 'owner_id'
    COOLDOWN = 'cooldown'
    IS_CHAMBERED = 'is_chambered'    
    NEEDS_PUMP = "needs_pump"

class SpriteType(StrEnum):
    WEAPON_STAND = 'weapon_stand'
    SPAWN = 'spawn'


class WeaponType(StrEnum):
    PISTOL = "pistol"
    SHOTGUN = 'shotgun'
    ASSAULT_RIFLE = "assault_rifle"
    RIFLE = "rifle"


class WeaponKey(StrEnum):
    SIZE = 'size'
    IS_AUTO = "is_auto"
    AMMO = "ammo"
    COOLDOWN = "cooldown"
    BULLET_SPEED = "bullet_speed"
    BULLET_LIFETIME = "bullet_lifetime"
    COLOR = 'color'
    NUMBER_OF_BULLETS = 'number of bullets'
    BULLET_SIZE = 'bullet_size'
    RECOIL = 'recoil'
    NEEDS_PUMP = "needs_pump"


class ActionKey(StrEnum):
    LEFT = "left"
    RIGHT = 'right'
    UP = 'up'
    DOWN = 'down'
    SHOT = 'shot'
    SHOOT = 'shoot'
    PICKUP_SEQ = 'pickup_seq'
    