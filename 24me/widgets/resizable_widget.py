"""
widgets/resizable_widget.py
Widget arrastrable y redimensionable con el ratón.

Características:
- Drag desde la barra de título para mover
- Resize desde cualquier borde o esquina (8 handles)
- Tamaño mínimo configurable
- Callback on_layout_changed al terminar de mover/redimensionar
"""

from kivy.uix.widget     import Widget
from kivy.uix.boxlayout  import BoxLayout
from kivy.uix.label      import Label
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics       import Color, RoundedRectangle, Rectangle, Line
from kivy.metrics        import dp
from kivy.core.window    import Window

from utils import PRIMARY, WHITE, TEXT_DARK, TEXT_GRAY, PRIMARY_MUTED

HANDLE_SIZE   = dp(10)   # tamaño zona de resize
TITLE_HEIGHT  = dp(30)   # alto de la barra de título
MIN_W         = dp(120)
MIN_H         = dp(80)

# Cursores del sistema para cada zona de resize
CURSOR_MAP = {
    'top_left':     'size_nwse',
    'top_right':    'size_nesw',
    'bottom_left':  'size_nesw',
    'bottom_right': 'size_nwse',
    'top':          'size_ns',
    'bottom':       'size_ns',
    'left':         'size_we',
    'right':        'size_we',
    'title':        'hand',
    None:           'arrow',
}


class ResizableWidget(FloatLayout):
    """
    Contenedor arrastrable y redimensionable.

    Parámetros
    ----------
    title       : str    texto de la barra superior
    content     : Widget widget de contenido (opcional, agregar con set_content)
    on_change   : callable  callback(widget) cuando termina move/resize
    """

    def __init__(self, title='Widget', content=None,
                 on_change=None, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size',      (dp(300), dp(220)))
        super().__init__(**kw)

        self.title      = title
        self._on_change = on_change
        self._drag_mode = None   # None | 'move' | resize zone string
        self._drag_ox   = 0
        self._drag_oy   = 0
        self._drag_sx   = 0
        self._drag_sy   = 0

        self._build()
        if content:
            self.set_content(content)

        self.bind(pos=self._redraw, size=self._redraw)

    # ── Construcción ─────────────────────────────────────────────────────────

    def _build(self):
        # Barra de título
        self._title_bar = BoxLayout(
            orientation='horizontal',
            size_hint=(1, None), height=TITLE_HEIGHT,
            pos_hint={'x': 0, 'top': 1},
            padding=[dp(10), dp(4)], spacing=dp(6),
        )
        self._title_lbl = Label(
            text=self.title,
            font_size=dp(11), bold=True,
            color=TEXT_DARK, halign='left', valign='middle',
        )
        self._title_lbl.bind(size=self._title_lbl.setter('text_size'))
        self._title_bar.add_widget(self._title_lbl)

        # Botón cerrar
        self._btn_close = Label(
            text='×', font_size=dp(16), bold=True,
            color=(0.7, 0.7, 0.7, 1),
            size_hint=(None, 1), width=dp(20),
        )
        self._title_bar.add_widget(self._btn_close)
        self.add_widget(self._title_bar)

        # Área de contenido
        self._content_area = FloatLayout(
            size_hint=(1, None),
            pos_hint={'x': 0, 'y': 0},
        )
        self.add_widget(self._content_area)
        self._redraw()

    def set_content(self, widget):
        self._content_area.clear_widgets()
        widget.size_hint = (1, 1)
        self._content_area.add_widget(widget)

    def set_title(self, text):
        self.title = text
        self._title_lbl.text = text

    # ── Dibujado ─────────────────────────────────────────────────────────────

    def _redraw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            # Sombra suave
            Color(0, 0, 0, 0.08)
            RoundedRectangle(pos=(self.x + dp(3), self.y - dp(3)),
                              size=self.size, radius=[dp(14)])
            # Fondo blanco
            Color(1, 1, 1, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            # Barra título fondo morado suave
            Color(*PRIMARY_MUTED)
            RoundedRectangle(
                pos=(self.x, self.y + self.height - TITLE_HEIGHT),
                size=(self.width, TITLE_HEIGHT),
                radius=[dp(14), dp(14), 0, 0],
            )
            # Handles de resize (líneas en bordes)
            Color(*PRIMARY, .35)
            Line(rounded_rectangle=(self.x + 1, self.y + 1,
                                     self.width - 2, self.height - 2,
                                     dp(14)), width=1.2)

        # Actualizar posición y tamaño del content_area
        self._content_area.height = self.height - TITLE_HEIGHT
        self._content_area.y      = self.y

        # Actualizar título
        self._title_bar.pos  = (self.x, self.y + self.height - TITLE_HEIGHT)
        self._title_bar.size = (self.width, TITLE_HEIGHT)

    # ── Detección de zona ─────────────────────────────────────────────────────

    def _get_zone(self, tx, ty):
        """Devuelve la zona del widget en la que está el toque."""
        hs = HANDLE_SIZE
        x, y, w, h = self.x, self.y, self.width, self.height

        in_left   = x <= tx <= x + hs
        in_right  = x + w - hs <= tx <= x + w
        in_bottom = y <= ty <= y + hs
        in_top    = y + h - hs <= ty <= y + h
        in_title  = y + h - TITLE_HEIGHT <= ty <= y + h

        if in_top and in_left:   return 'top_left'
        if in_top and in_right:  return 'top_right'
        if in_bottom and in_left:  return 'bottom_left'
        if in_bottom and in_right: return 'bottom_right'
        if in_top:               return 'top'
        if in_bottom:            return 'bottom'
        if in_left:              return 'left'
        if in_right:             return 'right'
        if in_title:             return 'title'
        return None

    # ── Toque ─────────────────────────────────────────────────────────────────

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False

        # Botón cerrar
        if self._btn_close.collide_point(*touch.pos):
            if self.parent:
                self.parent.remove_widget(self)
            return True

        zone = self._get_zone(*touch.pos)
        if zone is None:
            return super().on_touch_down(touch)

        touch.grab(self)
        self._drag_mode = zone
        self._drag_ox   = touch.x
        self._drag_oy   = touch.y
        self._drag_sx   = self.x
        self._drag_sy   = self.y
        self._drag_sw   = self.width
        self._drag_sh   = self.height
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False

        dx = touch.x - self._drag_ox
        dy = touch.y - self._drag_oy
        mode = self._drag_mode

        nx, ny = self.x, self.y
        nw, nh = self.width, self.height

        if mode == 'title':
            nx = self._drag_sx + dx
            ny = self._drag_sy + dy

        elif mode == 'right':
            nw = max(MIN_W, self._drag_sw + dx)
        elif mode == 'left':
            delta = min(dx, self._drag_sw - MIN_W)
            nx = self._drag_sx + delta
            nw = self._drag_sw - delta
        elif mode == 'top':
            nh = max(MIN_H, self._drag_sh + dy)
        elif mode == 'bottom':
            delta = min(dy, self._drag_sh - MIN_H)
            ny = self._drag_sy + delta
            nh = self._drag_sh - delta

        elif mode == 'top_right':
            nw = max(MIN_W, self._drag_sw + dx)
            nh = max(MIN_H, self._drag_sh + dy)
        elif mode == 'top_left':
            delta_x = min(dx, self._drag_sw - MIN_W)
            nx = self._drag_sx + delta_x
            nw = self._drag_sw - delta_x
            nh = max(MIN_H, self._drag_sh + dy)
        elif mode == 'bottom_right':
            nw = max(MIN_W, self._drag_sw + dx)
            delta_y = min(dy, self._drag_sh - MIN_H)
            ny = self._drag_sy + delta_y
            nh = self._drag_sh - delta_y
        elif mode == 'bottom_left':
            delta_x = min(dx, self._drag_sw - MIN_W)
            nx = self._drag_sx + delta_x
            nw = self._drag_sw - delta_x
            delta_y = min(dy, self._drag_sh - MIN_H)
            ny = self._drag_sy + delta_y
            nh = self._drag_sh - delta_y

        self.pos  = (nx, ny)
        self.size = (nw, nh)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        self._drag_mode = None
        if self._on_change:
            self._on_change(self)
        return True
