"""
widgets/grid_canvas.py
======================
Lienzo 9x9 con espaciado visual automático entre widgets.

- Cada celda incluye GAP de padding → los widgets nunca se tocan visualmente.
- Validación solo de solapamiento real (no de adyacencia).
- Click en celda vacía → agrega widget blanco.
"""

from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget      import Widget
from kivy.graphics        import Color, Line, Rectangle
from kivy.metrics         import dp

from .grid_widget import GridWidget

COLS = 9
ROWS = 9
GAP  = dp(8)    # espacio visual entre widgets (px)

_P = (0.42, 0.39, 1.00, 1)


class GridCanvas(FloatLayout):

    def __init__(self, edit_mode=False, content_factory=None, **kw):
        super().__init__(**kw)
        self._edit_mode       = edit_mode
        self._content_factory = content_factory
        self._widgets: list[GridWidget] = []
        self._hover_cell      = None
        self.bind(pos=self._redraw, size=self._on_size)

    # ── Métricas ──────────────────────────────────────────────────────────────

    def cell_w(self) -> float:
        return self.width  / COLS

    def cell_h(self) -> float:
        return self.height / ROWS

    def px_to_cell(self, px: float, py: float):
        col = int((px - self.x) / self.cell_w())
        row = int((py - self.y) / self.cell_h())
        return (max(0, min(COLS - 1, col)),
                max(0, min(ROWS - 1, row)))

    # ── Posicionamiento con gap visual automático ─────────────────────────────

    def reposition_widget(self, gw: GridWidget):
        """
        Posiciona el widget con padding automático:
        - x real = canvas.x + col  * cell_w + GAP/2
        - w real = col_span * cell_w - GAP
        El espacio entre widgets queda = GAP (automático, sin necesidad de
        dejar celdas vacías).
        """
        cw = self.cell_w()
        ch = self.cell_h()
        half = GAP / 2

        gw.pos = (
            self.x + gw.grid_col * cw + half,
            self.y + gw.grid_row * ch + half,
        )
        gw.size = (
            max(dp(40), gw.col_span * cw - GAP),
            max(dp(40), gw.row_span * ch - GAP),
        )

    def _reposition_all(self):
        for gw in self._widgets:
            self.reposition_widget(gw)

    # ── Agregar / eliminar ────────────────────────────────────────────────────

    def add_at_cell(self, col: int, row: int,
                     col_span: int = 2, row_span: int = 2,
                     widget_id: str = 'blank',
                     title: str = 'Widget') -> GridWidget:
        content = self._content_factory(widget_id) if self._content_factory else None
        gw = GridWidget(
            grid_col=col, grid_row=row,
            col_span=col_span, row_span=row_span,
            title=title, content=content,
            canvas_ref=self,
            edit_mode=self._edit_mode,
            on_delete=self._delete_widget,
        )
        gw.save_valid()
        self._widgets.append(gw)
        self.add_widget(gw)
        self.reposition_widget(gw)
        return gw

    def _delete_widget(self, gw: GridWidget):
        if gw in self._widgets:
            self._widgets.remove(gw)
        self.remove_widget(gw)
        self._redraw()

    def clear_all(self):
        for gw in list(self._widgets):
            self.remove_widget(gw)
        self._widgets.clear()
        self._redraw()

    def set_edit_mode(self, val: bool):
        self._edit_mode = val
        for gw in self._widgets:
            gw.set_edit_mode(val)
        self._redraw()

    # ── Validación: solo solapamiento real ────────────────────────────────────

    def check_collision(self, moving: GridWidget) -> bool:
        """
        Devuelve True si 'moving' se solapa con otro widget o sale del canvas.
        NO requiere celdas vacías entre widgets — el espacio es visual (GAP px).
        """
        mc1 = moving.grid_col
        mc2 = moving.grid_col + moving.col_span
        mr1 = moving.grid_row
        mr2 = moving.grid_row + moving.row_span

        # Fuera de límites
        if mc1 < 0 or mr1 < 0 or mc2 > COLS or mr2 > ROWS:
            return True

        for gw in self._widgets:
            if gw is moving:
                continue
            oc1 = gw.grid_col
            oc2 = gw.grid_col + gw.col_span
            or1 = gw.grid_row
            or2 = gw.grid_row + gw.row_span

            # Se solapan si se intersectan en AMBOS ejes
            overlap_x = mc1 < oc2 and oc1 < mc2
            overlap_y = mr1 < or2 and or1 < mr2
            if overlap_x and overlap_y:
                return True

        return False

    # ── Cuadrícula y fondo ────────────────────────────────────────────────────

    def _on_size(self, *_):
        self._redraw()
        self._reposition_all()

    def _redraw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            # Fondo
            Color(0.929, 0.929, 0.961, 1)
            Rectangle(pos=self.pos, size=self.size)

            if not self._edit_mode:
                return

            cw = self.cell_w()
            ch = self.cell_h()

            # Líneas de cuadrícula sutiles
            Color(0.85, 0.84, 0.92, 1)
            for c in range(COLS + 1):
                x = self.x + c * cw
                Line(points=[x, self.y, x, self.top], width=0.7)
            for r in range(ROWS + 1):
                y = self.y + r * ch
                Line(points=[self.x, y, self.right, y], width=0.7)

            # Números de celda en la primera fila y columna
            # (solo puntos guía)
            Color(*_P[:3], 0.15)
            for c in range(COLS):
                for r in range(ROWS):
                    Rectangle(
                        pos=(self.x + c * cw + dp(3), self.y + r * ch + dp(3)),
                        size=(dp(2), dp(2)),
                    )

            # Hover: resalta la celda bajo el cursor
            if self._hover_cell:
                hc, hr = self._hover_cell
                # Solo resaltar si está vacía
                if self._cell_is_free(hc, hr):
                    Color(*_P[:3], 0.10)
                    half = GAP / 2
                    Rectangle(
                        pos=(self.x + hc * cw + half, self.y + hr * ch + half),
                        size=(cw - GAP, ch - GAP),
                    )

    def _cell_is_free(self, col: int, row: int) -> bool:
        """Devuelve True si la celda (col, row) no está ocupada por ningún widget."""
        for gw in self._widgets:
            if (gw.grid_col <= col < gw.grid_col + gw.col_span and
                    gw.grid_row <= row < gw.grid_row + gw.row_span):
                return False
        return True

    # ── Interacción ───────────────────────────────────────────────────────────

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        # Hijos primero
        for child in reversed(self.children):
            if isinstance(child, GridWidget):
                if child.dispatch('on_touch_down', touch):
                    return True

        if not self._edit_mode:
            return False

        # Click en celda vacía → nuevo widget
        col, row = self.px_to_cell(touch.x, touch.y)
        if not self._cell_is_free(col, row):
            return True   # clic sobre widget existente (ya procesado)

        # Intentar 2×2, luego tamaños menores
        for cs, rs in [(1, 1)]:
            if col + cs > COLS or row + rs > ROWS:
                continue
            tmp = GridWidget(grid_col=col, grid_row=row,
                              col_span=cs, row_span=rs,
                              canvas_ref=self, edit_mode=True)
            if not self.check_collision(tmp):
                n = len(self._widgets) + 1
                self.add_at_cell(col, row, cs, rs,
                                  'blank', f'Widget {n}')
                break

        return True

    def on_touch_move(self, touch):
        if self._edit_mode and self.collide_point(*touch.pos):
            col, row = self.px_to_cell(touch.x, touch.y)
            if self._hover_cell != (col, row):
                self._hover_cell = (col, row)
                self._redraw()
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if self._hover_cell is not None:
            self._hover_cell = None
            self._redraw()
        return super().on_touch_up(touch)