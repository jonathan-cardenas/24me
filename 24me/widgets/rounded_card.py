"""
widgets/rounded_card.py
BoxLayout con fondo redondeado dibujado en canvas.
Acepta radio y color de fondo personalizables.
Se redibuja automáticamente en resize.
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp


class RoundedCard(BoxLayout):
    """
    BoxLayout con fondo sólido y esquinas redondeadas.

    Parámetros
    ----------
    bg_color : tuple  RGBA (default blanco)
    radius   : int    radio en dp (default 14)
    """

    def __init__(self, bg_color=None, radius=14, **kwargs):
        super().__init__(**kwargs)
        self._bg_color = bg_color or (1, 1, 1, 1)
        self._radius   = dp(radius)
        self.bind(pos=self._redraw, size=self._redraw)

    # ── API pública ────────────────────────────────────────────────────────────

    def set_color(self, color):
        self._bg_color = color
        self._redraw()

    def set_radius(self, radius):
        self._radius = dp(radius)
        self._redraw()

    # ── Dibujado ───────────────────────────────────────────────────────────────

    def _redraw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self._bg_color)
            RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[self._radius],
            )
