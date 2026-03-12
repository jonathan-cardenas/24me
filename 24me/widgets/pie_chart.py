"""
widgets/pie_chart.py
Gráfico de pastel dibujado íntegramente con el canvas de Kivy.
No requiere dependencias externas.
"""

import math
from kivy.uix.widget import Widget
from kivy.graphics import Color, Triangle, Line, Ellipse
from kivy.uix.label import Label
from kivy.properties import ListProperty


class PieChartWidget(Widget):
    """
    data = [
        ("Salario", 5000, (0.2,0.7,0.4,1)),
        ("Ventas", 2000, (0.9,0.4,0.4,1)),
    ]

    hole = 0.0 → pastel
    hole = 0.55 → donut
    """

    data = ListProperty([])
    hole = 0.0

    def __init__(self, data=None, hole: float = 0.0, **kwargs):
        super().__init__(**kwargs)

        self.data = data or []
        self.hole = hole

        self.bind(pos=self._redraw, size=self._redraw, data=self._redraw)

    # ─────────────────────────────────────────

    def update_data(self, data: list):
        """Actualizar datos dinámicamente"""
        self.data = data

    # ─────────────────────────────────────────

    def _redraw(self, *_):

        self.canvas.clear()
        self.clear_widgets()

        if not self.data:
            return

        total = sum(d[1] for d in self.data)
        if total == 0:
            return

        cx = self.center_x
        cy = self.center_y
        r = min(self.width, self.height) * 0.42
        r_hole = r * self.hole

        start_angle = 90

        with self.canvas:

            for label, value, color in self.data:

                sweep = (value / total) * 360
                steps = max(int(abs(sweep) / 1.5), 4)

                Color(*color)

                for i in range(steps):

                    a1 = math.radians(start_angle + i * sweep / steps)
                    a2 = math.radians(start_angle + (i + 1) * sweep / steps)

                    x1 = cx + r * math.cos(a1)
                    y1 = cy + r * math.sin(a1)

                    x2 = cx + r * math.cos(a2)
                    y2 = cy + r * math.sin(a2)

                    if r_hole > 0:

                        ix1 = cx + r_hole * math.cos(a1)
                        iy1 = cy + r_hole * math.sin(a1)

                        ix2 = cx + r_hole * math.cos(a2)
                        iy2 = cy + r_hole * math.sin(a2)

                        Triangle(points=[x1, y1, x2, y2, ix2, iy2])
                        Triangle(points=[x1, y1, ix1, iy1, ix2, iy2])

                    else:
                        Triangle(points=[cx, cy, x1, y1, x2, y2])

                # ── porcentaje ──
                percent = (value / total) * 100
                mid_angle = math.radians(start_angle + sweep / 2)

                # punto exacto en el centro de la banda del donut
                if r_hole > 0:
                    mid_radius = (r + r_hole) / 2
                else:
                    mid_radius = r * 0.65

                tx = cx + mid_radius * math.cos(mid_angle)
                ty = cy + mid_radius * math.sin(mid_angle)

                lbl = Label(
                    text=f"{percent:.0f}%",
                    font_size=12,
                    color=(1, 1, 1, 1),
                    halign='center',
                    valign='middle',
                    size_hint=(None, None),
                    size=(44, 22),
                    pos=(tx - 22, ty - 11)
                )
                lbl.bind(size=lbl.setter('text_size'))

                self.add_widget(lbl)

                start_angle += sweep

            # borde
            Color(1, 1, 1, 0.9)
            Line(circle=(cx, cy, r), width=1.5)

            # agujero central
            if r_hole > 0:
                Color(1, 1, 1, 1)
                Ellipse(
                    pos=(cx - r_hole, cy - r_hole),
                    size=(r_hole * 2, r_hole * 2)
                )