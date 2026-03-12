"""
screens/main_screen.py
Orquesta: TopNav + Sidebar + área de contenido.
Al hacer clic en PRINCIPAL → PrincipalView (canvas libre de widgets)
Otros ítems del TopNav → ContentArea (dashboard de datos)
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout   import FloatLayout
from kivy.uix.boxlayout     import BoxLayout
from kivy.graphics          import Color, Rectangle, RoundedRectangle
from kivy.metrics            import dp
from kivy.core.window        import Window
from kivy.clock              import Clock

from screens.topnav          import TopNav
from screens.sidebar         import Sidebar
from screens.content_area    import ContentArea
from screens.principal_view  import PrincipalView
from utils                   import APP_BG, CONTENT_BG, WHITE


class MainScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._current_view = 'PRINCIPAL'
        self._build()
        Window.bind(on_resize=self._on_resize)

    def _build(self):
        self.clear_widgets()

        root = FloatLayout()

        with root.canvas.before:
            Color(*APP_BG)
            self._app_bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos =lambda *_: setattr(self._app_bg, 'pos',  root.pos),
            size=lambda *_: setattr(self._app_bg, 'size', root.size),
        )

        # Contenedor redondeado
        self._outer = BoxLayout(
            orientation='vertical',
            size_hint=(.94, .92),
            pos_hint={'center_x': .5, 'center_y': .5},
        )
        with self._outer.canvas.before:
            Color(*CONTENT_BG)
            self._outer_bg = RoundedRectangle(
                pos=self._outer.pos, size=self._outer.size, radius=[dp(20)])
        self._outer.bind(
            pos =lambda *_: setattr(self._outer_bg, 'pos',  self._outer.pos),
            size=lambda *_: setattr(self._outer_bg, 'size', self._outer.size),
        )

        # TopNav — notifica al cambiar de sección
        self._topnav = TopNav(on_nav_change=self._on_nav_change)
        self._outer.add_widget(self._topnav)

        # Cuerpo
        self._body = BoxLayout(orientation='horizontal')

        self._sidebar = Sidebar(on_item_selected=self._on_menu_item)
        self._body.add_widget(self._sidebar)

        # Vista inicial: PrincipalView
        self._active_view = PrincipalView()
        self._body.add_widget(self._active_view)

        self._outer.add_widget(self._body)
        root.add_widget(self._outer)
        self.add_widget(root)

        Clock.schedule_once(lambda *_: self._topnav.refresh(), 0.05)

    # ── Cambio de sección en TopNav ───────────────────────────────────────────

    def _on_nav_change(self, name: str):
        """Cambia el contenido según el ítem del TopNav seleccionado."""
        print(f"\n{'='*50}")
        print(f"[NAVEGACIÓN] Cambiando a: '{name}'")
        print(f"{'='*50}\n")
        
        # Remover vista actual
        if self._active_view in self._body.children:
            self._body.remove_widget(self._active_view)
        
        # Crear nueva vista según la sección
        try:
            if name == 'PRINCIPAL':
                print("[✓] Cargando PrincipalView")
                self._active_view = PrincipalView()
                
            elif name == 'FINANZAS':
                print("[✓] Cargando FinanceView...")
                try:
                    from screens.finance_view import FinanceView
                    self._active_view = FinanceView()
                    print("[✓] FinanceView cargado exitosamente")
                except ImportError as e:
                    print(f"[✗] ERROR al importar FinanceView: {e}")
                    self._active_view = ContentArea()
                except Exception as e:
                    print(f"[✗] ERROR al crear FinanceView: {e}")
                    import traceback
                    traceback.print_exc()
                    self._active_view = ContentArea()
                    
            else:
                print(f"[✓] Cargando ContentArea para '{name}'")
                self._active_view = ContentArea()
            
            # Agregar nueva vista
            self._body.add_widget(self._active_view)
            self._current_view = name
            print(f"[✓] Vista agregada correctamente: {type(self._active_view).__name__}\n")
            
        except Exception as e:
            print(f"[✗] ERROR CRÍTICO en _on_nav_change: {e}")
            import traceback
            traceback.print_exc()
            # Fallback a ContentArea
            self._active_view = ContentArea()
            self._body.add_widget(self._active_view)

    def _on_menu_item(self, idx, name):
        if name == 'PERSONALIZACIÓN':
            if hasattr(self._active_view, 'enter_edit_mode'):
                self._active_view.enter_edit_mode()

    # ── Resize ────────────────────────────────────────────────────────────────

    def _on_resize(self, _win, _w, _h):
        from utils import sidebar_width, sidebar_visible
        sw = sidebar_width()
        visible = sidebar_visible()

        # Mostrar u ocultar sidebar sin reconstruir todo
        if visible and self._sidebar not in self._body.children:
            self._body.add_widget(self._sidebar, index=len(self._body.children))
        elif not visible and self._sidebar in self._body.children:
            self._body.remove_widget(self._sidebar)

        # Actualizar ancho suavemente
        self._sidebar.width = sw
        self._sidebar.size_hint_x = None

        self._topnav.refresh()
        self._sidebar.refresh()

    def on_leave(self, *_):
        Window.unbind(on_resize=self._on_resize)

    def on_pre_enter(self, *_):
        Window.bind(on_resize=self._on_resize)