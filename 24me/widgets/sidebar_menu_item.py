"""
widgets/sidebar_menu_item.py
Ítem de menú lateral: ícono + etiqueta, estado activo con fondo destacado.
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from utils.colors import PRIMARY, PRIMARY_MUTED


class SidebarMenuItem(BoxLayout):
    """
    Parámetros
    ----------
    icon_text   : str   carácter Unicode del ícono
    label_text  : str   texto de la etiqueta
    on_press_cb : callable  se llama al presionar
    """

    def __init__(self, icon_text: str, label_text: str,
                 on_press_cb=None, **kwargs):
        kwargs.setdefault('orientation', 'horizontal')
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('height', dp(38))
        kwargs.setdefault('padding', [dp(10), dp(4)])
        kwargs.setdefault('spacing', dp(8))
        super().__init__(**kwargs)

        self._active = False
        self._cb     = on_press_cb

        self._icon_lbl = Label(
            text=icon_text, font_size=dp(16),
            size_hint=(None, 1), width=dp(24),
            color=PRIMARY,
        )
        self._text_lbl = Label(
            text=label_text, font_size=dp(11),
            halign='left', valign='middle',
            color=PRIMARY, bold=True,
        )
        self._text_lbl.bind(size=self._text_lbl.setter('text_size'))

        self.add_widget(self._icon_lbl)
        self.add_widget(self._text_lbl)

        self.bind(pos=self._redraw, size=self._redraw)

    # ── API pública ────────────────────────────────────────────────────────────

    def set_active(self, active: bool):
        self._active = active
        self._redraw()

    def set_font_size(self, size):
        self._icon_lbl.font_size = size
        self._text_lbl.font_size = size * 0.7

    # ── Dibujado ───────────────────────────────────────────────────────────────

    def _redraw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            if self._active:
                Color(*PRIMARY_MUTED)
                RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            else:
                Color(0, 0, 0, 0)
                RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])

    # ── Toque ──────────────────────────────────────────────────────────────────

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self._cb:
                self._cb(self)
            return True
        return super().on_touch_down(touch)
