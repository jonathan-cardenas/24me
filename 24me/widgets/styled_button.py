
# File: widgets/styled_button.py
"""
Botón con fondo redondeado y colores completamente personalizables.
Incluye efecto hover (oscurece ligeramente) y efecto press.

Se ajustó el color por defecto cuando no se provee "bg_color" a #6a63ff
"""

from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.animation import Animation

# color por defecto solicitado (#6a63ff)
DEFAULT_BTN_COLOR = (106/255.0, 99/255.0, 255/255.0, 1.0)
DEFAULT_TEXT_COLOR = (1, 1, 1, 1)


class StyledButton(Button):
    """
    Parámetros
    ----------
    bg_color    : tuple  color de fondo RGBA
    text_color  : tuple  color del texto RGBA
    radius      : int    radio de esquinas en dp
    """

    def __init__(self, bg_color=None, text_color=None, radius=10, **kwargs):
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_color', (0, 0, 0, 0))
        super().__init__(**kwargs)

        self._base_color  = list(bg_color or DEFAULT_BTN_COLOR)
        self._radius      = dp(radius)
        self._text_color  = text_color or DEFAULT_TEXT_COLOR
        self.color        = self._text_color
        self.bold         = True

        # Evitar que Kivy cambie el color al estar disabled
        self.disabled_color = self._text_color

        self.bind(pos=self._redraw, size=self._redraw)

    def on_disabled(self, instance, value):
        """Mantener el color del texto aunque el botón esté deshabilitado."""
        self.color = self._text_color

    def _redraw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self._base_color)
            RoundedRectangle(pos=self.pos, size=self.size,
                             radius=[self._radius])

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and not self.disabled:
            dark = [max(0, c - 0.08) for c in self._base_color[:3]] + [1]
            self._set_draw_color(dark)
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if not self.disabled:
            self._set_draw_color(self._base_color)
        return super().on_touch_up(touch)

    def _set_draw_color(self, color):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*color)
            RoundedRectangle(pos=self.pos, size=self.size,
                             radius=[self._radius])
