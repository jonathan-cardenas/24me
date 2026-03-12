"""
widgets/widget_canvas.py
Lienzo libre donde se colocan los ResizableWidgets.

Características:
- Cuadrícula de fondo visual (snap opcional)
- Botón para añadir nuevo widget
- Menú de selección de tipo y tamaño inicial
- Los widgets flotan libremente sobre el lienzo
"""

from kivy.uix.floatlayout  import FloatLayout
from kivy.uix.boxlayout    import BoxLayout
from kivy.uix.gridlayout   import GridLayout
from kivy.uix.scrollview   import ScrollView
from kivy.uix.label        import Label
from kivy.uix.widget       import Widget
from kivy.uix.popup        import Popup
from kivy.graphics         import Color, Line, Rectangle, RoundedRectangle, Ellipse
from kivy.metrics          import dp
from kivy.core.window      import Window

from widgets.resizable_widget import ResizableWidget
from utils import PRIMARY, WHITE, TEXT_DARK, TEXT_GRAY, PRIMARY_MUTED, CONTENT_BG

GRID_STEP = dp(30)

# ── Catálogo de tipos de widget disponibles ───────────────────────────────────
WIDGET_CATALOG = [
    {
        'id':    'notificaciones',
        'label': 'Notificaciones',
        'icon':  '🔔',
        'w':     dp(340), 'h': dp(260),
    },
    {
        'id':    'asignaciones',
        'label': 'Asignaciones',
        'icon':  '📋',
        'w':     dp(520), 'h': dp(260),
    },
    {
        'id':    'laboratorio',
        'label': 'Laboratorio',
        'icon':  '🔬',
        'w':     dp(260), 'h': dp(100),
    },
    {
        'id':    'refacciones',
        'label': 'Solicitar refacciones',
        'icon':  '🔧',
        'w':     dp(260), 'h': dp(100),
    },
    {
        'id':    'recepcion',
        'label': 'Recepción de productos',
        'icon':  '📦',
        'w':     dp(460), 'h': dp(130),
    },
    {
        'id':    'equipos',
        'label': 'Equipos (gráfica)',
        'icon':  '📊',
        'w':     dp(300), 'h': dp(200),
    },
    {
        'id':    'blank',
        'label': 'Widget en blanco',
        'icon':  '⬜',
        'w':     dp(260), 'h': dp(180),
    },
]


class WidgetCanvas(FloatLayout):
    """
    Lienzo libre para widgets arrastrables/redimensionables.
    """

    def __init__(self, widget_factory=None, **kw):
        super().__init__(**kw)
        self._factory    = widget_factory   # función(widget_id) → Widget de contenido
        self._widgets    = []
        self._next_pos   = [dp(20), None]   # x, y calculado en _place_next

        self.bind(pos=self._draw_grid, size=self._draw_grid)

    # ── Cuadrícula de fondo ───────────────────────────────────────────────────

    def _draw_grid(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            # Fondo del lienzo
            Color(0.91, 0.91, 0.94, 1)
            Rectangle(pos=self.pos, size=self.size)
            # Líneas de cuadrícula
            Color(0.82, 0.82, 0.86, 1)
            x = self.x
            while x <= self.x + self.width:
                Line(points=[x, self.y, x, self.y + self.height], width=0.8)
                x += GRID_STEP
            y = self.y
            while y <= self.y + self.height:
                Line(points=[self.x, y, self.x + self.width, y], width=0.8)
                y += GRID_STEP

    # ── API pública ───────────────────────────────────────────────────────────

    def add_widget_of_type(self, catalog_item: dict):
        """Crea y añade un ResizableWidget del tipo dado."""
        w = catalog_item['w']
        h = catalog_item['h']
        pos = self._next_pos_for(w, h)

        content = None
        if self._factory:
            content = self._factory(catalog_item['id'])

        rw = ResizableWidget(
            title=catalog_item['label'],
            content=content,
            size=(w, h),
            pos=pos,
            on_change=self._on_widget_changed,
        )
        self._widgets.append(rw)
        self.add_widget(rw)

    def open_add_dialog(self):
        """Abre popup para elegir tipo y agregar un widget."""
        _AddWidgetDialog(
            catalog=WIDGET_CATALOG,
            on_select=self.add_widget_of_type,
        ).open()

    def clear_all(self):
        for w in list(self._widgets):
            self.remove_widget(w)
        self._widgets.clear()
        self._next_pos = [dp(20), None]

    # ── Posicionamiento automático (cascada) ──────────────────────────────────

    def _next_pos_for(self, w, h):
        offset = len(self._widgets) * dp(28)
        base_x = self.x + dp(20) + offset
        base_y = self.y + self.height - h - dp(20) - offset
        # Mantener dentro del lienzo
        base_x = min(base_x, self.x + self.width  - w - dp(10))
        base_y = max(base_y, self.y + dp(10))
        return (base_x, base_y)

    def _on_widget_changed(self, widget):
        pass  # hook para guardar layout futuro


# ── Diálogo para agregar widget ───────────────────────────────────────────────

class _AddWidgetDialog(Popup):

    def __init__(self, catalog, on_select, **kw):
        kw.setdefault('title',           'Agregar widget')
        kw.setdefault('size_hint',       (None, None))
        kw.setdefault('size',            (dp(420), dp(400)))
        kw.setdefault('separator_color', (*PRIMARY[:3], 1))
        super().__init__(**kw)

        self._catalog   = catalog
        self._on_select = on_select

        root = BoxLayout(orientation='vertical', spacing=dp(10),
                         padding=dp(12))

        lbl = Label(
            text='Elige el tipo de widget a agregar:',
            font_size=dp(12), color=TEXT_DARK,
            size_hint_y=None, height=dp(28),
            halign='left', valign='middle',
        )
        lbl.bind(size=lbl.setter('text_size'))
        root.add_widget(lbl)

        # Grid de opciones
        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))

        for item in catalog:
            btn = _CatalogButton(item, on_select=self._select)
            grid.add_widget(btn)

        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(grid)
        root.add_widget(scroll)

        # Botón cancelar
        cancel = _FlatButton(text='Cancelar', font_size=dp(12),
                              color=TEXT_GRAY, size_hint_y=None, height=dp(36))
        cancel.bind(on_press=lambda *_: self.dismiss())
        root.add_widget(cancel)

        self.content = root

    def _select(self, item):
        self.dismiss()
        self._on_select(item)


class _CatalogButton(BoxLayout):
    """Tarjeta seleccionable del catálogo."""

    def __init__(self, item, on_select, **kw):
        kw.setdefault('orientation', 'vertical')
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', dp(80))
        kw.setdefault('padding', dp(8))
        kw.setdefault('spacing', dp(4))
        super().__init__(**kw)
        self._item      = item
        self._on_select = on_select

        self.add_widget(Label(text=item['icon'],  font_size=dp(24),
                               size_hint_y=.5))
        lbl = Label(text=item['label'], font_size=dp(10),
                    color=TEXT_DARK, halign='center', valign='middle',
                    size_hint_y=.5)
        lbl.bind(size=lbl.setter('text_size'))
        self.add_widget(lbl)

        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*PRIMARY_MUTED)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self._on_select(self._item)
            return True
        return super().on_touch_down(touch)


class _FlatButton(Label):
    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.dispatch('on_press')
            return True
        return super().on_touch_down(touch)

    def on_press(self):
        pass
