"""
widgets/grid_widget.py
Widget individual sobre el GridCanvas.
- Drag libre en px desde barra de título
- Resize libre en px desde handle esquina inferior derecha
- Snap a celda al soltar
- Feedback rojo si posición inválida → revierte automáticamente
"""

from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout   import BoxLayout
from kivy.uix.label       import Label
from kivy.uix.widget      import Widget
from kivy.graphics        import Color, RoundedRectangle, Line
from kivy.metrics         import dp

# Colores internos (sin importar utils para evitar circulares)
_P  = (0.42, 0.39, 1.00, 1)          # primary azul
_PM = (1.00, 1.00, 1.00, 1)          # título = blanco
_BG = (1.00, 1.00, 1.00, 1)          # fondo widget = blanco
_TD = (0.15, 0.15, 0.20, 1)   # text dark
_RD = (1.00, 0.25, 0.25, 1)   # rojo error

TITLE_H = dp(26)
MIN_W   = dp(60)
MIN_H   = dp(50)


class GridWidget(FloatLayout):
    """
    Parámetros
    ----------
    grid_col, grid_row  : posición en celdas (0-based)
    col_span, row_span  : tamaño en celdas (1-9)
    title               : str
    content             : Widget interior (opcional)
    canvas_ref          : referencia al GridCanvas padre
    edit_mode           : bool
    on_delete           : callable(self)
    """

    def __init__(self,
                 grid_col=0, grid_row=0,
                 col_span=2, row_span=2,
                 title='Widget',
                 content=None,
                 canvas_ref=None,
                 edit_mode=False,
                 on_delete=None,
                 **kw):
        kw['size_hint'] = (None, None)
        super().__init__(**kw)

        self.grid_col    = grid_col
        self.grid_row    = grid_row
        self.col_span    = col_span
        self.row_span    = row_span
        self.title       = title
        self._canvas_ref = canvas_ref
        self._edit_mode  = edit_mode
        self._on_delete  = on_delete
        self._invalid    = False

        # Estado de arrastre
        self._action      = None       # None | 'move' | 'resize'
        self._touch_start = (0, 0)
        self._pos_start   = (0, 0)
        self._size_start  = (0, 0)

        # Última posición válida (para revertir)
        self._prev_gc = grid_col
        self._prev_gr = grid_row
        self._prev_cs = col_span
        self._prev_rs = row_span

        # Sub-widgets (se asignan en _build)
        self._title_bar = None
        self._title_lbl = None
        self._btn_x     = None
        self._inner     = None
        self._handle    = None

        self._build(content)
        self.bind(pos=self._redraw, size=self._redraw)

    # =========================================================================
    #  CONSTRUCCIÓN
    # =========================================================================

    def _build(self, content):
        # Barra de título
        self._title_bar = BoxLayout(
            orientation='horizontal',
            size_hint=(1, None), height=TITLE_H,
            pos_hint={'x': 0, 'top': 1},
            padding=[dp(8), dp(3)], spacing=dp(4),
        )
        self._title_lbl = Label(
            text=self.title, font_size=dp(9), bold=True,
            color=_TD, halign='left', valign='middle',
        )
        self._title_lbl.bind(size=self._title_lbl.setter('text_size'))
        self._title_bar.add_widget(self._title_lbl)

        if self._edit_mode:
            self._btn_x = Label(
                text='×', font_size=dp(15), bold=True,
                color=(.55, .55, .55, 1),
                size_hint=(None, 1), width=dp(18),
            )
            self._title_bar.add_widget(self._btn_x)

        self.add_widget(self._title_bar)

        # Área interior
        self._inner = FloatLayout(size_hint=(1, None), pos_hint={'x': 0, 'y': 0})
        if content is not None:
            if content.parent:
                content.parent.remove_widget(content)
            content.size_hint = (1, 1)
            self._inner.add_widget(content)
        self.add_widget(self._inner)

        # Handle de resize (solo en edición)
        if self._edit_mode:
            self._handle = Widget(size_hint=(None, None), size=(dp(18), dp(18)))
            self._draw_handle()
            self._handle.bind(
                pos =lambda *_: self._draw_handle(),
                size=lambda *_: self._draw_handle(),
            )
            self.add_widget(self._handle)

    # =========================================================================
    #  DIBUJADO
    # =========================================================================

    def _redraw(self, *_):
        self.canvas.before.clear()
        bc = _RD if self._invalid else (*_P[:3], 0.30)
        hc = (1.0, 0.88, 0.88, 1) if self._invalid else _PM

        with self.canvas.before:
            # Sombra
            Color(0, 0, 0, 0.05)
            RoundedRectangle(pos=(self.x + dp(2), self.y - dp(2)),
                              size=self.size, radius=[dp(12)])
            # Fondo blanco
            Color(*_BG)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
            # Cabecera
            Color(*hc)
            RoundedRectangle(
                pos=(self.x, self.top - TITLE_H),
                size=(self.width, TITLE_H),
                radius=[dp(12), dp(12), 0, 0],
            )
            # Borde edición
            if self._edit_mode:
                Color(*bc)
                Line(
                    rounded_rectangle=(
                        self.x + 1, self.y + 1,
                        self.width - 2, self.height - 2,
                        dp(12),
                    ),
                    width=1.2,
                    dash_length=1 if self._invalid else 6,
                    dash_offset=4,
                )

        # Reposicionar sub-widgets
        if self._title_bar:
            self._title_bar.pos  = (self.x, self.top - TITLE_H)
            self._title_bar.size = (self.width, TITLE_H)
        if self._inner:
            self._inner.y      = self.y
            self._inner.height = max(0, self.height - TITLE_H)
        if self._handle:
            self._handle.pos = (self.right - dp(20), self.y + dp(2))
            self._draw_handle()

    def _draw_handle(self, *_):
        if not self._handle:
            return
        self._handle.canvas.clear()
        with self._handle.canvas:
            Color(*_P[:3], 0.80)
            RoundedRectangle(pos=self._handle.pos,
                              size=self._handle.size, radius=[dp(3)])
            Color(1, 1, 1, 0.9)
            x, y = self._handle.x, self._handle.y
            w, h = self._handle.width, self._handle.height
            for i in range(1, 4):
                f = i / 4.0
                Line(points=[x + w * f, y, x + w, y + h * f], width=1)

    def set_invalid(self, val: bool):
        self._invalid = val
        self._redraw()

    # =========================================================================
    #  MODO EDICIÓN
    # =========================================================================

    def set_edit_mode(self, val: bool):
        saved = None
        if self._inner and self._inner.children:
            saved = self._inner.children[0]
        self._edit_mode = val
        self._invalid   = False
        self.clear_widgets()
        self._title_bar = self._title_lbl = self._btn_x = None
        self._inner     = self._handle    = None
        self._build(saved)
        self._redraw()

    # =========================================================================
    #  POSICIÓN VÁLIDA
    # =========================================================================

    def save_valid(self):
        self._prev_gc = self.grid_col
        self._prev_gr = self.grid_row
        self._prev_cs = self.col_span
        self._prev_rs = self.row_span

    def revert(self):
        self.grid_col = self._prev_gc
        self.grid_row = self._prev_gr
        self.col_span = self._prev_cs
        self.row_span = self._prev_rs
        if self._canvas_ref:
            self._canvas_ref.reposition_widget(self)
        self.set_invalid(False)

    # =========================================================================
    #  EVENTOS DE TOQUE
    # =========================================================================

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        if not self._edit_mode:
            return False

        # Botón cerrar
        if self._btn_x and self._btn_x.collide_point(*touch.pos):
            if self._on_delete:
                self._on_delete(self)
            return True

        # Handle resize
        if self._handle and self._handle.collide_point(*touch.pos):
            touch.grab(self)
            self._action      = 'resize'
            self._touch_start = (touch.x, touch.y)
            self._pos_start   = (self.x, self.y)
            self._size_start  = (self.width, self.height)
            self.save_valid()
            return True

        # Mover desde título
        if self._title_bar and self._title_bar.collide_point(*touch.pos):
            touch.grab(self)
            self._action      = 'move'
            self._touch_start = (touch.x, touch.y)
            self._pos_start   = (self.x, self.y)
            self.save_valid()
            return True

        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False

        dx = touch.x - self._touch_start[0]
        dy = touch.y - self._touch_start[1]

        if self._action == 'move':
            self.x = self._pos_start[0] + dx
            self.y = self._pos_start[1] + dy
            self._sync_from_px()

        elif self._action == 'resize':
            nw = max(MIN_W, self._size_start[0] + dx)
            nh = max(MIN_H, self._size_start[1] - dy)
            self.width  = nw
            self.height = nh
            self.y      = self._pos_start[1] + self._size_start[1] - nh
            self._sync_from_px()

        if self._canvas_ref:
            self.set_invalid(self._canvas_ref.check_collision(self))

        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)

        if self._action in ('move', 'resize'):
            self._snap()
            if self._canvas_ref and self._canvas_ref.check_collision(self):
                self.revert()
            else:
                self.save_valid()
                self.set_invalid(False)

        self._action = None
        return True

    # =========================================================================
    #  SYNC PX ↔ CELDA
    # =========================================================================

    def _sync_from_px(self):
        if not self._canvas_ref:
            return
        cw = self._canvas_ref.cell_w()
        ch = self._canvas_ref.cell_h()
        ox = self._canvas_ref.x
        oy = self._canvas_ref.y
        self.grid_col = max(0, min(8, round((self.x - ox) / cw)))
        self.grid_row = max(0, min(8, round((self.y - oy) / ch)))
        self.col_span = max(1, min(9 - self.grid_col, round(self.width  / cw)))
        self.row_span = max(1, min(9 - self.grid_row, round(self.height / ch)))

    def _snap(self):
        self._sync_from_px()
        if self._canvas_ref:
            self._canvas_ref.reposition_widget(self)