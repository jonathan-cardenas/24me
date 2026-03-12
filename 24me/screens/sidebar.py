"""
screens/sidebar.py
Sidebar responsivo:
- Perfil: siempre visible, avatar se encoge gradualmente, nombre siempre
- Botones: texto se reduce, luego solo icono centrado
- Calendario: siempre visible
"""

import os
from kivy.uix.boxlayout    import BoxLayout
from kivy.uix.label        import Label
from kivy.uix.widget       import Widget
from kivy.uix.floatlayout  import FloatLayout
from kivy.uix.image        import Image
from kivy.graphics         import Color, Rectangle, Ellipse, RoundedRectangle
from kivy.graphics         import StencilPush, StencilUse, StencilPop, StencilUnUse
from kivy.metrics          import dp
from kivy.core.window      import Window


from widgets import MiniCalendar
from utils   import (
    PRIMARY, PRIMARY_MUTED, WHITE, TEXT_GRAY,
    Breakpoint, sidebar_width, rf,
)

PROFILE_IMAGE_PATH = 'assets/profile_img.png'   # ← pon aquí la ruta a tu imagen
PROFILE_NAME       = 'Nombre Usuario'

MENU_ITEMS = [
    ('[/]', 'PERSONALIZACIÓN'),
    ('[o]', 'NOTIFICACIONES'),
    ('[*]', 'CONFIGURACIÓN'),
    ('[~]', 'SEGURIDAD'),
    ('[o]', 'AYUDA'),
]

# Umbrales de altura para el avatar
_AV_FULL  = dp(650)   # avatar tamaño completo dp(70)
_AV_MED   = dp(500)   # avatar mediano dp(40)
_AV_SMALL = dp(380)   # avatar mínimo dp(24) — por debajo solo nombre


class SidebarItem(BoxLayout):

    def __init__(self, icon_text, label_text, active=False,
                 on_press_cb=None, **kw):
        kw.setdefault('orientation', 'horizontal')
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', dp(32))
        kw.setdefault('padding', [dp(8), dp(4)])
        kw.setdefault('spacing', dp(6))
        super().__init__(**kw)

        self._active     = active
        self._on_press   = on_press_cb
        self._label_text = label_text
        self._compact    = False

        self._icon = Label(
            text=icon_text,
            font_size=rf(10, 11, 11),
            size_hint=(None, 1), width=dp(26),
            color=PRIMARY, bold=True,
            halign='center', valign='middle',
        )
        self._lbl = Label(
            text=label_text,
            font_size=rf(9, 10, 10),
            halign='left', valign='middle',
            color=PRIMARY, bold=True,
        )
        self._lbl.bind(size=self._lbl.setter('text_size'))

        self.add_widget(self._icon)
        self.add_widget(self._lbl)
        self.bind(pos=self._draw, size=self._draw)
        self._draw()

    def set_active(self, val):
        self._active = val
        self._draw()

    def set_compact(self, compact: bool):
        """True → solo icono centrado ocupando todo el ancho; False → icono + texto."""
        self._compact = compact
        if compact:
            self._lbl.opacity      = 0
            self._lbl.size_hint_x  = 0.001   # casi invisible, no ocupa espacio visual
            self._icon.size_hint   = (1, 1)   # toma todo el ancho
            self._icon.width       = 0        # ignorado cuando size_hint_x=1
            self._icon.halign      = 'center'
            self._icon.text_size   = (None, None)
            self.padding           = [0, dp(4)]
        else:
            self._lbl.opacity      = 1
            self._lbl.size_hint_x  = 1
            self._icon.size_hint   = (None, 1)
            self._icon.width       = dp(26)
            self._icon.halign      = 'center'
            self._icon.text_size   = (None, None)
            self.padding           = [dp(8), dp(4)]
        self._icon.texture_update()

    def set_label_font(self, size: float):
        self._lbl.font_size = size

    def _draw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*PRIMARY_MUTED) if self._active else Color(1, 1, 1, 0)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self._on_press:
                self._on_press(self)
            return True
        return super().on_touch_down(touch)


class Sidebar(BoxLayout):

    def __init__(self, on_item_selected=None, **kwargs):
        kwargs.setdefault('orientation', 'vertical')
        super().__init__(**kwargs)
        self._on_selected  = on_item_selected
        self._items        = []
        self._active_idx   = 0
        self._profile_card = None
        self._avatar_wrap  = None
        self._build()
        Window.bind(on_resize=self._on_window_resize)

    # ── Resize ────────────────────────────────────────────────────────────────

    def _on_window_resize(self, _win, w, h):
        self._adapt_profile(h)
        self._adapt_buttons(w)

    def _adapt_profile(self, win_h=None):
        """
        Orden de reducción por altura:
        1. >= 700dp : calendario visible + imagen 3/4 + texto 1/4
        2. 560-700dp: calendario oculto, imagen 3/4 + texto 1/4
        3. 480-560dp: calendario oculto, imagen sola (sin texto)
        4. < 480dp  : sidebar oculto (manejado en main_screen)
        La imagen NUNCA sobresale su contenedor.
        """
        if self._profile_card is None or self._avatar_wrap is None:
            return
        if win_h is None:
            win_h = Window.height

        # ── Calendario ────────────────────────────────────────────────────────
        show_cal = win_h >= dp(700)
        if hasattr(self, '_calendar') and self._calendar:
            self._calendar.opacity = 1 if show_cal else 0
            self._calendar.size_hint_y = None if show_cal else None
            self._calendar.height = self._calendar.height if show_cal else 0
            self._cal_spacer.height = dp(12) if show_cal else 0

        # ── Perfil ────────────────────────────────────────────────────────────
        if win_h >= dp(560):
            # imagen 3/4 + texto 1/4
            self._avatar_wrap.size_hint_y = 0.75
            self._avatar_wrap.opacity     = 1
            if hasattr(self, '_profile_bottom'):
                self._profile_bottom.size_hint_y = 0.25
                self._profile_bottom.opacity      = 1
        elif win_h >= dp(480):
            # solo imagen, ocupa la card completa
            self._avatar_wrap.size_hint_y = 1
            self._avatar_wrap.opacity     = 1
            if hasattr(self, '_profile_bottom'):
                self._profile_bottom.size_hint_y = 0.0001
                self._profile_bottom.opacity      = 0

    def _adapt_buttons(self, win_w=None):
        """
        Reduce fuente progresivamente entre dp(220) y dp(170),
        luego solo icono centrado.
        """
        sw = self.width if self.width > 0 else sidebar_width()

        if sw >= dp(220):
            font = rf(9, 10, 10)
            for item in self._items:
                item.set_compact(False)
                item.set_label_font(font)
        elif sw >= dp(170):
            t    = (sw - dp(170)) / (dp(220) - dp(170))
            font = dp(7) + t * (dp(10) - dp(7))
            for item in self._items:
                item.set_compact(False)
                item.set_label_font(font)
        else:
            for item in self._items:
                item.set_compact(True)

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self):
        self._profile_card = None
        self._avatar_wrap  = None
        self.clear_widgets()
        self._items.clear()

        self.canvas.before.clear()
        with self.canvas.before:
            Color(*WHITE)
            # Solo redondear esquina inferior izquierda: [sup_izq, sup_der, inf_der, inf_izq]
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[0, 0, 0, dp(20)])
        self.bind(
            pos =lambda *_: setattr(self._bg, 'pos',  self.pos),
            size=lambda *_: setattr(self._bg, 'size', self.size),
        )

        sw = sidebar_width()
        self.size_hint = (None, 1)
        self.width     = sw
        if sw == 0:
            return

        self.padding = [dp(18), dp(12)]
        self.spacing = dp(4)

        # Tarjeta de perfil (siempre visible)
        self._add_profile_card()
        self.add_widget(Widget(size_hint_y=None, height=dp(8)))

        # Botones
        for idx, (icon, label) in enumerate(MENU_ITEMS):
            item = SidebarItem(
                icon_text=icon,
                label_text=label,
                active=True,
                on_press_cb=lambda it, i=idx: self._select(i),
            )
            self._items.append(item)
            self.add_widget(item)
            if idx < len(MENU_ITEMS) - 1:
                self.add_widget(Widget(size_hint_y=None, height=dp(4)))

        # Spacer flexible — empuja el calendario hacia abajo
        self._cal_spacer = Widget(size_hint_y=None, height=dp(12))
        self.add_widget(self._cal_spacer)

        # Calendario — se oculta primero al reducir altura
        self._calendar = MiniCalendar(on_date_click=self._on_calendar_click)
        self.add_widget(self._calendar)
        self.add_widget(Widget(size_hint_y=None, height=dp(8)))

        # Aplicar estado responsivo inicial
        self._adapt_profile(Window.height)
        self._adapt_buttons(sw)

    # ── Tarjeta de perfil ─────────────────────────────────────────────────────

    def _add_profile_card(self):
        # Card ocupa todo el espacio flexible del sidebar
        self._profile_card = BoxLayout(
            orientation='vertical',
            size_hint_y=0.7,
            padding=[dp(6), dp(14), dp(6), dp(2)],
            spacing=dp(14),
        )
        card = self._profile_card

        with card.canvas.before:
            Color(*PRIMARY_MUTED)
            self._profile_bg = RoundedRectangle(
                pos=card.pos, size=card.size, radius=[dp(12)])
        card.bind(
            pos =lambda w, v: setattr(self._profile_bg, 'pos',  v),
            size=lambda w, v: setattr(self._profile_bg, 'size', v),
        )

        # ── Imagen: 3/4 del alto de la card ──────────────────────────────────
        self._avatar_wrap = FloatLayout(size_hint=(1, 0.75))
        # El _CircularAvatar se auto-dimensiona al FloatLayout en _resize_avatar
        self._avatar_child = _CircularAvatar(
            source=PROFILE_IMAGE_PATH,
            size_hint=(None, None),
            pos_hint={'center_x': .5, 'center_y': .5},
        )
        self._avatar_wrap.add_widget(self._avatar_child)
        self._avatar_wrap.bind(size=self._resize_avatar, pos=self._resize_avatar)
        card.add_widget(self._avatar_wrap)

        # ── Texto: 1/4 del alto — sin spacer superior, solo nombre + pequeño inferior
        self._profile_bottom = BoxLayout(orientation='vertical', size_hint=(1, 0.25))
        bottom = self._profile_bottom
        lbl = Label(
            text=PROFILE_NAME,
            font_size=rf(13, 14, 15),
            bold=True, color=PRIMARY,
            halign='center', valign='top',
            size_hint=(1, 1),
        )
        lbl.bind(size=lbl.setter('text_size'))
        bottom.add_widget(lbl)
        card.add_widget(bottom)

        self.add_widget(card)

    def _resize_avatar(self, wrap, *_):
        """Imagen circular siempre dentro del contenedor, con margen."""
        # padding lateral de la card es dp(6) a cada lado → total dp(12)
        # margen extra dp(8) para no pegarse a los bordes
        margin = dp(20)
        size = min(wrap.width - margin, wrap.height - margin)
        if size > dp(10):
            self._avatar_child.size = (size, size)


    def _make_avatar_widget(self, size):
        if PROFILE_IMAGE_PATH and os.path.isfile(PROFILE_IMAGE_PATH):
            return Image(
                source=PROFILE_IMAGE_PATH,
                allow_stretch=True, keep_ratio=True,
                size_hint=(None, None), size=(size, size),
                pos_hint={'center_x': .5, 'center_y': .5},
            )

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _on_calendar_click(self):
        pass

    def _select(self, idx):
        for item in self._items:
            item.set_active(True)
        self._active_idx = idx
        if self._on_selected:
            self._on_selected(idx, MENU_ITEMS[idx][1])

    def refresh(self):
        self._build()


class _CircularAvatar(Widget):
    """
    Imagen circular recortada con stencil nativo.
    Muestra la imagen si existe, sin placeholder de icono generado.
    """

    def __init__(self, source='', **kw):
        super().__init__(**kw)
        self._source  = source
        self._texture = None
        self.bind(pos=self._draw, size=self._draw)
        # Intentar cargar en cuanto se instancia
        self._load_texture()

    def _load_texture(self):
        if self._texture:
            return   # ya cargada
        if not self._source:
            return
        # Resolver ruta absoluta desde el directorio del script principal
        path = self._source
        if not os.path.isabs(path):
            base = os.path.dirname(os.path.abspath(__file__))
            # subir un nivel (screens → proyecto)
            base = os.path.dirname(base)
            path = os.path.join(base, self._source)
        if not os.path.isfile(path):
            print(f'[Avatar] Archivo no encontrado: {path}')
            return
        try:
            from kivy.core.image import Image as CoreImage
            self._texture = CoreImage(path).texture
        except Exception as e:
            print(f'[Avatar] Error cargando imagen: {e}')

    def _draw(self, *_):
        if self.width < 2 or self.height < 2:
            return
        self._load_texture()
        self.canvas.clear()

        if self._texture:
            with self.canvas:
                StencilPush()
                Color(1, 1, 1, 1)
                Ellipse(pos=self.pos, size=self.size)
                StencilUse()
                Color(1, 1, 1, 1)
                Rectangle(pos=self.pos, size=self.size, texture=self._texture)
                StencilUnUse()
                Ellipse(pos=self.pos, size=self.size)
                StencilPop()
        # Si no hay textura: no dibuja nada (fondo de la card visible)