"""
app.py
Clase principal de la aplicación 24me.
ERP personal — Principal, Deporte, Diario, Finanzas, Notas, Listas.
"""

from kivy.app               import App
from kivy.uix.screenmanager import ScreenManager, FadeTransition
from kivy.core.window       import Window

from screens import LoginScreen, MainScreen
from utils   import APP_BG


class App24me(App):

    def build(self):
        Window.clearcolor = APP_BG
        Window.maximize()

        # Tamaño mínimo = 1/2 del ancho y 1/2 del alto de la pantalla
        from kivy.utils import platform
        try:
            from screeninfo import get_monitors
            m = get_monitors()[0]
            min_w = m.width  // 2
            min_h = m.height // 2
        except Exception:
            # Fallback: usar el tamaño actual de ventana (ya maximizada)
            min_w = Window.width  // 2
            min_h = Window.height // 2

        Window.minimum_width  = min_w
        Window.minimum_height = min_h

        sm = ScreenManager(transition=FadeTransition(duration=0.35))
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(MainScreen(name='main'))
        sm.current = 'login'
        return sm

    def on_start(self):
        print('24me iniciado')
        print(f'  Resolución: {Window.width} × {Window.height} px')

    def on_stop(self):
        print('24me cerrado')