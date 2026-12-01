import arcade
import arcade.gui as gui

from config import *
from net import Client
from utils import disconnect_lobby, PacketKey, MatchState
from .main_menu import MainMenu

class ResultView(arcade.View):
    """
    Запускается во время MatchState.GAME_OVER\n
    Показывает результат матча\n(Пока только количество побед и победителя)\n
    Можно выйти из лобби, либо по команде хоста вернуться в лобби
    """
    def __init__(self, window = None, background_color=None):
        super().__init__(window, background_color)
        
        self.client: Client = self.window.client
        self.is_host = self.client.host

        self.manager = gui.UIManager()
        self.anchor = gui.UIAnchorLayout()
        self.box = gui.UIBoxLayout(vertical=True, space_between=14)
        
        self.setup_ui()
        self.anchor.add(self.box)
        self.manager.add(self.anchor)
        
    def setup_ui(self):
        self.winner_label = gui.UILabel(
            text="МАТЧ ОКОНЧЕН",
            font_size=28,
            bold=True,
            text_color=arcade.color.YELLOW
        )
        self.box.add(self.winner_label)
        self.scoreboard_label = gui.UILabel(
            text="                                                                    ",
            font_size=18,
            multiline=True,
            width=500,
            align="center"
        )
        self.box.add(self.scoreboard_label)

        if self.is_host:
            btn_lobby = gui.UIFlatButton(text="Вернуться в лобби", width=240)
            btn_lobby.on_click = self.on_return_lobby
            self.box.add(btn_lobby)
        else:
            wait_label = gui.UILabel(
                text="Ожидание решения хоста...",
                font_size=14,
                text_color=arcade.color.LIGHT_GRAY
            )
            self.box.add(wait_label)

        btn_leave = gui.UIFlatButton(text="Выйти в меню", width=240)
        btn_leave.on_click = self.on_leave_lobby
        self.box.add(btn_leave)
    
    def on_show_view(self):
        self.window.background_color = arcade.color.DARK_SLATE_BLUE
        self.manager.enable()

    def on_hide_view(self):
        self.manager.disable()

    def on_draw(self):
        self.clear()
        self.manager.draw()
    
    def on_update(self, delta_time: float):
        if self.client.kill or self.client.disconnect_reason:
            reason = self.client.disconnect_reason or "Хост закрыл лобби"
            disconnect_lobby(self.window)
            from .main_menu import MainMenu
            self.window.show_view(MainMenu(error_message=reason))
            return

        players, match_state, _ = self.client.get_players_info()
        if players:
            # Сортируем игроков по убыванию побед
            sorted_players = sorted(
                players.items(),
                key=lambda item: item[1].get(PacketKey.WINS, 0),
                reverse=True
            )
            best_pid, best_info = sorted_players[0]
            if best_pid == self.client.player_id:
                you_win = " (Вы!)"
            else: you_win = ""

            self.winner_label.text = f"ПОБЕДИТЕЛЬ: Игрок #{best_pid}{you_win}"

            lines = ["Итоги матча:\n"]
            for pid, info in sorted_players:
                you_mark = " (Вы)" if pid == self.client.player_id else ""
                wins = info.get(PacketKey.WINS, 0)
                lines.append(f"Игрок #{pid}{you_mark} — побед: {wins}")

            new_board = "\n".join(lines)
            if self.scoreboard_label.text != new_board:
                self.scoreboard_label.text = new_board

        if match_state == MatchState.LOBBY:
            from .lobby_view import LobbyView
            self.window.show_view(LobbyView(is_host=self.is_host))

    def on_return_lobby(self, event):
        if self.is_host:
            self.client.return_to_lobby()

    def on_leave_lobby(self, event):
        disconnect_lobby(self.window)
        self.window.show_view(MainMenu())