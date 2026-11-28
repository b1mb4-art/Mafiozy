import arcade
import arcade.gui as gui

class ModalOverlay(gui.UIAnchorLayout):
    """Полноэкранный полупрозрачный слой, который блокирует клики по нижним кнопкам."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.with_background(color=(0, 0, 0, 170))  # Затемнение фона

    def on_event(self, event) -> bool | None:
        # Передаем клик внутренним элементам (кнопке "ОК")
        if super().on_event(event):
            return True
        # Все остальные клики/наведения мыши по экрану поглощаем, не пуская их к меню!
        if isinstance(event, gui.UIMouseEvent):
            return True
        return False