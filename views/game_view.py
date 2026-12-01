import arcade
import math

from net import Client
from utils import PacketKey, ActionKey, WeaponType, disconnect_lobby, MatchState
from scripts import Player, Level, Bullet, Weapon, Body
from .result_view import ResultView

from config import *

class GameView(arcade.View):
    def __init__(self, window = None, background_color = None):
        super().__init__(window, background_color)
        self.background_color = (55, 55, 55)
        self.countdown_text = arcade.Text(
            text="",
            x=SCREEN_WIDTH // 2,
            y=SCREEN_HEIGHT // 2 + 60,
            color=arcade.color.YELLOW,
            font_size=72,
            bold=True,
            anchor_x="center",
            anchor_y="center"
        )

        self.client: Client = self.window.client
        self.id = self.client.player_id
        
        self.current_level_name = ""
        self.level = Level()
        
        self.all_players = dict()
        self.player_sprites = arcade.SpriteList()
        self.load_players()
        self.action = PLAYER_DIRECTION.copy()

        self.weapon_id = 0
        self.weapon_sprites = arcade.SpriteList()
        self.all_weapons = {}
        self.delet_weapons = list()
        
        self.bullet_sprites = arcade.SpriteList()
        self.all_bullets = {}
        self.delet_bullets = list()
        
        self.body_sprites = arcade.SpriteList()
        self.all_bodies = dict()
        self.delet_bodies = list()
    
    def on_draw(self):
        """ Цикл отрисовки """
        self.clear()
        
        self.level.get_drawing_sprites().draw()        
        self.body_sprites.draw()
        self.player_sprites.draw()
        self.weapon_sprites.draw()
        self.bullet_sprites.draw()
        
        _, match_state, timer = self.client.get_players_info()
        if match_state == MatchState.ROUND_START:
            seconds_left = max(1, math.ceil(timer))
            self.countdown_text.text = str(seconds_left)
            self.countdown_text.draw()
    
    def on_update(self, delta_time):
        """ Основной цикл игры """
        if self.client.kill or self.client.disconnect_reason:
            reason = self.client.disconnect_reason or "Отключено от сервера"
            disconnect_lobby(self.window)
            from .main_menu import MainMenu
            self.window.show_view(MainMenu(error_message=reason))
            return

        _, match_state, _ = self.client.get_players_info()
        if match_state == MatchState.GAME_OVER:
            self.window.show_view(ResultView())
            return
        
        if self.current_level_name != self.client.current_level_name:
            self.current_level_name = self.client.current_level_name
            self.load_level()
        
        self.update_player()
        self.update_weapons()
        self.update_bullets()
        self.update_bodies()
        
        self.remove_bullet()
        self.remove_weapon()
        self.remove_body()
        
        self.player_sprites.update()
        self.body_sprites.update()
        self.weapon_sprites.update()
        
        self.client.set_player_action(self.action)
        
    def on_key_press(self, key, modifiers):
        """ Обработка нажатых клавишь """
        if key == arcade.key.ESCAPE:
            self.action = PLAYER_DIRECTION.copy()
            self.client.set_player_action(self.action)
            from .pause_view import PauseView

            pause_view = PauseView(game_view=self)
            self.window.show_view(pause_view)
            return
        
        if key == arcade.key.A:
            self.action[ActionKey.LEFT] = True
        if key == arcade.key.D:
            self.action[ActionKey.RIGHT] = True
        if key == arcade.key.W:
            self.action[ActionKey.UP] = True
        if key == arcade.key.S:
            self.action[ActionKey.DOWN] = True
        
        if key == arcade.key.V:
            self.action[ActionKey.SHOT] += 1
            self.action[ActionKey.SHOOT] = True
        if key == arcade.key.C:
            self.action[ActionKey.PICKUP_SEQ] += 1
    
    def on_key_release(self, key, modifiers):
        """ Обработка отжатых клавиш """
        if key == arcade.key.A:
            self.action[ActionKey.LEFT] = False
        if key == arcade.key.D:
            self.action[ActionKey.RIGHT] = False
        if key == arcade.key.W:
            self.action[ActionKey.UP] = False
        if key == arcade.key.S:
            self.action[ActionKey.DOWN] = False
        
        if key == arcade.key.V:
            self.action[ActionKey.SHOOT] = False
        
    def load_players(self):
        for pid, client_player in self.client.all_players.items():
            if pid == self.id:
                color = (0, 0, 255)
            else:
                color = (255, 0, 0)
            player = Player(id=pid, color=color)
            player.set_pos(client_player[PacketKey.X], client_player[PacketKey.Y])
            self.player_sprites.append(player)
            self.all_players[pid] = player
    
    def update_player(self):
        players_data, _, _ = self.client.get_players_info()

        for pid, player in players_data.items():
            if not player.get(PacketKey.IS_ALIVE):
                if self.all_players[pid] in self.player_sprites:
                    self.all_players[pid].remove_from_sprite_lists()
                continue
            just_respawned = self.all_players[pid] not in self.player_sprites
            if just_respawned:
                self.player_sprites.append(self.all_players[pid])
            
            self.all_players[pid].set_pos(
                x=players_data[pid][PacketKey.X],
                y=players_data[pid][PacketKey.Y],
                snap=just_respawned
            )

    def update_bodies(self):
        body_data = self.client.get_bodies_info()
                
        for bid, body in body_data.items():
            if bid not in self.all_bodies:
                self.create_body(body.get(PacketKey.X), body.get(PacketKey.Y), bid)
        
        for bid, body in self.all_bodies.items():
            if bid not in body_data:
                self.delet_bodies.append(self.all_bodies[bid])
            else:
                body.set_target(body_data[bid].get(PacketKey.X), body_data[bid].get(PacketKey.Y))
    
    def create_body(self, x: float, y: float, id: int):
        sprite = Body(center_x=x, center_y=y, id=id)
        self.all_bodies[id] = sprite
        self.body_sprites.append(sprite)
    
    def remove_body(self):
        for sprite in self.delet_bodies:
            self.all_bodies.pop(sprite.id)
            sprite.remove_from_sprite_lists()
        self.delet_bodies.clear()

    def update_weapons(self):
        weapon_data = self.client.get_weapons_info()
        
        for wid, weapon in weapon_data.items():
            if wid not in self.all_weapons:
                self.create_weapon(weapon.get(PacketKey.X), weapon.get(PacketKey.Y), wid, weapon.get(PacketKey.WEAPON_TYPE))
        
        for wid, weapon in self.all_weapons.items():
            if wid not in weapon_data:
                self.delet_weapons.append(self.all_weapons[wid])
            else:
                weapon.set_target(weapon_data[wid].get(PacketKey.X), weapon_data[wid].get(PacketKey.Y))

    def create_weapon(self, x: float, y: float, id: int, weapon_type: WeaponType=None):
        if not weapon_type:
            return
        
        sprite = Weapon(id, weapon_type, center_x=x, center_y=y)
        self.all_weapons[id] = sprite
        self.weapon_sprites.append(sprite)
    
    def remove_weapon(self):
        for sprite in self.delet_weapons:
            self.all_weapons.pop(sprite.weapon_id)
            sprite.remove_from_sprite_lists()
        self.delet_weapons.clear()

    def update_bullets(self):
        bullet_data = self.client.get_bullets_info()
        
        for bid, bullet in bullet_data.items():
            if bid not in self.all_bullets:
                self.create_bullet(
                    bullet.get(PacketKey.X, 0),
                    bullet.get(PacketKey.Y, 0),
                    bid
                )
        
        for bid, bullet in self.all_bullets.items():
            if bid not in bullet_data:
                self.delet_bullets.append(bullet)
            else:
                bullet.center_x = bullet_data[bid].get(PacketKey.X, 0)
                bullet.center_y = bullet_data[bid].get(PacketKey.Y, 0)
    
    def create_bullet(self, x: float, y: float, id: int):
        sprite = Bullet(id, x, y)
        self.all_bullets[id] = sprite
        self.bullet_sprites.append(sprite)
    
    def remove_bullet(self):
        for sprite in self.delet_bullets:
            self.all_bullets.pop(sprite.bullet_id)
            sprite.remove_from_sprite_lists()
        self.delet_bullets.clear()

    def load_level(self):
        self.level.set_level_name(self.current_level_name)
        self.level.setup_level()
