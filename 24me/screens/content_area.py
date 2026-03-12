"""
screens/content_area.py
=======================
MODO VISTA  : vacío por defecto. Sin botones de toolbar visibles.
MODO EDICIÓN: activado desde sidebar PERSONALIZACIÓN.
              Toolbar solo con: [✕ Limpiar todo]  [✓ Guardar]
              Click en celda vacía → agrega widget directamente.
"""

from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout   import BoxLayout
from kivy.uix.gridlayout  import GridLayout
from kivy.uix.label        import Label
from kivy.uix.widget       import Widget
from kivy.graphics         import Color, RoundedRectangle
from kivy.metrics          import dp

from widgets             import RoundedCard, PieChartWidget
from utils import (
    PRIMARY, WHITE, TEXT_DARK, TEXT_GRAY,
    STAGE_DIAG, STAGE_REP, STAGE_QA, CARD_BG,
    Breakpoint, rs, rf, card_radius, PRIMARY_MUTED,
)

# ── Datos de ejemplo ──────────────────────────────────────────────────────────
NOTIFICATIONS = [
    'Tienes +2 nuevos equipos asignados al área de laboratorio.',
    'Fecha de entrega del equipo "GRM11V1211" modificada.',
    'El equipo "GRM11V1211" fue devuelto al laboratorio por el área de calidad.',
]
ASSIGNMENTS = [
    ('HP LaserJet Pro M140w',  'Diagnóstico',    '23-02-2026', '28-02-2026', STAGE_DIAG),
    ('HP Laptop 7000 series',  'Reparación',     '23-02-2026', '28-02-2026', STAGE_REP),
    ('Lenovo Magnus Ultra i2', 'Pruebas calidad','23-02-2026', '28-02-2026', STAGE_QA),
    ('HP LaserJet Pro M449e',  'Pruebas calidad','23-02-2026', '28-02-2026', STAGE_QA),
]
PIE_DATA = [
    ('Pruebas calidad', 20, STAGE_QA),
    ('Diagnóstico',     30, STAGE_DIAG),
    ('Reparación',      50, STAGE_REP),
]


class ContentArea(BoxLayout):

    def __init__(self, **kwargs):
        kwargs.setdefault('orientation', 'vertical')
        super().__init__(**kwargs)
        self._edit_mode = False
        self._grid      = None
        
        # Agregar fondo con color gris claro - solo esquina superior izquierda redondeada
        # Formato radius: [sup_izq, sup_der, inf_der, inf_izq]
        with self.canvas.before:
            Color(0.93, 0.93, 0.96, 1)
            self._content_bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(20), 0, 0, 0])
        self.bind(
            pos =lambda *_: setattr(self._content_bg, 'pos',  self.pos),
            size=lambda *_: setattr(self._content_bg, 'size', self.size),
        )
        
        self._build()

    # =========================================================================
    #  API PÚBLICA (llamada desde sidebar)
    # =========================================================================

    def enter_edit_mode(self):
        if not self._edit_mode:
            self._edit_mode = True
            self._build()

    def exit_edit_mode(self):
        if self._edit_mode:
            self._edit_mode = False
            if self._grid:
                self._grid.set_edit_mode(False)
            self._build()

    def toggle_edit_mode(self):
        if self._edit_mode:
            self.exit_edit_mode()
        else:
            self.enter_edit_mode()

    # =========================================================================
    #  BUILD
    # =========================================================================

    def _build(self):
        self.clear_widgets()
        pad = rs(6, 8, 10)
        self.padding = [pad, pad]
        self.spacing = dp(6)

        if self._edit_mode:
            self._build_edit_toolbar()
            self._build_edit_canvas()
        else:
            self._build_empty()

    # ── Vista vacía ───────────────────────────────────────────────────────────

    def _build_empty(self):
        # Si hay widgets guardados, mostrarlos en modo vista
        if self._grid and len(self._grid._widgets) > 0:
            self._grid.set_edit_mode(False)
            self.add_widget(self._grid)
            return

        outer = RoundedCard(
            radius=16, bg_color=(0.93, 0.93, 0.96, 1),
            orientation='vertical', size_hint=(1, 1),
        )
        center = BoxLayout(orientation='vertical', spacing=dp(16), padding=dp(48))
        center.add_widget(Widget())

        center.add_widget(Label(
            text='[ ]', font_size=dp(54), bold=True,
            color=(*PRIMARY[:3], 0.20),
        ))

        lbl_t = Label(
            text='Tu tablero está vacío',
            font_size=dp(20), bold=True,
            color=(*TEXT_DARK[:3], 0.40),
            halign='center', valign='middle',
        )
        lbl_t.bind(size=lbl_t.setter('text_size'))
        center.add_widget(lbl_t)

        lbl_s = Label(
            text='Ve al sidebar  →  PERSONALIZACIÓN\n'
                  'Haz clic en cualquier celda de la cuadrícula para agregar un widget',
            font_size=dp(12), color=(*TEXT_GRAY[:3], 0.55),
            halign='center', valign='middle',
        )
        lbl_s.bind(size=lbl_s.setter('text_size'))
        center.add_widget(lbl_s)

        center.add_widget(Widget())
        outer.add_widget(center)
        self.add_widget(outer)

    # ── Modo edición ──────────────────────────────────────────────────────────

    def _build_edit_toolbar(self):
        """
        Toolbar minimalista:
        [hint text]  ·····spacer·····  [✕ Limpiar]  [✓ Guardar]
        Sin botón "Agregar widget" — se agrega haciendo clic en la cuadrícula.
        """
        bar = BoxLayout(
            orientation='horizontal',
            size_hint_y=None, height=dp(38),
            spacing=dp(8),
        )

        hint = Label(
            text='Haz clic en la cuadrícula para agregar  •  '
                  'Arrastra el título para mover  •  '
                  'Arrastra ▪ para redimensionar  •  × para eliminar',
            font_size=dp(9),
            color=(*PRIMARY[:3], 0.60),
            halign='left', valign='middle',
        )
        hint.bind(size=hint.setter('text_size'))
        bar.add_widget(hint)

        bar.add_widget(_ToolBtn(
            '✕  Limpiar todo',
            on_press=self._clear,
            danger=True,
        ))
        bar.add_widget(_ToolBtn(
            '✓  Guardar',
            on_press=self.exit_edit_mode,
            active=True,
        ))
        self.add_widget(bar)

    def _build_edit_canvas(self):
        if self._grid is None:
            from widgets.grid_canvas import GridCanvas
            self._grid = GridCanvas(
                edit_mode=True,
                content_factory=self._make_content,
                size_hint=(1, 1),
            )
        else:
            self._grid.set_edit_mode(True)
        self.add_widget(self._grid)

    def _clear(self, *_):
        if self._grid:
            self._grid.clear_all()

    # =========================================================================
    #  FÁBRICA DE CONTENIDO
    # =========================================================================

    def _make_content(self, widget_id: str):
        mapping = {
            'notificaciones': self._card_notificaciones,
            'asignaciones':   self._card_asignaciones,
            'laboratorio':    lambda **k: self._card_action(
                                  'Laboratorio', 'Comenzar proceso', **k),
            'refacciones':    lambda **k: self._card_action(
                                  'Solicitar refacciones', 'Comenzar proceso', **k),
            'recepcion':      self._card_recepcion,
            'equipos':        self._card_equipos,
            'blank':          lambda **k: Widget(**k),
        }
        fn = mapping.get(widget_id)
        w  = fn() if fn else Widget()
        w.size_hint = (1, 1)
        return w

    # =========================================================================
    #  TARJETAS
    # =========================================================================

    def _card_notificaciones(self, **kw):
        card = RoundedCard(radius=10, orientation='vertical',
                           padding=dp(10), spacing=dp(6), **kw)
        card.add_widget(self._stitle('Notificaciones'))
        for txt in NOTIFICATIONS:
            row = RoundedCard(radius=6, bg_color=CARD_BG,
                              orientation='horizontal',
                              size_hint_y=None, height=dp(42),
                              padding=dp(8), spacing=dp(6))
            row.add_widget(Label(text='●', font_size=dp(8), color=PRIMARY,
                                  size_hint=(None, 1), width=dp(12)))
            lbl = Label(text=txt, font_size=dp(9),
                        color=TEXT_DARK, halign='left', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            row.add_widget(lbl)
            card.add_widget(row)
        card.add_widget(Widget())
        return card

    def _card_asignaciones(self, **kw):
        card = RoundedCard(radius=10, orientation='vertical',
                           padding=dp(10), spacing=dp(4), **kw)
        card.add_widget(self._stitle('Asignaciones'))
        hdr = GridLayout(cols=4, size_hint_y=None, height=dp(22), spacing=dp(4))
        for h in ['Equipo', 'Etapa', 'Entrada', 'Actualización']:
            lbl = Label(text=h, font_size=dp(9), bold=True,
                        color=TEXT_DARK, halign='left', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            hdr.add_widget(lbl)
        card.add_widget(hdr)
        for equipo, etapa, entrada, actual, col in ASSIGNMENTS:
            row = GridLayout(cols=4, size_hint_y=None, height=dp(32), spacing=dp(4))
            lbl_eq = Label(text=equipo, font_size=dp(9),
                           color=TEXT_DARK, halign='left', valign='middle')
            lbl_eq.bind(size=lbl_eq.setter('text_size'))
            row.add_widget(lbl_eq)
            row.add_widget(self._badge(etapa, col))
            row.add_widget(Label(text=entrada, font_size=dp(9), color=TEXT_GRAY))
            row.add_widget(Label(text=actual,  font_size=dp(9), color=TEXT_GRAY))
            card.add_widget(row)
        card.add_widget(Widget())
        return card

    def _card_action(self, title, subtitle, **kw):
        card = RoundedCard(radius=10, orientation='vertical',
                           padding=dp(12), spacing=dp(4), **kw)
        card.add_widget(self._stitle(title))
        lbl = Label(text=subtitle, font_size=dp(11),
                    color=PRIMARY, italic=True,
                    halign='left', valign='middle')
        lbl.bind(size=lbl.setter('text_size'))
        card.add_widget(lbl)
        card.add_widget(Widget())
        return card

    def _card_recepcion(self, **kw):
        card = RoundedCard(radius=10, orientation='vertical',
                           padding=dp(12), spacing=dp(4), **kw)
        card.add_widget(self._stitle('Recepción de productos'))
        stats = BoxLayout(orientation='horizontal', spacing=dp(8))
        for num, label in [('17', 'nuevas ordenes de trabajo'),
                            ('21', 'productos en diagnóstico'),
                            ('3',  'pendientes de liberación')]:
            col = BoxLayout(orientation='vertical', spacing=dp(2))
            col.add_widget(Label(text=num, font_size=dp(26),
                                  bold=True, color=PRIMARY))
            lbl = Label(text=label, font_size=dp(9),
                        color=TEXT_GRAY, halign='center', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            col.add_widget(lbl)
            stats.add_widget(col)
        card.add_widget(stats)
        return card

    def _card_equipos(self, **kw):
        card = RoundedCard(radius=10, orientation='horizontal',
                           padding=dp(8), spacing=dp(6), **kw)
        left = BoxLayout(orientation='vertical', size_hint_x=.52)
        left.add_widget(self._stitle('Equipos'))
        left.add_widget(PieChartWidget(data=PIE_DATA, hole=0.0, size_hint=(1, 1)))
        card.add_widget(left)
        right = BoxLayout(orientation='vertical', size_hint_x=.48,
                          spacing=dp(4), padding=[0, dp(12)])
        for pct, label, col in [('20.0%', 'Pruebas calidad', STAGE_QA),
                                  ('30.0%', 'Diagnóstico',    STAGE_DIAG),
                                  ('50.0%', 'Reparación',     STAGE_REP)]:
            row = BoxLayout(orientation='horizontal', spacing=dp(4),
                            size_hint_y=None, height=dp(18))
            row.add_widget(Label(text='●', font_size=dp(9), color=col,
                                  size_hint=(None, 1), width=dp(14)))
            lbl = Label(text=f'{pct} {label}', font_size=dp(8),
                        color=TEXT_DARK, halign='left', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            row.add_widget(lbl)
            right.add_widget(row)
        right.add_widget(Widget())
        card.add_widget(right)
        return card

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _stitle(self, text):
        lbl = Label(text=text, font_size=dp(11), bold=True,
                    color=TEXT_DARK, halign='left', valign='middle',
                    size_hint_y=None, height=dp(22))
        lbl.bind(size=lbl.setter('text_size'))
        return lbl

    def _badge(self, text, color):
        box = BoxLayout(size_hint_y=None, height=dp(26), padding=[dp(2), dp(2)])
        inner = RoundedCard(radius=6, bg_color=color,
                            orientation='horizontal', padding=[dp(6), dp(2)])
        inner.add_widget(Label(text=text, font_size=dp(8),
                                color=WHITE, bold=True))
        box.add_widget(inner)
        return box

    def refresh(self):
        self._build()


# ── Botón de toolbar ──────────────────────────────────────────────────────────

class _ToolBtn(BoxLayout):
    def __init__(self, text, on_press=None, active=False, danger=False, **kw):
        kw.setdefault('size_hint', (None, 1))
        kw.setdefault('padding',   [dp(14), dp(4)])
        super().__init__(**kw)
        self._cb = on_press

        if danger:
            bg, tc = (1.0, 0.28, 0.28, 0.12), (0.85, 0.15, 0.15, 1)
        elif active:
            bg, tc = (*PRIMARY[:3], 0.15), PRIMARY
        else:
            bg, tc = (1, 1, 1, 1), TEXT_DARK

        self._bg = bg
        lbl = Label(text=text, font_size=dp(11), bold=active,
                    color=tc, halign='center', valign='middle')
        lbl.bind(size=lbl.setter('text_size'))
        self.add_widget(lbl)
        self.width = dp(max(len(text) * 7, 60) + 28)
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self._bg)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self._cb:
            self._cb()
            return True
        return super().on_touch_down(touch)