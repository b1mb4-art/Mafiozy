import arcade
import socket
import time
import threading
import json
import random

from utils import receive_data, send_data, PacketKey, RequestType, MatchState, WeaponType, ActionKey, WeaponKey
from config import *
from scripts import Level

class Server:
    def __init__(self, addr: tuple[str, int] = ('0.0.0.0', 12345), tickrate=30):
        self.host, self.port = addr
        self.kill = False
        
        # матч
        self.state = MatchState.LOBBY
        self.level_names = ["level_1", "level_2", "level_3", "level_4", "level_5", "level_6"]
        self.current_level_name = random.choice(self.level_names)
        self.level = Level(is_server=True)
        self.collide_sprites = arcade.SpriteList(use_spatial_hash=True, lazy=True)
        self.spawn_sprites = arcade.SpriteList(use_spatial_hash=True, lazy=True)
        
        self.weapon_stands = {}
        self.weapon_stand_sprites = arcade.SpriteList(use_spatial_hash=True, lazy=True)
        
        # Тикрейт
        self.tickrate = tickrate
        self.tickrate_duration = 1 / self.tickrate
        self.current_tick = 0
        self.round_timer = 0
        self.is_get_prize = False
        
        # клиент
        self.host_id = -1
        self.client_timeout = 5.0
        self.clients = dict()
        self.next_id = 0
        self.bodies = dict()  # Трупы игроков
        self.net_body_id = 0
        
        self.next_weapon_id = 0
        self.weapons = {}
        self.delet_weapons: list[int] = list()
        self.next_bullet_id = 0
        self.bullets = {}
        self.delet_bullets: list[int] = list()

        # AF_INET — IPv4, SOCK_DGRAM — UDP
        self.lock = threading.Lock()
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.settimeout(0.5)
    
    def receive_loop(self):
        """ Цикл получения данных от клиентов и обработка их """

        while not self.kill:
            try:
                # Инфа от клиента
                data, addr = receive_data(self.server_socket)

                # Игнорируем пакет, если прислали не JSON-объект (словарь)
                if not isinstance(data, dict):
                    continue

                req = data.get(PacketKey.REQUEST)  # Тип запроса от клиента
                
                # Обработка запроса
                with self.lock:
                    if req == RequestType.CONNECT:
                        self.add_client(addr, data.get(PacketKey.HOST))
                    
                    # Обновление последнего контакта
                    if addr not in self.clients:
                        continue
                    else:
                        self.clients[addr][PacketKey.LAST_SEEN] = time.time()

                    if req == RequestType.DISCONNECT:
                        self.remove_client(addr)

                    if req == RequestType.MESSAGE:
                        ...
                    
                    if req == RequestType.RETURN_LOBBY:
                        self.return_lobby(addr)
                    
                    if req == RequestType.READY:
                        self.player_ready(addr, data.get(PacketKey.READY))
                    
                    if req == RequestType.START_GAME:
                        self.start_match(addr)
                    
                    if req == RequestType.MOVE:
                        action = data.get(PacketKey.ACTION)
                        if isinstance(action, dict):
                            self.clients[addr][PacketKey.ACTION] = action
                        
                
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            except socket.timeout:
                continue 
            except OSError:
                break
    
    def send_loop(self):
        # Засекаем высокоточное время для контроля стабильного тикрейта
        next_tick_time = time.perf_counter()
        
        try:
            while not self.kill:
                now_wall = time.time()
                
                with self.lock:
                    # Отчистка клиентов, которые аварийно отключились
                    for addr in list(self.clients.keys()):
                        last_seen = self.clients[addr][PacketKey.LAST_SEEN]
                        if now_wall - last_seen > self.client_timeout:
                            self.remove_client(addr)
                            
                    self.on_update(self.tickrate_duration)

                    packet = self.prepare_packet()
                    
                    for addr in self.clients:
                        send_data(self.server_socket, addr, packet)
                
                # Работа с тикрейтом
                next_tick_time += self.tickrate_duration
                self.current_tick += 1
                sleep_time = next_tick_time - time.perf_counter()
                if sleep_time > 0:
                    time.sleep(sleep_time)
                else:
                    # Тик занял больше времени, чем положено — сбрасываем таймер на текущее время
                    next_tick_time = time.perf_counter()

        except KeyboardInterrupt:
            print("\n Остановка сервера...")
            self.close()
        finally:
            self.kill = True
            self.server_socket.close()
    
    def start(self):
        """Главный цикл сервера """

        self.thread_receive = threading.Thread(target=self.receive_loop, daemon=True)
        self.thread_receive.start()
        self.thread_send = threading.Thread(target=self.send_loop, daemon=True)
        self.thread_send.start()
        print(f"UDP сервер запущен на {self.host}:{self.port} ({self.tickrate} TPS)")

    def return_lobby(self, addr: tuple[str, int]):
        if self.state == MatchState.GAME_OVER and self.clients[addr].get(PacketKey.HOST):
            for client in self.clients.values():
                client[PacketKey.WINS] = 0
                client[PacketKey.IS_ALIVE] = True
                client[PacketKey.READY] = False
                client[PacketKey.X] = 0
                client[PacketKey.Y] = 0
                client[PacketKey.ACTION] = PLAYER_DIRECTION.copy()
                client[PacketKey.SPRITE].center_x = 0
                client[PacketKey.SPRITE].center_y = 0
                client[PacketKey.SPRITE].change_x = 0
                client[PacketKey.SPRITE].change_y = 0
                client[PacketKey.FACING] = 1
                client[PacketKey.WEAPON_ID] = None
                client[PacketKey.LAST_PICKUP_SEQ] = 0
                client[PacketKey.LAST_SHOT] = 0
            self.state = MatchState.LOBBY
            print("Хост вернул, всех в лобби")

    def add_client(self, addr: tuple[str, int], is_host: bool=False):
        """ Добавляет нового клиента в список """
        if len(self.clients) >= 4 or self.state != MatchState.LOBBY:
            return
        
        if addr in self.clients:
            reply = {
                PacketKey.REQUEST: RequestType.CONNECT,
                PacketKey.ID: self.clients[addr][PacketKey.ID],
                PacketKey.MESSAGE: f"Добро пожаловать на сервер твой ID:{self.clients[addr][PacketKey.ID]}"
            }
            print(f"Клиент уже есть на сервере, его ID:{self.clients[addr][PacketKey.ID]}, IP:{addr}")
        else:
            # Добавление клиента на сервер
            x = 128 * self.next_id
            y = 128
            sprite = self.create_server_player_hitbox(x, y)
            engine = self.create_server_player_engine(sprite)
            self.clients[addr] = {
                PacketKey.ID: self.next_id,  # ID игрока
                PacketKey.HOST: is_host,  # Является ли хоостом лобби
                PacketKey.READY: False,
                PacketKey.X: x,
                PacketKey.Y: y,
                PacketKey.ACTION: PLAYER_DIRECTION.copy(),
                PacketKey.SPRITE: sprite,
                PacketKey.ENGINE: engine,
                PacketKey.FACING: 1,
                PacketKey.IS_ALIVE: True,
                PacketKey.WEAPON_ID: None,
                PacketKey.LAST_PICKUP_SEQ: 0,
                PacketKey.LAST_SHOT: 0,
                PacketKey.WINS: 0,
                PacketKey.LAST_SEEN: time.time()  # Последний раз видели
            }
            # Ответ клиенту
            reply = {
                PacketKey.REQUEST: RequestType.CONNECT,
                PacketKey.ID: self.next_id,
                PacketKey.MESSAGE: f"Добро пожаловать на сервер твой ID:{self.next_id}"
            }
            
            # (На всякий) Записываем ID хоста отдельно
            if is_host:
                self.host_id = self.next_id

            print(f"Добавлен клиент с ID:{self.next_id}, IP:{addr}")
            self.next_id += 1

        send_data(
            self.server_socket,
            addr,
            reply
        )
    
    def remove_client(self, addr: tuple[str, int]):
        """ Убирает клиента из списка """
        removed = self.clients.pop(addr, None)
        if removed:
            print(f"Клиент ID:{removed[PacketKey.ID]} отключился (IP:{addr})")
            
            if removed[PacketKey.HOST]:
                packet = {
                    PacketKey.REQUEST: RequestType.HOST_LEFT,
                    PacketKey.MESSAGE: "Host покинул матч"
                }
                for client_addr in list(self.clients.keys()):
                    send_data(self.server_socket, client_addr, packet)
                self.close()
    
    def close(self):
        if not self.kill:
            self.kill = True
            # Оповещаем всех подключенных игроков перед закрытием сокета
            packet = {
                PacketKey.REQUEST: RequestType.HOST_LEFT,
                PacketKey.MESSAGE: "Хост закрыл лобби"
            }
            with self.lock:
                for client_addr in list(self.clients.keys()):
                    send_data(self.server_socket, client_addr, packet)

            try:
                self.server_socket.close()
            except OSError:
                pass
            print("Сервер закрыт")
      
    def player_ready(self, addr: tuple[str, int],  ready: bool):
        if self.state == MatchState.LOBBY:
            self.clients[addr][PacketKey.READY] = bool(ready)
            print(f"Клиент ID:{self.clients[addr].get(PacketKey.ID)} изменил готовность на {ready}")
    
    def start_match(self, addr: tuple[str, int]):
        if self.clients[addr].get(PacketKey.HOST):
            num_clients = len(list(self.clients.keys()))
            num_ready = 0
            
            # Количество готовых игроков
            for client in self.clients.values():
                if client.get(PacketKey.READY):
                    num_ready += 1
            
            if num_ready == num_clients and num_clients >= 2:
                self.state = MatchState.ROUND_START
                self.new_round()

                print("Матч запущен")
            elif num_clients < 2:
                send_data(
                    self.server_socket,
                    addr,
                    {
                        PacketKey.REQUEST: RequestType.MESSAGE,
                        PacketKey.MESSAGE: f"Не достаточно игроков в лобби"
                    }
                )
            else:
                send_data(
                    self.server_socket,
                    addr,
                    {
                        PacketKey.REQUEST: RequestType.MESSAGE,
                        PacketKey.MESSAGE: f"Не все игроки готовы ({num_ready}/{num_clients})"
                    }
                )
                print(f"Не все игроки готовы ({num_ready}/{num_clients})")
    
    def create_server_player_hitbox(self, x: float, y: float) -> arcade.Sprite:
        sprite = arcade.Sprite(center_x=x, center_y=y)
        sprite.texture = arcade.make_soft_square_texture(
            size=50,
            color=(0, 0, 0, 0),
            outer_alpha=255
        )
        sprite.width = PLAYER_WIDTH
        sprite.height = PLAYER_HEIGHT
        sprite.sync_hit_box_to_texture()
        
        return sprite

    def create_server_player_engine(self, player_sprite: arcade.Sprite) -> arcade.PhysicsEnginePlatformer:
        engine = arcade.PhysicsEnginePlatformer(
            player_sprite=player_sprite,
            walls=self.collide_sprites,
            gravity_constant=PLAYER_ACCELERATION_Y
        )
        return engine

    def on_update(self, delta_time):
        """ Цикл игры """
        if self.state not in (MatchState.PLAYING, MatchState.ROUND_OVER, MatchState.ROUND_START):
            return
        if self.state == MatchState.ROUND_START:
            self.round_timer += self.tickrate_duration
            if self.round_timer >= ROUND_START_DURATION:
                self.round_timer = 0
                self.state = MatchState.PLAYING
                print("Раунд начался")
            return
        if self.state == MatchState.ROUND_OVER:
            self.round_timer += self.tickrate_duration
        if self.state != MatchState.ROUND_OVER:
            self.round_timer = 0
        
        counter_alive = 0  # Счетчик живых игроков
        alive_client_addr = None
        for client_addr, player in self.clients.items():
            if player.get(PacketKey.IS_ALIVE):
                counter_alive += 1
                alive_client_addr = client_addr
                
                self.update_player(player)
                self.handle_pickup_weapon(player)
                self.handle_shoot(player)

        if counter_alive <= 1 and self.state == MatchState.PLAYING:
            print("Раунд закончился")
            self.state = MatchState.ROUND_OVER
        
        for stand in self.weapon_stands.values():
            self.update_stand(stand)
        
        for weapon in self.weapons.values():
            self.update_weapon(weapon)
        
        for bullet in self.bullets.values():
            self.update_bullet(bullet)
        
        for body in self.bodies.values():
            self.update_body(body)
        
        self.remove_objects()
        
        if self.state == MatchState.ROUND_OVER:
            # Добавляем очко, если игрок живой
            if self.round_timer > 1.5 and alive_client_addr is not None and not self.is_get_prize:
                self.clients[alive_client_addr][PacketKey.WINS] += 1
                self.is_get_prize = True
            if self.round_timer > ROUND_OVER_DURATION:
                has_winner = False
                for client in self.clients.values():
                    if client.get(PacketKey.WINS) >= WINS_TO_WIN:
                        print("Игра закончилась")
                        has_winner = True
                        self.clear_objects()
                        break                
                if has_winner:
                    self.state = MatchState.GAME_OVER
                else:
                    self.new_round()
    
    def load_weapon_stands(self):
        """ Создание стенда с оружием """
        for sprite in list(self.weapon_stand_sprites):
            if sprite.id in self.weapon_stands:
                continue
            
            self.weapon_stands[sprite.id] = {
                PacketKey.ID: sprite.id,
                PacketKey.X: sprite.center_x,
                PacketKey.Y: sprite.center_y,
                PacketKey.WEAPON_ID: None,
                PacketKey.COOLDOWN: 0,
                PacketKey.SPRITE: sprite
            }
            self.create_weapon(stand=self.weapon_stands[sprite.id], weapon_type=random.choice(list(WEAPON_CONFIG.keys())))
    
    def update_stand(self, stand: dict):
        """ Создает оружие спустя отрезок времени """
        if stand[PacketKey.WEAPON_ID] is not None:
            if self.weapons[stand[PacketKey.WEAPON_ID]][PacketKey.STAND_ID] is None:
                stand[PacketKey.WEAPON_ID] = None
                stand[PacketKey.COOLDOWN] = STAND_COOLDOWN
        elif stand[PacketKey.WEAPON_ID] is None:
            if stand[PacketKey.COOLDOWN] > 0:
                stand[PacketKey.COOLDOWN] -= self.tickrate_duration
            else:
                stand[PacketKey.COOLDOWN] = 0
                self.create_weapon(stand=stand, weapon_type=random.choice(list(WEAPON_CONFIG.keys())))
   
    def create_weapon(self, stand: dict=None, center_x=0, center_y=0, weapon_type: WeaponType=None):
        """ Создает оружие на стенде или по координатам """
        if weapon_type is None:
            return

        self.next_weapon_id += 1
        if stand:
            x, y = stand.get(PacketKey.X), stand.get(PacketKey.Y)
            stand_id = stand.get(PacketKey.ID)
            stand[PacketKey.WEAPON_ID] = self.next_weapon_id
        else:
            x, y = center_x, center_y
            stand_id = None

        w_config = WEAPON_CONFIG[weapon_type]

        sprite = arcade.Sprite(center_x=x, center_y=y)
        sprite.texture = arcade.make_soft_square_texture(
            size=50,
            color=(0, 0, 255),
            outer_alpha=255
        )
        sprite.width, sprite.height = w_config[WeaponKey.SIZE]
        sprite.sync_hit_box_to_texture()
        
        engine = arcade.PhysicsEnginePlatformer(
            sprite,
            walls=self.collide_sprites,
            gravity_constant=GRAVITY
        )

        weapon = {
            PacketKey.ID: self.next_weapon_id,
            PacketKey.X: x,
            PacketKey.Y: y,
            PacketKey.IS_AUTO: w_config[WeaponKey.IS_AUTO],
            PacketKey.NEEDS_PUMP: w_config[WeaponKey.NEEDS_PUMP],
            PacketKey.IS_CHAMBERED: True,
            PacketKey.WEAPON_TYPE: weapon_type,
            PacketKey.OWNER_ID: None,
            PacketKey.AMMO: w_config[WeaponKey.AMMO],
            PacketKey.SPRITE: sprite,
            PacketKey.ENGINE: engine,
            PacketKey.COOLDOWN: 0,
            PacketKey.FACING: 1,
            PacketKey.STAND_ID: stand_id
        }
        
        self.weapons[self.next_weapon_id] = weapon

    def update_weapon(self, weapon: dict):
        """ Обновление положение оружия """
        weapon_sprite: arcade.Sprite = weapon.get(PacketKey.SPRITE)
        player_id = weapon.get(PacketKey.OWNER_ID)
        
        if player_id is not None:
            c = 0
            for player in self.clients.values():
                if player_id == player.get(PacketKey.ID):
                    weapon[PacketKey.FACING] = player.get(PacketKey.FACING)
                    weapon_sprite.center_x = player.get(PacketKey.SPRITE).center_x + 10 * weapon.get(PacketKey.FACING)
                    weapon_sprite.center_y = player.get(PacketKey.SPRITE).center_y
                    c += 1
                    break
            if c == 0:
                weapon[PacketKey.OWNER_ID] = None
        elif weapon[PacketKey.STAND_ID] is not None:
            return
        else:
            # Оружие лежит или летит по земле — работает физика и трение
                weapon_sprite.change_x *= 0.85
                if abs(weapon_sprite.change_x) < 0.2:
                    weapon_sprite.change_x = 0
                old_x = weapon_sprite.center_x
                old_y = weapon_sprite.center_y
                weapon.get(PacketKey.ENGINE).update()
                if old_x == weapon_sprite.center_x:
                    weapon_sprite.change_x = 0
                if old_y == weapon_sprite.center_y:
                    weapon_sprite.change_y = 0
                if weapon[PacketKey.AMMO] == 0 and weapon_sprite.change_x == 0 and weapon_sprite.change_y == 0:
                    self.delet_weapons.append(weapon[PacketKey.ID])
        
        weapon[PacketKey.COOLDOWN] -= self.tickrate_duration
        if weapon[PacketKey.COOLDOWN] <= 0:
            weapon[PacketKey.COOLDOWN] = 0
        weapon[PacketKey.X] = weapon_sprite.center_x
        weapon[PacketKey.Y] = weapon_sprite.center_y
    
    def remove_weapon(self, weapon: dict):
        if weapon[PacketKey.ID] in self.weapons:
            self.weapons.pop(weapon[PacketKey.ID])

    def update_bullet(self, bullet: dict):
        """ Обновление положения пули """
        bullet_sprite: arcade.Sprite = bullet.get(PacketKey.SPRITE)
        player_id = bullet.get(PacketKey.OWNER_ID)
        
        if bullet.get(PacketKey.BULLET_LIFE_TIME, 0) <= 0:
            self.delet_bullets.append(bullet[PacketKey.ID])
        else:
            bullet[PacketKey.BULLET_LIFE_TIME] -= self.tickrate_duration
        
        bullet_sprite.change_x = bullet.get(PacketKey.SPEED) * bullet.get(PacketKey.FACING, -1)
        old_x = bullet_sprite.center_x
        bullet[PacketKey.ENGINE].update()
        if old_x == bullet_sprite.center_x:
            if bullet[PacketKey.ID] not in self.delet_bullets:
                self.delet_bullets.append(bullet[PacketKey.ID])
        
        if arcade.check_for_collision_with_list(bullet_sprite, self.collide_sprites):
            self.delet_bullets.append(bullet[PacketKey.ID])
            return
        
        for client in self.clients.values():
            if not client.get(PacketKey.IS_ALIVE):
                continue

            player_sprite: arcade.Sprite = client.get(PacketKey.SPRITE)
            
            # Небольшая заглушка, потом все игроки должны умирать от любой пули
            if client.get(PacketKey.ID) == bullet.get(PacketKey.OWNER_ID):
                continue
            
            if arcade.check_for_collision(bullet_sprite, player_sprite):
                # Убить игрока
                self.kill_player(client, bullet.get(PacketKey.FACING))
                self.delet_bullets.append(bullet.get(PacketKey.ID))
                break
        
        bullet[PacketKey.X] = bullet_sprite.center_x
        bullet[PacketKey.Y] = bullet_sprite.center_y

    def create_bullet(self, x: float, y: float, direction: int, player_id: int, speed: int, lifetime, size: tuple[int, int]):
        sprite = arcade.Sprite(center_x=x, center_y=y)
        sprite.texture = arcade.make_soft_square_texture(
            size=10,
            color=(0, 0, 255),
            outer_alpha=255
        )
        sprite.width, sprite.height = size
        sprite.sync_hit_box_to_texture()
        
        engine = arcade.PhysicsEnginePlatformer(
            sprite,
            walls=None,
            gravity_constant=0
        )
        
        bullet = {
            PacketKey.ID: self.next_bullet_id,
            PacketKey.X: x,
            PacketKey.Y: y,
            PacketKey.OWNER_ID: player_id,
            PacketKey.SPRITE: sprite,
            PacketKey.FACING: direction,
            PacketKey.ENGINE: engine,
            PacketKey.SPEED: speed,
            PacketKey.BULLET_LIFE_TIME: lifetime
        }
        self.bullets[bullet[PacketKey.ID]] = bullet
        self.next_bullet_id += 1
    
    def remove_bullet(self, bullet):
        if bullet[PacketKey.ID] in self.bullets:
            self.bullets.pop(bullet[PacketKey.ID])

    def update_player(self, player: dict):
        """ Обновление положениея игрока и его действий """
        player_sprite: arcade.Sprite = player.get(PacketKey.SPRITE)
        engine: arcade.PhysicsEnginePlatformer = player.get(PacketKey.ENGINE)
        
        self.move_player(player)
        self.on_jump(player)

        old_x = player_sprite.center_x
        engine.update()
        if old_x == player_sprite.center_x:
            player_sprite.change_x = 0
        
        # Новый координаты
        player[PacketKey.X] = player_sprite.center_x
        player[PacketKey.Y] = player_sprite.center_y
        
        if player_sprite.center_y <= -300:
            self.kill_player(player)
        
    def move_player(self, player: dict):
        action = player.get(PacketKey.ACTION)
        player_sprite: arcade.Sprite = player.get(PacketKey.SPRITE)
        acceleration = 0
        
        if action[ActionKey.LEFT]:
            acceleration = -PLAYER_ACCELERATION_X
            player[PacketKey.FACING] = -1
        elif action[ActionKey.RIGHT]:
            acceleration = PLAYER_ACCELERATION_X
            player[PacketKey.FACING] = 1
        
        # Скорость с ускорением
        player_sprite.change_x += acceleration
        if acceleration:
            if player_sprite.change_x >= PLAYER_MAX_SPEED_X:
                player_sprite.change_x = PLAYER_MAX_SPEED_X
            if player_sprite.change_x <= -PLAYER_MAX_SPEED_X:
                player_sprite.change_x = -PLAYER_MAX_SPEED_X
        else:
            if player_sprite.change_x > 0:
                if (player_sprite.change_x - PLAYER_ACCELERATION_X) <= 0:
                    player_sprite.change_x = 0
                else:
                    player_sprite.change_x -= PLAYER_ACCELERATION_X
            elif player_sprite.change_x < 0:
                if (player_sprite.change_x + PLAYER_ACCELERATION_X) >= 0:
                    player_sprite.change_x = 0
                else:
                    player_sprite.change_x += PLAYER_ACCELERATION_X
        
    def kill_player(self, player: dict, kill_dir: int=0):
        """ Убийство игрока, спавн трупа """
        print(f"Игрок {player.get(PacketKey.ID)} убит")
        player[PacketKey.IS_ALIVE] = False
        if player.get(PacketKey.WEAPON_ID) is not None:
            self.weapons[player.get(PacketKey.WEAPON_ID)][PacketKey.OWNER_ID] = None
            player[PacketKey.WEAPON_ID] = None
        sprite: arcade.Sprite = player.get(PacketKey.SPRITE)
        self.create_body(
            sprite.center_x,
            sprite.center_y,
            player.get(PacketKey.ID),
            kill_dir,
            sprite.change_x,
            sprite.change_y
        )

    def handle_pickup_weapon(self, player: dict):
        """ Подбор оружия игроком """
        action: dict = player.get(PacketKey.ACTION, {})
        seq = action.get(ActionKey.PICKUP_SEQ, 0)
        
        if seq <= player.get(PacketKey.LAST_PICKUP_SEQ, 0):
            return

        player[PacketKey.LAST_PICKUP_SEQ] = seq
        
        current_weapon_id = player.get(PacketKey.WEAPON_ID)
        
        # Скинуть
        if current_weapon_id is not None and current_weapon_id in self.weapons:
            weapon = self.weapons[current_weapon_id]
            weapon[PacketKey.OWNER_ID] = None
            weapon[PacketKey.SPRITE].change_x = (10 + abs(player[PacketKey.SPRITE].change_x)) * player[PacketKey.FACING]
            weapon[PacketKey.SPRITE].change_y = 6
            weapon[PacketKey.COOLDOWN] = 0
            player[PacketKey.WEAPON_ID] = None
            return

        # Поднять
        for weapon_id, weapon in self.weapons.items():
            if weapon[PacketKey.OWNER_ID] is None:
                if arcade.check_for_collision(weapon.get(PacketKey.SPRITE), player.get(PacketKey.SPRITE)):
                    player[PacketKey.WEAPON_ID] = weapon_id
                    weapon[PacketKey.OWNER_ID] = player.get(PacketKey.ID)
                    weapon[PacketKey.COOLDOWN] = 0.2
                    weapon[PacketKey.STAND_ID] = None
                    break

    def handle_shoot(self, player: dict):
        """ Стрельба """
        if player.get(PacketKey.WEAPON_ID) is None:
            player[PacketKey.LAST_SHOT] = player.get(PacketKey.ACTION, {}).get(ActionKey.SHOT, 0)
            return
        
        action: dict = player.get(PacketKey.ACTION, {})
        seq = action.get(ActionKey.SHOT, 0)
        weapon = self.weapons[player.get(PacketKey.WEAPON_ID)]
        
        if seq <= player.get(PacketKey.LAST_SHOT, 0) and not weapon[PacketKey.IS_AUTO]:
            return
        elif not action.get(ActionKey.SHOOT) and weapon[PacketKey.IS_AUTO]:
            return
        
        player[PacketKey.LAST_SHOT] = seq
        
        if weapon[PacketKey.COOLDOWN] > 0:
            return
        
        if weapon.get(PacketKey.NEEDS_PUMP) and not weapon.get(PacketKey.IS_CHAMBERED, True):
            weapon[PacketKey.IS_CHAMBERED] = True
            weapon[PacketKey.COOLDOWN] = WEAPON_CONFIG[weapon[PacketKey.WEAPON_TYPE]][WeaponKey.COOLDOWN]
            return
        
        if weapon.get(PacketKey.AMMO) <= 0:
            # Щелчек
            ...
            return
        
        recoil = WEAPON_CONFIG[weapon[PacketKey.WEAPON_TYPE]].get(WeaponKey.RECOIL, 0)
        for i_ in range(WEAPON_CONFIG[weapon[PacketKey.WEAPON_TYPE]].get(WeaponKey.NUMBER_OF_BULLETS, 1)):
            self.create_bullet(
                x=weapon[PacketKey.SPRITE].center_x,
                y=random.randint(int(weapon[PacketKey.SPRITE].center_y - recoil), int(weapon[PacketKey.SPRITE].center_y + recoil)),
                direction=player.get(PacketKey.FACING),
                player_id=player.get(PacketKey.ID),
                speed=WEAPON_CONFIG[weapon[PacketKey.WEAPON_TYPE]][WeaponKey.BULLET_SPEED],
                lifetime=WEAPON_CONFIG[weapon[PacketKey.WEAPON_TYPE]][WeaponKey.BULLET_LIFETIME],
                size=WEAPON_CONFIG[weapon[PacketKey.WEAPON_TYPE]].get(WeaponKey.BULLET_SIZE, BULLET_SIZE)
            )
        weapon[PacketKey.COOLDOWN] = WEAPON_CONFIG[weapon[PacketKey.WEAPON_TYPE]][WeaponKey.COOLDOWN]
        weapon[PacketKey.AMMO] -= 1
        
        if weapon[PacketKey.NEEDS_PUMP]:
            weapon[PacketKey.IS_CHAMBERED] = False

    def on_jump(self, player: dict):
        action = player.get(PacketKey.ACTION)
        player_sprite: arcade.Sprite = player.get(PacketKey.SPRITE)
        engine: arcade.PhysicsEnginePlatformer = player.get(PacketKey.ENGINE)

        if action.get(ActionKey.UP) and engine.can_jump():
            engine.jump(PLAYER_JUMP_SPEED)

        if not action.get(ActionKey.UP) and player_sprite.change_y > 0:
            player_sprite.change_y *= 0.6

    def update_body(self, body: dict):
        body_sprite: arcade.Sprite = body.get(PacketKey.SPRITE)
        engine: arcade.PhysicsEnginePlatformer = body.get(PacketKey.ENGINE)
        
        if body_sprite.change_x > 0:
            if (body_sprite.change_x - PLAYER_ACCELERATION_X) <= 0:
                body_sprite.change_x = 0
            else:
                body_sprite.change_x -= PLAYER_ACCELERATION_X
        elif body_sprite.change_x < 0:
            if (body_sprite.change_x + PLAYER_ACCELERATION_X) >= 0:
                body_sprite.change_x = 0
            else:
                body_sprite.change_x += PLAYER_ACCELERATION_X
        
        old_x, old_y = body_sprite.center_x, body_sprite.center_y
        engine.update()
        if old_x == body_sprite.center_x:
            body_sprite.change_x = 0
        if old_y == body_sprite.center_y:
            body_sprite.change_y = 0
        
        body[PacketKey.X] = body_sprite.center_x
        body[PacketKey.Y] = body_sprite.center_y

    def create_body(self, x: float, y: float, player_id: int, bullet_dir: int=-1, player_speed_x: int=0, player_speed_y: int=0):
        sprite = arcade.Sprite(center_x=x, center_y=y)
        sprite.texture = arcade.make_soft_square_texture(
            size=10,
            color=(0, 0, 255),
            outer_alpha=255
        )
        sprite.width = PLAYER_HEIGHT
        sprite.height = PLAYER_WIDTH
        sprite.sync_hit_box_to_texture()

        sprite.change_x = player_speed_x + bullet_dir * 10
        if player_speed_y:
            sprite.change_y = player_speed_y
        else:
            sprite.change_y = 10
        engine = arcade.PhysicsEnginePlatformer(
            sprite,
            walls=self.collide_sprites,
            gravity_constant=GRAVITY
        )
        
        body = {
            PacketKey.ID: self.net_body_id,
            PacketKey.X: sprite.center_x,
            PacketKey.Y: sprite.center_y,
            PacketKey.OWNER_ID: player_id,
            PacketKey.ENGINE: engine,
            PacketKey.SPRITE: sprite
        }
        self.bodies[self.net_body_id] = body
        self.net_body_id += 1

    def players_on_spawns(self):
        c = 0
        for client in self.clients.values():
            sprite: arcade.Sprite = client.get(PacketKey.SPRITE)
            engine: arcade.PhysicsEnginePlatformer = client.get(PacketKey.ENGINE)
            spawn: arcade.Sprite = self.spawn_sprites[c]
            
            sprite.center_x = spawn.center_x
            sprite.center_y = spawn.center_y
            
            client[PacketKey.X] = sprite.center_x
            client[PacketKey.Y] = sprite.center_y

            engine.walls = self.collide_sprites
            c += 1     
    
    def load_level(self):
        self.current_level_name = random.choice(self.level_names)
        self.level.set_level_name(self.current_level_name)
        self.level.setup_level()
        self.collide_sprites = self.level.get_collide_sprites()
        self.spawn_sprites = self.level.get_spawn_sprites()
        self.weapon_stand_sprites = self.level.get_weapon_stand_sprites()
        self.load_weapon_stands()
        self.players_on_spawns()
    
    def new_round(self):
        """ Загружает новый раунд """
        print("Новый раунд")
        self.clear_objects()
        self.state = MatchState.ROUND_START
        self.round_timer = 0
        self.is_get_prize = False
        self.load_level()
        
        for player in self.clients.values():
            player[PacketKey.IS_ALIVE] = True
            sprite: arcade.Sprite = player[PacketKey.SPRITE]
            sprite.change_x = 0
            sprite.change_y = 0
    
    def prepare_packet(self) -> dict:
        players_data = {}
        for client in self.clients.values():
            pid = str(client[PacketKey.ID])
            players_data[pid] = {
                PacketKey.READY: client.get(PacketKey.READY),
                PacketKey.HOST: client.get(PacketKey.HOST),
                PacketKey.X: client.get(PacketKey.X),
                PacketKey.Y: client.get(PacketKey.Y),
                PacketKey.FACING: client.get(PacketKey.FACING),
                PacketKey.IS_ALIVE: client.get(PacketKey.IS_ALIVE),
                PacketKey.WINS: client.get(PacketKey.WINS, 0)
            }
        
        body_data = dict()
        for body in self.bodies.values():
            bid = str(body[PacketKey.ID])
            body_data[bid] = {
                PacketKey.X: body.get(PacketKey.X),
                PacketKey.Y: body.get(PacketKey.Y),
                PacketKey.OWNER_ID: body.get(PacketKey.OWNER_ID)
            }
        
        weapons_data = {}
        for weapon in self.weapons.values():
            wid = str(weapon[PacketKey.ID])
            weapons_data[wid] = {
                PacketKey.X: weapon.get(PacketKey.X),
                PacketKey.Y: weapon.get(PacketKey.Y),
                PacketKey.WEAPON_TYPE: weapon.get(PacketKey.WEAPON_TYPE)
            }
        
        bullet_data = dict()
        for bullet in self.bullets.values():
            bid = str(bullet[PacketKey.ID])
            bullet_data[bid] = {
                PacketKey.X: bullet.get(PacketKey.X),
                PacketKey.Y: bullet.get(PacketKey.Y),
            }

        packet = {
            PacketKey.REQUEST: RequestType.INFO,
            PacketKey.TICK: self.current_tick,
            PacketKey.STATE: self.state,
            PacketKey.TIMER: round(max(0.0, ROUND_START_DURATION - self.round_timer), 1),
            PacketKey.LEVEL_NAME: self.current_level_name,
            PacketKey.PLAYERS: players_data,
            PacketKey.WEAPONS: weapons_data,
            PacketKey.BULLETS: bullet_data,
            PacketKey.BODIES: body_data,
        }
        return packet

    def remove_objects(self):
        for obj_id in self.delet_weapons:
            self.remove_weapon(self.weapons[obj_id])
        for obj_id in self.delet_bullets:
            self.remove_bullet(self.bullets[obj_id])
        
        self.delet_bullets.clear()
        self.delet_weapons.clear()

    def clear_objects(self):
        self.weapons.clear()
        for player in self.clients.values():
            player[PacketKey.WEAPON_ID] = None
        self.bodies.clear()
        self.bullets.clear()
        self.weapon_stands.clear()
        self.collide_sprites.clear()
        self.weapon_stand_sprites.clear()

if __name__ == "__main__":
    server = Server()
    
    server.start()
    