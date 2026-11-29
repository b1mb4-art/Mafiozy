import arcade
import arcade.gui as gui

from net import Client, Server
from utils import disconnect_lobby
from .modal_overlay import ModalOverlay


class MainMenu(arcade.View):
    def __init__(self, window = None, background_color = None, error_message=""):
        super().__init__(window, background_color)
        self.error_message = error_message
        self.modal_overlay = None
        
        # Менеджер интерфейса
        self.manager = gui.UIManager()
        self.manager.enable()
        
        self.anchor_layout = gui.UIAnchorLayout()
        self.box_layout = gui.UIBoxLayout(vertical=True, space_between=12)
        self.button_width = 220
        
        self.setup_widgets()
        self.anchor_layout.add(self.box_layout)
        self.manager.add(self.anchor_layout)
        
        if self.error_message:
            self.show_error_modal(self.error_message)
        
    def show_error_modal(self, message: str):
        """Открывает модальное окно поверх меню и блокирует кнопки на фоне."""
        self.modal_overlay = ModalOverlay()

        # Карточка окна ошибки
        dialog_box = gui.UIBoxLayout(vertical=True, space_between=16)
        dialog_box.with_padding(top=24, bottom=24, left=32, right=32)
        dialog_box.with_background(color=(45, 45, 55, 255))
        dialog_box.with_border(width=2, color=arcade.color.YELLOW)

        title_label = gui.UILabel(
            text="УВЕДОМЛЕНИЕ",
            font_size=20,
            bold=True,
            text_color=arcade.color.YELLOW
        )
        msg_label = gui.UILabel(
            text=message,
            font_size=16,
            text_color=arcade.color.WHITE,
            multiline=True,
            width=340,
            align="center"
        )
        ok_btn = gui.UIFlatButton(text="ОК", width=160)
        ok_btn.on_click = self.close_error_modal

        dialog_box.add(title_label)
        dialog_box.add(msg_label)
        dialog_box.add(ok_btn)

        self.modal_overlay.add(dialog_box)
        # Добавляем слой последним — он накроет всё меню и заблокирует клики
        self.manager.add(self.modal_overlay)
        
    def close_error_modal(self, event=None):
        """Закрывает модальное окно и разблокирует кнопки меню."""
        if self.modal_overlay:
            self.manager.remove(self.modal_overlay)
            self.modal_overlay = None
    
    def on_key_press(self, symbol, modifiers):
        if self.modal_overlay and symbol in (arcade.key.ENTER, arcade.key.ESCAPE):
            self.close_error_modal()
    
    def on_draw(self):
        self.clear()
        self.manager.draw()
    
    def on_show_view(self) -> None:
        self.window.background_color = arcade.color.AMAZON
        self.manager.enable()

    def on_hide_view(self) -> None:
        self.manager.disable()
    
    def setup_widgets(self):
        # Текст меню
        menu_label = gui.UILabel(
            text="MENU",
            font_size=28,
            bold=True,
            text_color=arcade.color.WHITE,
        )
        self.box_layout.add(menu_label)
        
        # кнопка создания лобби
        create_lobby_button = gui.UIFlatButton(text="Создать лобби", width=self.button_width)
        create_lobby_button.on_click = self.create_lobby_menu
        self.box_layout.add(create_lobby_button)
        
        # кнопка коннекта к лобби
        connect_lobby_button = gui.UIFlatButton(text="Присоединится к лобби", width=self.button_width)
        connect_lobby_button.on_click = self.connect_lobby_menu
        self.box_layout.add(connect_lobby_button)
        
        # Кастомизация персонажа
        character_button = gui.UIFlatButton(text="Персонаж", width=self.button_width)
        character_button.on_click = self.character_menu
        self.box_layout.add(character_button)
        
        # Настройки
        settings_button = gui.UIFlatButton(text="Настройки", width=self.button_width)
        settings_button.on_click = self.settings_menu
        self.box_layout.add(settings_button)
    
        # Кнопка Выйти
        exit_button = gui.UIFlatButton(text="Выйти", width=self.button_width)
        exit_button.on_click = self.exit_game
        self.box_layout.add(exit_button)
    
    def exit_game(self, event):
        arcade.exit()
    
    def settings_menu(self, event):
        print('Настройки')
    
    def character_menu(self, event):
        print('Персонаж')
    
    def create_lobby_menu(self, event):
        self.window.host_manager = Server()
        self.window.host_manager.start()
        self.window.client = Client()
        self.window.client.host = True
        
        connected = self.window.client.connect(("127.0.0.1", 12345))
        
        if connected:
            print("Подключился")
            self.window.client.start()
            
            from .lobby_view import LobbyView
            self.window.show_view(LobbyView(is_host=True))
        else:
            print("Не удалось подключиться")
            disconnect_lobby(self.window)
        
    
    def connect_lobby_menu(self, event):
        from .connect_view import ConnectLobby
        self.window.show_view(ConnectLobby())