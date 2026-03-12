# main.py
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.popup import Popup
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, Rectangle, Line
from kivy.properties import ListProperty, NumericProperty, ObjectProperty
from kivy.core.window import Window
from kivy.uix.widget import Widget

# --- Configuración base ---
GRID_N = 9  # 9 x 9

class UserWidget(FloatLayout):
    """Widget visual que ocupa varias celdas. Tiene un label y botón de cerrar."""
    title = ObjectProperty(None)
    def __init__(self, title, color, **kwargs):
        super().__init__(**kwargs)
        self.title = title
        self.bg_color = color
        # fondo y borde
        with self.canvas.before:
            Color(*color)
            self._rect = Rectangle(pos=self.pos, size=self.size)
        # etiqueta
        self.lbl = Label(text=title, size_hint=(1, 0.8), pos_hint={'x':0, 'y':0.2}, halign='center', valign='middle')
        self.lbl.bind(size=self._update_label_text_size)
        self.add_widget(self.lbl)
        # botón cerrar
        btn = Button(text='✕', size_hint=(None, None), size=(28, 28), pos_hint={'right':1, 'top':1})
        btn.bind(on_release=self.on_close)
        self.add_widget(btn)
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *a):
        self._rect.pos = self.pos
        self._rect.size = self.size

    def _update_label_text_size(self, *a):
        self.lbl.text_size = self.lbl.size

    def on_close(self, *a):
        # mande un evento hacia arriba para eliminar (parent se encargará)
        if hasattr(self, 'on_request_close'):
            self.on_request_close(self)


class GridArea(Widget):
    """Área 9x9 gestionando la ocupación y colocación de widgets."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # matriz de ocupación: False = libre, True = ocupado
        self.occ = [[False for _ in range(GRID_N)] for _ in range(GRID_N)]
        self.user_widgets = []  # lista de dicts: {'r':, 'c':, 'h':, 'w':, 'widget':}
        # escuchar tamaño para (re)dibujar y reposit.
        self.bind(size=self._on_size, pos=self._on_size)

    def _on_size(self, *a):
        self.redraw_grid()
        self.reposition_widgets()

    def cell_size(self):
        cw = self.width / GRID_N
        ch = self.height / GRID_N
        return cw, ch

    def redraw_grid(self):
        self.canvas.after.clear()
        with self.canvas.after:
            Color(0.85, 0.85, 0.85)  # color líneas
            cw, ch = self.cell_size()
            # líneas verticales
            for i in range(GRID_N + 1):
                x = self.x + i * cw
                Line(points=[x, self.y, x, self.top], width=1)
            # líneas horizontales
            for j in range(GRID_N + 1):
                y = self.y + j * ch
                Line(points=[self.x, y, self.right, y], width=1)

    def find_space(self, w, h):
        """Busca la primer esquina libre (r,c) donde colocar algo de tamaño h x w.
           r: fila 0 (arriba) .. GRID_N-1 (abajo)
           c: columna 0 (izq) .. GRID_N-1 (der)
        """
        for r in range(GRID_N):
            for c in range(GRID_N):
                # comprobar que dentro de bounds
                if c + w > GRID_N or r + h > GRID_N:
                    continue
                ok = True
                for rr in range(r, r + h):
                    for cc in range(c, c + w):
                        if self.occ[rr][cc]:
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    return r, c
        return None

    def occupy(self, r, c, w, h, val):
        for rr in range(r, r + h):
            for cc in range(c, c + w):
                self.occ[rr][cc] = val

    def add_user_widget(self, w_cells, h_cells, title='Widget'):
        # validar rangos
        w_cells = max(1, min(GRID_N, int(w_cells)))
        h_cells = max(1, min(GRID_N, int(h_cells)))
        pos = self.find_space(w_cells, h_cells)
        if not pos:
            return False, "No hay espacio disponible para esa medida."
        r, c = pos
        # color aleatorio suave
        import random
        color = (random.uniform(0.2, 0.8), random.uniform(0.2, 0.8), random.uniform(0.6, 0.95), 1)
        uw = UserWidget(title=title, color=color)
        # guardar callback para cierre
        def on_close(widget_inst):
            self.remove_user_widget(widget_inst)
        uw.on_request_close = on_close
        self.add_widget(uw)
        # calcular tamaño/pos en pixeles
        cw, ch = self.cell_size()
        px = self.x + c * cw
        py = self.top - (r + h_cells) * ch  # r=0 es arriba
        uw.size = (w_cells * cw, h_cells * ch)
        uw.pos = (px, py)
        # registrar
        self.user_widgets.append({'r': r, 'c': c, 'h': h_cells, 'w': w_cells, 'widget': uw})
        self.occupy(r, c, w_cells, h_cells, True)
        return True, "Widget agregado."

    def remove_user_widget(self, widget_inst):
        found = None
        for d in self.user_widgets:
            if d['widget'] is widget_inst:
                found = d
                break
        if not found:
            return
        # liberar ocupación
        self.occupy(found['r'], found['c'], found['w'], found['h'], False)
        # remover widget de la UI y de la lista
        if widget_inst.parent:
            self.remove_widget(widget_inst)
        self.user_widgets.remove(found)

    def reposition_widgets(self):
        cw, ch = self.cell_size()
        for d in self.user_widgets:
            r = d['r']; c = d['c']; h = d['h']; w = d['w']
            px = self.x + c * cw
            py = self.top - (r + h) * ch
            d['widget'].pos = (px, py)
            d['widget'].size = (w * cw, h * ch)


class MainScreen(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        # panel izquierdo (botón personalización)
        left = BoxLayout(orientation='vertical', size_hint=(0.18, 1), padding=10, spacing=10)
        left.add_widget(Label(text='Usuario\nNombre Apellido\nCargo', size_hint=(1, 0.2)))
        btn_person = Button(text='Personalización', size_hint=(1, None), height=44)
        btn_person.bind(on_release=self.open_personal_popup)
        left.add_widget(btn_person)
        left.add_widget(Label(text='(Panel vacío por defecto)', size_hint=(1, 0.04)))
        self.add_widget(left)
        # zona principal con GridArea
        right_container = BoxLayout(orientation='vertical', padding=10)
        # titulo
        right_container.add_widget(Label(text='Vista principal ERP - Panel de widgets (9x9)', size_hint=(1, None), height=30))
        # area de trabajo (con borde)
        area_box = FloatLayout(size_hint=(1, 1), padding=10)
        # fondo blanco
        with area_box.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(pos=area_box.pos, size=area_box.size)
        area_box.bind(pos=self._update_bg, size=self._update_bg)
        self.grid_area = GridArea(pos_hint={'x':0, 'y':0}, size_hint=(1, 1))
        area_box.add_widget(self.grid_area)
        right_container.add_widget(area_box)
        self.add_widget(right_container)

    def _update_bg(self, instance, value):
        self._bg_rect.pos = instance.pos
        self._bg_rect.size = instance.size

    def open_personal_popup(self, *a):
        content = GridLayout(cols=2, padding=8, spacing=8, size_hint=(1, 1))
        content.add_widget(Label(text='Ancho (1-9):'))
        inp_w = TextInput(text='2', multiline=False, input_filter='int')
        content.add_widget(inp_w)
        content.add_widget(Label(text='Alto (1-9):'))
        inp_h = TextInput(text='2', multiline=False, input_filter='int')
        content.add_widget(inp_h)
        content.add_widget(Label(text='Nombre del widget:'))
        inp_title = TextInput(text='Mi widget', multiline=False)
        content.add_widget(inp_title)
        lbl_msg = Label(text='', size_hint=(1, None), height=24)
        # botones
        btn_add = Button(text='Agregar', size_hint=(0.5, None), height=40)
        btn_cancel = Button(text='Cancelar', size_hint=(0.5, None), height=40)
        btn_row = BoxLayout(size_hint=(1, None), height=40)
        btn_row.add_widget(btn_add)
        btn_row.add_widget(btn_cancel)
        main = BoxLayout(orientation='vertical')
        main.add_widget(content)
        main.add_widget(lbl_msg)
        main.add_widget(btn_row)

        popup = Popup(title='Personalización - Añadir widget', content=main, size_hint=(None, None), size=(420, 300), auto_dismiss=False)

        def do_add(instance):
            try:
                w = int(inp_w.text)
                h = int(inp_h.text)
            except Exception:
                lbl_msg.text = 'Ancho/Alto deben ser enteros.'
                return
            if not (1 <= w <= GRID_N and 1 <= h <= GRID_N):
                lbl_msg.text = 'Valores entre 1 y %d.' % GRID_N
                return
            title = inp_title.text.strip() or 'Widget'
            ok, msg = self.grid_area.add_user_widget(w, h, title=title)
            lbl_msg.text = msg
            if ok:
                # cerrar popup
                popup.dismiss()

        btn_add.bind(on_release=do_add)
        btn_cancel.bind(on_release=lambda *x: popup.dismiss())
        popup.open()


class ERPApp(App):
    def build(self):
        Window.clearcolor = (0.94, 0.94, 1, 1)
        return MainScreen()


if __name__ == '__main__':
    ERPApp().run()