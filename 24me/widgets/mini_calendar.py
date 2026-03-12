"""
widgets/mini_calendar.py
Calendario mensual compacto con hover y click.
- Hover: fondo azul suave al pasar el mouse
- Click: llama on_date_click callback
- Siempre 5 filas x 7 cols, Dom primero
- Dia actual: circulo azul solido, texto blanco
"""

import calendar
from datetime import date

from kivy.uix.boxlayout   import BoxLayout
from kivy.uix.gridlayout  import GridLayout
from kivy.uix.label       import Label
from kivy.uix.widget      import Widget
from kivy.graphics        import Color, Ellipse, RoundedRectangle
from kivy.metrics         import dp
from kivy.core.window     import Window
from utils.colors         import PRIMARY, PRIMARY_MUTED, TEXT_GRAY, WHITE

DAY_HEADERS = ['D', 'L', 'M', 'X', 'J', 'V', 'S']
MONTHS_ES   = ['', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
               'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
CELL_H = dp(26)


def _build_month_days(year, month):
    first_wd  = date(year, month, 1).weekday()
    start_col = (first_wd + 1) % 7
    last_day  = calendar.monthrange(year, month)[1]
    cells = [''] * start_col + [str(d) for d in range(1, last_day + 1)]
    while len(cells) < 35:
        cells.append('')
    return cells[:35]


class _TodayLabel(Label):
    def __init__(self, text, **kw):
        kw.update(text=text, font_size=dp(8), color=(1,1,1,1),
                  bold=True, halign='center', valign='middle')
        super().__init__(**kw)
        self.bind(size=self.setter('text_size'))
        self.bind(pos=self._circle, size=self._circle)

    def _circle(self, *_):
        self.canvas.before.clear()
        r  = min(self.width, self.height) * 0.44
        cx = self.x + self.width  / 2 - r
        cy = self.y + self.height / 2 - r
        with self.canvas.before:
            Color(0.42, 0.39, 1.0, 1)
            Ellipse(pos=(cx, cy), size=(r*2, r*2))


class MiniCalendar(BoxLayout):
    """
    on_date_click : callable opcional → se llama al hacer click en el calendario
    """

    def __init__(self, on_date_click=None, **kwargs):
        kwargs.setdefault('orientation', 'vertical')
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('spacing', dp(2))
        super().__init__(**kwargs)

        self._on_date_click = on_date_click
        self._hovered       = False

        today        = date.today()
        self._year   = today.year
        self._month  = today.month
        self._today  = str(today.day)
        self._days   = _build_month_days(self._year, self._month)

        self._build()
        self.height = dp(20) + dp(14) + CELL_H * 5 + dp(8)

        # Hover via Window mouse pos
        Window.bind(mouse_pos=self._on_mouse_pos)
        self.bind(pos=self._draw_bg, size=self._draw_bg)

    def _build(self):
        self.clear_widgets()
        month_name = MONTHS_ES[self._month]

        self.add_widget(Label(
            text=f'{month_name} {self._year}',
            font_size=dp(12), bold=True, color=PRIMARY,
            size_hint_y=None, height=dp(20),
        ))

        hdr = GridLayout(cols=7, size_hint_y=None, height=dp(14),
                         row_force_default=True, row_default_height=dp(14))
        for d in DAY_HEADERS:
            lbl = Label(text=d, font_size=dp(8), color=TEXT_GRAY,
                        halign='center', valign='middle')
            hdr.add_widget(lbl)
        self.add_widget(hdr)

        grid = GridLayout(
            cols=7, rows=5,
            size_hint_y=None, height=CELL_H * 5,
            row_force_default=True, row_default_height=CELL_H,
        )
        for day in self._days:
            if not day:
                grid.add_widget(Widget())
            elif day == self._today:
                grid.add_widget(_TodayLabel(day))
            else:
                lbl = Label(text=day, font_size=dp(8), color=TEXT_GRAY,
                            halign='center', valign='middle')
                lbl.bind(size=lbl.setter('text_size'))
                grid.add_widget(lbl)
        self.add_widget(grid)

    # ── Fondo con hover ───────────────────────────────────────────────────────

    def _draw_bg(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            if self._hovered:
                Color(*PRIMARY_MUTED)
            else:
                Color(1, 1, 1, 0)   # transparente
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])

    def _on_mouse_pos(self, _win, pos):
        was_hovered = self._hovered
        self._hovered = self.collide_point(*self.to_widget(*pos))
        if self._hovered != was_hovered:
            self._draw_bg()

    # ── Click ─────────────────────────────────────────────────────────────────

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self._on_date_click:
                self._on_date_click()
            return True
        return super().on_touch_down(touch)