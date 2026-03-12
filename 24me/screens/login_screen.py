"""
screens/login_screen.py

Layout responsivo:
  LG / MD  →  tarjeta centrada, círculos decorativos
  SM / XS  →  ocupa todo el alto, sin decoraciones laterales
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout   import FloatLayout
from kivy.uix.boxlayout     import BoxLayout
from kivy.uix.label         import Label
from kivy.uix.textinput     import TextInput
from kivy.uix.widget        import Widget
from kivy.graphics          import Color, Rectangle, Ellipse, RoundedRectangle
from kivy.metrics           import dp, sp
from kivy.animation         import Animation
from kivy.core.window       import Window

from widgets import RoundedCard, StyledButton
from utils   import (
    PRIMARY, WHITE, TEXT_DARK, TEXT_GRAY, INPUT_BG, TEXT_ERROR, APP_BG,
    Breakpoint, rs, rf,
)


# ── TextInput con Tab para cambiar de campo ───────────────────────────────────

class TabInput(TextInput):
    """TextInput que al presionar Tab enfoca el siguiente campo y Enter dispara el login."""
    next_widget  = None   # referencia al siguiente campo
    login_cb     = None   # callback para ejecutar al presionar Enter

    def keyboard_on_key_down(self, window, keycode, text, modifiers):
        if keycode[1] == 'tab':
            if self.next_widget:
                self.next_widget.focus = True
            return True
        if keycode[1] == 'enter' or keycode[1] == 'numpadenter':
            if self.login_cb:
                self.login_cb()
            return True
        return super().keyboard_on_key_down(window, keycode, text, modifiers)


# ── Credenciales de demostración ──────────────────────────────────────────────
DEMO_USER = 'admin'
DEMO_PASS = '1234'


class LoginScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._root = FloatLayout()
        self.add_widget(self._root)
        self._build()
        Window.bind(on_resize=self._on_resize)

    # ── Construcción inicial ──────────────────────────────────────────────────

    def _build(self):
        self._root.clear_widgets()

        # Fondo de pantalla completa
        with self._root.canvas.before:
            Color(*APP_BG)
            self._bg_rect = Rectangle(pos=self._root.pos,
                                      size=self._root.size)
        self._root.bind(
            pos =lambda *_: setattr(self._bg_rect, 'pos',  self._root.pos),
            size=lambda *_: setattr(self._bg_rect, 'size', self._root.size),
        )

        # Decoraciones sólo en pantallas grandes
        if not Breakpoint.is_sm():
            self._add_deco(self._root)

        # Tarjeta de login
        card_w = self._card_width()
        card_h = self._card_height()

        self._card = RoundedCard(
            bg_color=WHITE, radius=22,
            orientation='vertical',
            size_hint=(None, None),
            size=(card_w, card_h),
            pos_hint={'center_x': .5, 'center_y': .5},
            padding=dp(36), spacing=dp(12),
        )
        self._root.add_widget(self._card)
        self._populate_card(self._card)

    def _populate_card(self, card):
        # ── Logo ──────────────────────────────────────────────────────────────
        logo_box = BoxLayout(orientation='vertical',
                             size_hint_y=None, height=dp(70), spacing=dp(4))
        logo_box.add_widget(Label(
            text='24me', font_size=rf(24, 28, 32),
            bold=True, color=PRIMARY,
        ))
        logo_box.add_widget(Label(
            text='Tu ERP personal', font_size=rf(9, 10, 11),
            color=TEXT_GRAY,
        ))
        card.add_widget(logo_box)
        card.add_widget(Widget(size_hint_y=None, height=dp(8)))

        # ── Campo usuario ─────────────────────────────────────────────────────
        card.add_widget(self._field_label('Usuario'))
        self.inp_user = self._make_input('Ingresa tu usuario', False)
        card.add_widget(self.inp_user)

        # ── Campo contraseña ──────────────────────────────────────────────────
        card.add_widget(self._field_label('Contraseña'))
        self.inp_pass = self._make_input('••••••••', True)
        card.add_widget(self.inp_pass)

        # Conectar Tab: usuario → contraseña → login
        self.inp_user.next_widget = self.inp_pass
        self.inp_pass.next_widget = self.inp_user   # ciclo
        # Enter en cualquier campo dispara el login
        self.inp_user.login_cb = self._do_login
        self.inp_pass.login_cb = self._do_login

        # ── Mensaje error ─────────────────────────────────────────────────────
        self.lbl_error = Label(
            text='', font_size=rf(9, 10, 11),
            color=TEXT_ERROR,
            size_hint_y=None, height=dp(18),
        )
        card.add_widget(self.lbl_error)

        card.add_widget(Widget(size_hint_y=None, height=dp(4)))

        # ── Botón ─────────────────────────────────────────────────────────────
        btn = StyledButton(
            text='INICIAR SESIÓN',
            font_size=rf(11, 12, 13),
            size_hint_y=None, height=dp(46),
            bg_color=PRIMARY,
        )
        btn.bind(on_press=self._do_login)
        card.add_widget(btn)

        # ── Link ──────────────────────────────────────────────────────────────
        card.add_widget(Label(
            text='[color=6b63ff]¿Olvidaste tu contraseña?[/color]',
            markup=True, font_size=rf(9, 10, 11),
            size_hint_y=None, height=dp(20),
        ))

    # ── Helpers de construcción ───────────────────────────────────────────────

    def _field_label(self, text) -> Label:
        lbl = Label(
            text=text, font_size=rf(9, 10, 11), bold=True,
            color=TEXT_DARK, halign='left', valign='middle',
            size_hint_y=None, height=dp(16),
        )
        lbl.bind(size=lbl.setter('text_size'))
        return lbl

    def _make_input(self, hint: str, is_pass: bool) -> TabInput:
        return TabInput(
            hint_text=hint, password=is_pass,
            multiline=False,
            font_size=rf(11, 12, 13),
            size_hint_y=None, height=dp(44),
            background_normal='', background_active='',
            background_color=INPUT_BG,
            foreground_color=TEXT_DARK,
            hint_text_color=TEXT_GRAY,
            padding=[dp(14), dp(12)],
            cursor_color=PRIMARY,
        )

    def _add_deco(self, parent):
        """Círculos decorativos de fondo."""
        with parent.canvas.before:
            Color(0.55, 0.52, 1.0, 0.22)
            Ellipse(pos=(-dp(50), Window.height - dp(110)),
                    size=(dp(200), dp(200)))
            Color(0.55, 0.52, 1.0, 0.15)
            Ellipse(pos=(Window.width - dp(130), -dp(70)),
                    size=(dp(260), dp(260)))

    def _card_width(self) -> float:
        bp = Breakpoint.current()
        if bp == 'xs':
            return Window.width * 0.92
        if bp == 'sm':
            return min(Window.width * 0.78, dp(380))
        return dp(360)

    def _card_height(self) -> float:
        return min(Window.height * 0.88, dp(480))

    # ── Lógica de login ───────────────────────────────────────────────────────

    def _do_login(self, *_):
        user = self.inp_user.text.strip()
        pwd  = self.inp_pass.text.strip()

        if user == DEMO_USER and pwd == DEMO_PASS:
            self.lbl_error.text = ''
            Animation(opacity=0, duration=.35).start(self)
            from kivy.clock import Clock
            Clock.schedule_once(lambda *_: self._navigate(), .38)
        else:
            self.lbl_error.text = 'Usuario o contraseña incorrectos'
            # Animación de sacudida en el campo
            orig_x = self.inp_user.x
            (
                Animation(x=orig_x + dp(8),  duration=.06) +
                Animation(x=orig_x - dp(8),  duration=.06) +
                Animation(x=orig_x + dp(5),  duration=.05) +
                Animation(x=orig_x,           duration=.05)
            ).start(self.inp_user)

    def _navigate(self):
        self.opacity = 1
        self.manager.current = 'main'

    # ── Responsividad dinámica ────────────────────────────────────────────────

    def _on_resize(self, _win, _w, _h):
        """Reconstruye el layout cuando cambia el tamaño de ventana."""
        self._build()

    def on_leave(self, *_):
        Window.unbind(on_resize=self._on_resize)

    def on_pre_enter(self, *_):
        Window.bind(on_resize=self._on_resize)
    
    def on_enter(self, *_):
        """Dar foco al campo de usuario cuando se muestra la pantalla."""
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: setattr(self.inp_user, 'focus', True), 0.1)