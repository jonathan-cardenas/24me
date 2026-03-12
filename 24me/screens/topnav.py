"""
screens/topnav.py
Versión simplificada — Labels directos, sin FloatLayout anidado.
Fondo blanco en canvas.before del BoxLayout externo.
SIN iconos (solo texto).
"""

from kivy.uix.boxlayout  import BoxLayout
from kivy.uix.label       import Label
from kivy.uix.widget      import Widget
from kivy.graphics        import Color, RoundedRectangle
from kivy.metrics         import dp
from kivy.core.window     import Window

from utils import PRIMARY, TEXT_GRAY, WHITE, Breakpoint, rf, sidebar_width


NAV_ITEMS_LG = ['PRINCIPAL', 'FINANZAS', 'BITACORA', 'DEPORTE', 'OTRO']
NAV_ITEMS_MD = ['PRINCIPAL', 'FINANZAS', 'BITACORA', 'DEPORTE']
NAV_ITEMS_SM = ['PRINCIPAL', 'FINANZAS', 'BITACORA']
NAV_ITEMS_XS = ['PRINCIPAL', 'FINANZAS']


class ClickableLabel(Label):
    """Label que detecta toque y llama a on_activate(self)."""

    def __init__(self, on_activate=None, **kw):
        super().__init__(**kw)
        self._on_activate = on_activate

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self._on_activate:
                self._on_activate(self)
            return True
        return super().on_touch_down(touch)


class TopNav(BoxLayout):

    def __init__(self, on_nav_change=None, **kw):
        kw.setdefault('orientation', 'horizontal')
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', dp(44))
        super().__init__(**kw)

        self._items: list[ClickableLabel] = []
        self._active_name = None
        self._on_nav_change = on_nav_change

        self._build()

    def _build(self):

        self.clear_widgets()
        self._items.clear()
        self.canvas.before.clear()

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(20), dp(20), 0, 0],
            )

        self.bind(
            pos=lambda *_: setattr(self._bg, 'pos', self.pos),
            size=lambda *_: setattr(self._bg, 'size', self.size),
        )

        bp = Breakpoint.current()

        names = (
            NAV_ITEMS_LG if bp == 'lg'
            else NAV_ITEMS_MD if bp == 'md'
            else NAV_ITEMS_SM if bp == 'sm'
            else NAV_ITEMS_XS
        )

        n = len(names)

        from utils import sidebar_visible
        sw = sidebar_width() if sidebar_visible() else 0

        left_pad  = sw + dp(12)
        right_pad = dp(16)

        avail = Window.width - left_pad - right_pad

        # Anchos de referencia
        W_FULL = dp(80) if bp == 'lg' else dp(68)
        W_MIN  = dp(44)

        S_FULL = dp(24)
        S_MIN  = dp(4)

        needed_full = n * W_FULL + (n - 1) * S_FULL
        needed_min  = n * W_MIN  + (n - 1) * S_MIN

        if avail >= needed_full:

            item_w  = W_FULL
            spacing = S_FULL

        elif avail >= needed_min:

            t       = (avail - needed_min) / (needed_full - needed_min)
            item_w  = W_MIN  + t * (W_FULL - W_MIN)
            spacing = S_MIN  + t * (S_FULL - S_MIN)

        else:

            item_w  = W_MIN
            spacing = S_MIN

        fs = rf(9, 10, 11)

        self.padding = [left_pad, dp(6), right_pad, dp(0)]
        self.spacing = spacing

        for i, name in enumerate(names):

            active = (self._active_name == name) if self._active_name else (i == 0)

            lbl = ClickableLabel(
                text=name,
                font_size=fs,
                color=(0.42, 0.39, 1.0, 1) if active else (0.50, 0.50, 0.55, 1),
                size_hint_x=None,
                width=item_w,
                halign='center',
                valign='middle',
                on_activate=self._on_item_press,
            )

            lbl._nav_name = name

            lbl.bind(size=lbl.setter('text_size'))

            self._items.append(lbl)
            self.add_widget(lbl)

        self.add_widget(Widget())

    def _on_item_press(self, pressed: ClickableLabel):

        self._active_name = pressed._nav_name
        
        # Notificar al padre sobre el cambio de navegación
        if self._on_nav_change:
            self._on_nav_change(self._active_name)

        # Actualizar colores de todos los items
        for lbl in self._items:
            active = (lbl is pressed)
            lbl.color = (0.42, 0.39, 1.0, 1) if active else (0.50, 0.50, 0.55, 1)

    def refresh(self):
        self._build()