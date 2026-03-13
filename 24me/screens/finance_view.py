# File: screens/finance_view.py
"""
Vista de FINANZAS rediseñada (mejorada):
- Fecha por defecto = hoy (editable). Formato forzado: dd/mm/yyyy (solo números + '/')
- Registros ordenados por fecha por defecto (más recientes arriba)
- Filtrado por categoría (spinner con scroll)
- Ordenar por Fecha asc/desc o por Categoría (con fechas internas ordenadas)
- Buscador que filtra por cualquier campo del registro (fecha, tipo, categoría, concepto, monto)
- Los registros se añaden/ordenan y se muestran desde arriba hacia abajo

Correcciones realizadas (resumen):
- Se corrigió el problema de "doble línea" entre Categoría y Concepto evitando duplicar divisores.
- Las líneas divisorias (verticales) ahora se añaden también en cada fila para que la línea visual continúe hacia abajo sobre los registros.
- El icono de "arrows" ahora permanece visible siempre y cambia de color a azul cuando la columna está activa (no desaparece).
- Se incrementó el tamaño de letra de los encabezados (Fecha/Tipo/Categoría/Concepto/Monto) y de las celdas principales.

"""

from kivy.uix.boxlayout     import BoxLayout
from kivy.uix.gridlayout    import GridLayout
from kivy.uix.label         import Label
from kivy.uix.textinput     import TextInput
from kivy.uix.spinner       import Spinner, SpinnerOption
from kivy.uix.widget        import Widget
from kivy.uix.modalview     import ModalView
from kivy.uix.button        import Button
from kivy.graphics          import Color, RoundedRectangle
from kivy.metrics           import dp
from datetime               import datetime
from widgets.pie_chart      import PieChartWidget
import re


class _WhiteSpinnerOption(SpinnerOption):
    """Opción de spinner con fondo blanco, texto gris, sin separación entre ítems.

    Mantiene el mismo formato tanto para 'Tipo' como para 'Categoría'.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal   = ''
        self.background_down     = ''
        self.background_color    = (1, 1, 1, 1)
        self.color               = (0.4, 0.4, 0.4, 1)
        self.font_size           = dp(12)
        self.height              = dp(36)
        self.size_hint_y         = None


class _VerticalDivider(Widget):
    """Línea divisora vertical delgada entre columnas del header y filas."""
    def __init__(self, **kw):
        kw.setdefault('size_hint', (None, 1))
        kw.setdefault('width', dp(1))
        super().__init__(**kw)
        from kivy.graphics import Color as GColor, Rectangle
        with self.canvas:
            GColor(0.78, 0.78, 0.82, 1)
            self._rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *_):
        self._rect.pos  = self.pos
        self._rect.size = self.size


class _TableWithDividers(BoxLayout):
    """Contenedor vertical (header + scroll) que dibuja 4 lineas divisoras
    continuas en canvas.after. Siempre visibles sin importar cuantas filas haya.
    Las proporciones de columna deben coincidir con col_props en _build."""
    COL_RATIOS = [0.20, 0.20, 0.20, 0.20, 0.20]
    LEFT_PAD   = dp(0.20)
    RIGHT_PAD  = dp(0.20)
    TOP_PAD    = dp(22)   # debe coincidir con el spacer encima de los headers

    def __init__(self, **kw):
        kw.setdefault('orientation', 'vertical')
        super().__init__(**kw)
        from kivy.graphics import Color as GColor, Rectangle
        with self.canvas.after:
            GColor(0.78, 0.78, 0.82, 1)
            self._lines = [Rectangle(size=(dp(1), self.height)) for _ in range(4)]
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *_):
        x0     = self.x + self.LEFT_PAD
        usable = self.width - self.LEFT_PAD - self.RIGHT_PAD
        line_y = self.y
        line_h = self.height - self.TOP_PAD
        cum    = 0.0
        for idx, rect in enumerate(self._lines):
            cum += self.COL_RATIOS[idx]
            lx = x0 + usable * cum
            rect.pos  = (lx, line_y)
            rect.size = (dp(1), line_h)


class _SortableHeader(BoxLayout):
    """Encabezado de columna clicable con icono arrows y opcional divisor derecho.

    Nota: ahora no oculta la imagen del icono cuando está activo; en su lugar cambia el color.
    """

    def __init__(self, text, size_hint_x=1, on_click=None, show_divider=False, **kw):
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', dp(36))
        kw.setdefault('orientation', 'horizontal')
        kw.setdefault('spacing', dp(0))
        super().__init__(**kw)
        self.size_hint_x = size_hint_x
        self._on_click   = on_click
        self._mode       = None

        # RelativeLayout: label ocupa todo el ancho (centrado real),
        # el icono flota encima a la derecha sin desplazar el texto.
        from kivy.uix.relativelayout import RelativeLayout
        from kivy.uix.image import Image as KivyImage

        rl = RelativeLayout(size_hint=(1, 1))

        self._lbl = Label(
            text=text,
            font_size=dp(18),
            bold=True,
            color=(0.15, 0.15, 0.15, 1),
            halign='center',
            valign='middle',
            pos_hint={'x': 0, 'y': 0},
            size_hint=(1, 1),
        )
        self._lbl.bind(size=lambda inst, val: setattr(inst, 'text_size', val))
        rl.add_widget(self._lbl)

        self._icon_img = KivyImage(
            source='assets/arrows_icon.png',
            size_hint=(None, None),
            size=(dp(16), dp(16)),
            pos_hint={'center_x': 0.88, 'center_y': 0.5},
            allow_stretch=True,
            keep_ratio=True,
            color=[0.35, 0.35, 0.50, 1],
        )
        rl.add_widget(self._icon_img)

        self.add_widget(rl)

        # _icon_lbl mantenido vacio por compatibilidad
        self._icon_lbl = Label(text='', size_hint=(None, 1), width=dp(0))
        self.add_widget(self._icon_lbl)

        if show_divider:
            self.add_widget(_VerticalDivider())

    def set_mode(self, mode):
        self._mode = mode
        # En lugar de ocultar la imagen, la mantenemos visible y cambiamos su tono.
        if mode in ('asc', 'desc'):
            # azul cuando está activo
            self._icon_img.color = (106/255.0, 99/255.0, 255/255.0, 1)
            self._icon_img.opacity = 1
            # mantener label en blanco para no duplicar indicación
            self._icon_lbl.text = ''
        else:
            self._icon_img.color = (0.35, 0.35, 0.50, 1)
            self._icon_img.opacity = 1
            self._icon_lbl.text = ''

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self._on_click:
            self._on_click()
            return True
        return super().on_touch_down(touch)


# IMPORTS LOCALES (widgets/StyledButton, utils) -- se asume que existen en el proyecto
from widgets import RoundedCard, StyledButton
from utils   import (
    WHITE, TEXT_DARK, TEXT_GRAY, INPUT_BG,
    STAGE_QA, STAGE_REP,
    rs, rf,
)

# Color azul pedido por el usuario (#6a63ff)
BUTTON_BLUE = (106/255.0, 99/255.0, 255/255.0, 1.0)


def parse_date_ddmmyyyy(text):
    try:
        return datetime.strptime(text, '%d/%m/%Y')
    except Exception:
        return None


def _safe_ts(dt) -> float:
    if dt is None:
        return 0.0
    try:
        return dt.timestamp()
    except (OSError, OverflowError, ValueError):
        try:
            return float(dt.toordinal())
        except Exception:
            return 0.0


class RegistroRow(BoxLayout):
    """Fila de registro seleccionable. Presenta columnas: Fecha, Tipo, Categoría, Concepto, Monto"""
    def __init__(self, record, on_select=None, **kwargs):
        kwargs.setdefault('orientation', 'horizontal')
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('height', dp(36))
        kwargs.setdefault('spacing', dp(0))
        super().__init__(**kwargs)

        self.record = record
        self._on_select = on_select
        self._selected = False

        with self.canvas.before:
            self._bg_color = Color(1, 1, 1, 0)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(6)])
        self.bind(pos=self._update_bg, size=self._update_bg)

        tipo_color = STAGE_QA if record['tipo'] == 'Ingreso' else STAGE_REP

        self.cols_props = {
            'fecha':     0.20,
            'tipo':      0.20,
            'categoria': 0.20,
            'concepto':  0.20,
            'monto':     0.20,
        }

        # padding izquierdo igual que el header
        self.padding = [dp(10), 0, dp(4), 0]

        keys = ['fecha', 'tipo', 'categoria', 'concepto', 'monto']

        for key in keys:
            text = record.get(key, '')
            lbl = Label(
                text=text,
                font_size=dp(11),
                color=tipo_color if key == 'tipo' else TEXT_DARK,
                bold=(key == 'tipo'),
                halign='center',
                valign='middle',
                size_hint_x=self.cols_props.get(key, 0.2),
                size_hint_y=None,
                height=dp(36),
            )
            lbl.bind(size=lambda inst, val: setattr(inst, 'text_size', (inst.width, None)))
            self.add_widget(lbl)

    def _update_bg(self, *args):
        left  = dp(10)
        right = dp(4)
        self._bg.pos  = (self.x + left, self.y)
        self._bg.size = (self.width - left - right, self.height)

    def set_selected(self, selected):
        self._selected = selected
        if selected:
            self._bg_color.rgba = (*BUTTON_BLUE[:3], 0.12)
        else:
            self._bg_color.rgba = (1, 1, 1, 0)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self._on_select:
                self._on_select(self)
            return True
        return super().on_touch_down(touch)


class AddRecordPopup(ModalView):
    """
    Popup para agregar un nuevo registro.
    Usa ModalView con fondo transparente y RoundedRectangle en el container
    para lograr bordes redondeados reales.
    """

    _CATS = {
        'Ingreso': ['Salario', 'Negocio', 'Otro'],
        'Egreso':  ['Renta/Casa', 'Mensualidad', 'Despensa', 'Transporte',
                    'Servicios', 'Fitness', 'Hogar', 'Otro'],
    }

    def __init__(self, on_add_callback=None, **kwargs):
        kwargs.setdefault('size_hint', (None, None))
        kwargs.setdefault('size', (dp(420), dp(433)))
        kwargs['auto_dismiss'] = False
        super().__init__(**kwargs)

        self._on_add_callback = on_add_callback
        self._monto_cents = 0

        # Fondo transparente para que el canvas del container sea visible
        self.background_color = (0, 0, 0, 0)
        self.background = ''

        # Container principal con fondo redondeado — llena todo el ModalView
        container = BoxLayout(
            orientation='vertical',
            padding=[dp(20), dp(10), dp(20), dp(20)],
            spacing=dp(0),
            size_hint=(1, 1),
        )

        with container.canvas.before:
            from kivy.graphics import Color as _C, RoundedRectangle as _RR
            _C(0.13, 0.13, 0.15, 1)
            self._cont_rect = _RR(pos=container.pos, size=container.size, radius=[dp(16)])
        container.bind(
            pos =lambda inst, v: setattr(self._cont_rect, 'pos',  v),
            size=lambda inst, v: setattr(self._cont_rect, 'size', v),
        )

        # ── Título ────────────────────────────────────────────────────────────
        title_lbl = Label(
            text='Agregar Registro',
            font_size=dp(15),
            bold=True,
            color=(1, 1, 1, 1),
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(28),
        )
        title_lbl.bind(size=title_lbl.setter('text_size'))
        container.add_widget(title_lbl)

        # Separador
        from kivy.uix.widget import Widget as _W
        sep = _W(size_hint_y=None, height=dp(1))
        with sep.canvas:
            from kivy.graphics import Color as _C2, Rectangle as _Rect
            _C2(0.27, 0.75, 0.82, 1)
            sep._line = _Rect(pos=sep.pos, size=sep.size)
        sep.bind(pos=lambda i, v: setattr(i._line, 'pos', v),
                 size=lambda i, v: setattr(i._line, 'size', v))
        container.add_widget(sep)

        # Espaciador fijo entre separador y primer input (igual al padding inferior dp(20))
        container.add_widget(Widget(size_hint_y=None, height=dp(20)))

        # ── Inputs en su propio BoxLayout con spacing entre ellos ─────────────
        inputs_box = BoxLayout(
            orientation='vertical',
            spacing=dp(20),
            size_hint_y=None,
        )

        # ── Fecha ─────────────────────────────────────────────────────────────
        self.inp_fecha = self._make_date_input()
        inputs_box.add_widget(self.inp_fecha)

        # ── Tipo ──────────────────────────────────────────────────────────────
        self.inp_tipo = self._make_spinner('Ingreso', ['Ingreso', 'Egreso'])
        inputs_box.add_widget(self.inp_tipo)

        # ── Categoría ─────────────────────────────────────────────────────────
        self.inp_categoria = self._make_spinner(self._CATS['Ingreso'][0], self._CATS['Ingreso'])
        inputs_box.add_widget(self.inp_categoria)

        self.inp_tipo.bind(text=self._on_tipo_change)

        # ── Concepto ──────────────────────────────────────────────────────────
        self.inp_concepto = self._make_input('Descripción...')
        inputs_box.add_widget(self.inp_concepto)

        # ── Monto ─────────────────────────────────────────────────────────────
        self.inp_monto = self._make_monto_input()
        inputs_box.add_widget(self.inp_monto)

        # Calcular altura total del inputs_box: 5 inputs * dp(40) + 4 gaps * dp(10)
        inputs_box.height = dp(40) * 5 + dp(20) * 4

        container.add_widget(inputs_box)

        # Spacer fijo dp(20) — mismo espacio que entre inputs
        container.add_widget(Widget(size_hint_y=None, height=dp(20)))

        self._err_lbl = Label(
            text='',
            font_size=dp(10),
            color=(0.85, 0.15, 0.15, 1),
            halign='center',
            valign='middle',
            size_hint_y=None,
            height=dp(0),
        )
        self._err_lbl.bind(size=self._err_lbl.setter('text_size'))
        container.add_widget(self._err_lbl)

        # ── Botones ───────────────────────────────────────────────────────────
        buttons = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44), spacing=dp(8))

        btn_add = StyledButton(text='Agregar', font_size=rf(10, 11, 12),
                                bg_color=BUTTON_BLUE)
        btn_add.bind(on_press=self._add_record)
        buttons.add_widget(btn_add)

        btn_cancel = StyledButton(text='Cancelar', font_size=rf(10, 11, 12),
                                   bg_color=(1.0, 0.28, 0.28, 1))
        btn_cancel.bind(on_press=lambda *_: self.dismiss())
        buttons.add_widget(btn_cancel)

        container.add_widget(buttons)
        self.add_widget(container)

    # ── helpers de layout ─────────────────────────────────────────────────────

    def _field_label(self, text):
        lbl = Label(text=text, font_size=dp(11), bold=True, color=TEXT_DARK,
                    halign='left', valign='middle',
                    size_hint_y=None, height=dp(18))
        lbl.bind(size=lbl.setter('text_size'))
        return lbl

    def _make_input(self, hint):
        return TextInput(
            hint_text=hint, multiline=False, font_size=dp(11),
            size_hint_y=None, height=dp(40),
            background_normal='', background_active='',
            background_color=INPUT_BG, foreground_color=TEXT_DARK,
            hint_text_color=TEXT_GRAY, padding=[dp(12), dp(12)],
            cursor_color=BUTTON_BLUE,
        )

    def _make_spinner(self, text, values):
        # Excluir el valor ya seleccionado de la lista desplegable
        filtered_values = [v for v in values if v != text]
        sp = Spinner(
            text=text,
            values=filtered_values,
            size_hint_y=None, height=dp(40),
            background_normal='',
            background_down='',
            background_color=(1, 1, 1, 1),
            color=(0.4, 0.4, 0.4, 1),
            font_size=dp(12),
            option_cls=_WhiteSpinnerOption,
        )
        # Guardar lista completa para poder recalcular al cambiar selección
        sp._all_values = list(values)

        def _on_spinner_select(inst, new_val):
            inst.values = [v for v in inst._all_values if v != new_val]

        sp.bind(text=_on_spinner_select)
        # Bordes redondeados en el dropdown
        from kivy.uix.dropdown import DropDown
        sp.dropdown_cls = DropDown
        def _on_open(spinner, dropdown_widget):
            dropdown_widget.bar_width = 0
            with dropdown_widget.canvas.before:
                from kivy.graphics import Color as _C, RoundedRectangle as _RR
                _C(1, 1, 1, 1)
                rr = _RR(pos=dropdown_widget.pos, size=dropdown_widget.size, radius=[dp(10)])
                dropdown_widget._bg_rr = rr
            def _upd(*_):
                if hasattr(dropdown_widget, '_bg_rr'):
                    dropdown_widget._bg_rr.pos  = dropdown_widget.pos
                    dropdown_widget._bg_rr.size = dropdown_widget.size
            dropdown_widget.bind(pos=_upd, size=_upd)
        sp.bind(on_press=lambda inst: None)
        return sp

    def _make_date_input(self):
        today = datetime.now().strftime('%d/%m/%Y')
        inp = TextInput(
            text=today,
            hint_text='',
            multiline=False,
            font_size=dp(11),
            size_hint_y=None, height=dp(40),
            background_normal='', background_active='',
            background_color=INPUT_BG, foreground_color=TEXT_DARK,
            padding=[dp(12), dp(12)], cursor_color=BUTTON_BLUE,
        )
        inp._updating = False

        def on_focus(instance, focused):
            if focused:
                instance._updating = True
                instance.text = ''
                instance._updating = False
            elif not focused and instance.text.replace('/', '').strip() == '':
                instance._updating = True
                instance.text = today
                instance._updating = False

        def on_text(instance, value):
            if instance._updating:
                return
            digits = re.sub(r'[^0-9]', '', value)[:8]
            if len(digits) > 4:
                formatted = digits[:2] + '/' + digits[2:4] + '/' + digits[4:]
            elif len(digits) > 2:
                formatted = digits[:2] + '/' + digits[2:]
            else:
                formatted = digits
            if formatted != value:
                instance._updating = True
                instance.text = formatted
                from kivy.clock import Clock
                Clock.schedule_once(
                    lambda *_: setattr(instance, 'cursor', (len(instance.text), 0)), 0
                )
                instance._updating = False

        inp.bind(focus=on_focus, text=on_text)
        return inp

    def _make_monto_input(self):
        inp = TextInput(
            text='0.00',
            multiline=False, font_size=dp(11),
            size_hint_y=None, height=dp(40),
            background_normal='', background_active='',
            background_color=INPUT_BG, foreground_color=TEXT_DARK,
            padding=[dp(12), dp(12)], cursor_color=BUTTON_BLUE,
        )
        inp._updating = False

        def _pin_cursor(inst, *_):
            inst.cursor = (len(inst.text), 0)

        def on_focus(instance, focused):
            if focused:
                instance._updating = True
                self._monto_cents = 0
                instance.text = '0.00'
                instance._updating = False
                from kivy.clock import Clock
                Clock.schedule_once(lambda *_: _pin_cursor(instance), 0.05)

        def on_text(instance, value):
            if instance._updating:
                return
            digits_now = re.sub(r'[^0-9]', '', value)
            expected   = _cents_to_str(self._monto_cents)
            if value == expected:
                from kivy.clock import Clock
                Clock.schedule_once(lambda *_: _pin_cursor(instance), 0)
                return
            digits_exp = re.sub(r'[^0-9]', '', expected)
            if len(digits_now) > len(digits_exp):
                for ch in digits_now[len(digits_exp):]:
                    self._monto_cents = self._monto_cents * 10 + int(ch)
                    if self._monto_cents > 999_999_999:
                        self._monto_cents = 999_999_999
            elif len(digits_now) < len(digits_exp):
                self._monto_cents = self._monto_cents // 10
            formatted = _cents_to_str(self._monto_cents)
            if instance.text != formatted:
                instance._updating = True
                instance.text = formatted
                instance._updating = False
            from kivy.clock import Clock
            Clock.schedule_once(lambda *_: _pin_cursor(instance), 0)

        inp.bind(focus=on_focus, text=on_text)
        return inp

    def _on_tipo_change(self, spinner, tipo):
        cats = self._CATS.get(tipo, ['Otro'])
        # Excluir la opción seleccionada de la lista de tipo
        spinner.values = [v for v in ['Ingreso', 'Egreso'] if v != tipo]
        # Actualizar spinner de categoría con la lista del nuevo tipo
        self.inp_categoria._all_values = list(cats)
        self.inp_categoria.text   = cats[0]
        self.inp_categoria.values = [c for c in cats if c != cats[0]]

    def _add_record(self, *_):
        fecha    = self.inp_fecha.text.strip()
        tipo     = self.inp_tipo.text
        categoria= self.inp_categoria.text
        concepto = self.inp_concepto.text.strip()

        self._err_lbl.text = ''
        self._err_lbl.height = dp(0)

        date_obj = parse_date_ddmmyyyy(fecha)
        if not date_obj:
            self._err_lbl.text = '⚠  Fecha inválida — usa el formato dd/mm/aaaa'
            self._err_lbl.height = dp(18)
            return
        if not concepto:
            self._err_lbl.text = '⚠  El campo Concepto no puede estar vacío'
            self._err_lbl.height = dp(18)
            return
        if self._monto_cents == 0:
            self._err_lbl.text = '⚠  El monto debe ser mayor a $0.00'
            self._err_lbl.height = dp(18)
            return

        monto_val = self._monto_cents / 100.0

        record = {
            'fecha':     date_obj.strftime('%d/%m/%Y'),
            'fecha_obj': date_obj,
            'tipo':      tipo,
            'categoria': categoria,
            'concepto':  concepto,
            'monto':     f'${monto_val:,.2f}',
        }

        if self._on_add_callback:
            self._on_add_callback(record)

        self.dismiss()


def _cents_to_str(cents: int) -> str:
    pesos    = cents // 100
    centavos = cents  % 100
    return f'{pesos:,}.{centavos:02d}'


class FinanceView(BoxLayout):
    """Vista de finanzas rediseñada y funcional."""
    ALL_CATEGORIES = ['Salario', 'Negocio', 'Renta/Casa', 'Mensualidad',
                      'Despensa', 'Transporte', 'Servicios', 'Fitness', 'Hogar', 'Otro']

    def __init__(self, **kwargs):
        kwargs.setdefault('orientation', 'horizontal')
        super().__init__(**kwargs)

        with self.canvas.before:
            Color(0.93, 0.93, 0.96, 1)
            self._content_bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(20), 0, 0, 0])
        self.bind(
            pos =lambda *_: setattr(self._content_bg, 'pos',  self.pos),
            size=lambda *_: setattr(self._content_bg, 'size', self.size),
        )

        pad = dp(14)
        self.padding = [pad, pad]
        self.spacing = dp(14)

        self._records = []
        self._filtered_records = []
        self._selected_row = None

        self.current_category = 'Todas'
        self.current_sort = 'Fecha ↓'
        self.current_search = ''

        # modo del grafico
        self.chart_mode = "Ingreso"

        self._build()
        self._refresh_display()

    def _build(self):

        left_section = BoxLayout(orientation='vertical', size_hint_x=0.67, spacing=dp(8))

        table_card = RoundedCard(radius=16, bg_color=WHITE, orientation='vertical', padding=dp(12), spacing=dp(6))

        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40), spacing=dp(16))
        header.add_widget(self._section_title('REGISTROS'))

        search_box = RoundedCard(
            radius=12,
            bg_color=INPUT_BG,
            size_hint_x=0.58,
            padding=[dp(8), 0]
        )

        self.search_input = TextInput(
            hint_text='Buscar...',
            multiline=False,
            background_normal='',
            background_active='',
            background_color=(0, 0, 0, 0),
            foreground_color=TEXT_DARK,
            padding=[dp(8), dp(10)],
            cursor_color=BUTTON_BLUE,
            size_hint_y=None,
            height=dp(40),
        )

        self.search_input.bind(text=lambda inst, val: self._on_search(val))
        search_box.add_widget(self.search_input)
        header.add_widget(search_box)

        btn_add = StyledButton(
            text='+ Agregar',
            font_size=rf(9, 10, 10),
            size_hint=(None, 1),
            width=dp(100),
            bg_color=BUTTON_BLUE,
        )
        btn_add.bind(on_press=self._show_add_popup)
        header.add_widget(btn_add)

        self.btn_delete = StyledButton(
            text='Eliminar',
            font_size=rf(9, 10, 10),
            size_hint=(None, 1),
            width=dp(100),
            bg_color=(1.0, 0.28, 0.28, 1),
        )
        self.btn_delete.color = (1, 1, 1, 1)
        self.btn_delete.text_color = (1, 1, 1, 1)
        self.btn_delete.bind(on_press=self._delete_selected)
        self.btn_delete.disabled = True
        header.add_widget(self.btn_delete)

        table_card.add_widget(header)

        # ── Encabezados de columna (Fecha y Categoría son clicables) ─────────
        col_props = {
            'Fecha':     0.20,
            'Tipo':      0.20,
            'Categoría': 0.20,
            'Concepto':  0.20,
            'Monto':     0.20,
        }
        headers = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(36),
            spacing=dp(0),
            padding=[dp(10), 0, dp(4), 0],  # padding izquierdo para alinear con filas
        )

        # crear headers sin divisores (los añadimos manualmente para evitar duplicados)
        self._hdr_fecha     = _SortableHeader('Fecha',     size_hint_x=col_props['Fecha'],
                                               on_click=self._toggle_fecha_sort, show_divider=False)
        self._hdr_tipo      = _SortableHeader('Tipo',      size_hint_x=col_props['Tipo'],
                                               on_click=self._toggle_tipo_sort, show_divider=False)
        self._hdr_categoria = _SortableHeader('Categoría', size_hint_x=col_props['Categoría'],
                                               on_click=self._toggle_categoria_sort, show_divider=False)

        # Las lineas divisoras las dibuja _TableWithDividers
        headers.add_widget(self._hdr_fecha)
        headers.add_widget(self._hdr_tipo)
        headers.add_widget(self._hdr_categoria)

        for col_name in ['Concepto', 'Monto']:
            lbl = Label(
                text=col_name,
                font_size=dp(18),
                bold=True,
                color=TEXT_DARK,
                halign='center',
                valign='middle',
                size_hint_x=col_props[col_name],
                size_hint_y=None,
                height=dp(36),
            )
            lbl.bind(size=lbl.setter('text_size'))
            headers.add_widget(lbl)

        self._sync_header_indicators()

        from kivy.uix.scrollview import ScrollView

        # _TableWithDividers: lineas continuas siempre visibles
        self._table_container = _TableWithDividers(size_hint=(1, 1))

        # Espacio encima de los encabezados (las líneas divisoras ya cubren toda la altura)
        from kivy.uix.widget import Widget as _HeaderSpacer
        self._table_container.add_widget(_HeaderSpacer(size_hint_y=None, height=dp(22)))

        self._table_container.add_widget(headers)

        scroll = ScrollView(size_hint=(1, 1))

        self.records_container = GridLayout(
            cols=1,
            size_hint_y=None,
            spacing=dp(0)
        )
        self.records_container.bind(
            minimum_height=self.records_container.setter('height')
        )
        scroll.add_widget(self.records_container)

        self._table_container.add_widget(scroll)
        table_card.add_widget(self._table_container)

        left_section.add_widget(table_card)
        self.add_widget(left_section)

        right_section = BoxLayout(
            orientation='vertical',
            size_hint_x=0.33,
            spacing=dp(14),
        )

        # Reducir la altura para quitar espacio extra encima de las tarjetas
        # ---------- FILA INGRESOS / EGRESOS ----------
        summary_row = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(140),
            spacing=dp(14)
        )

        self.card_ingresos = self._summary_card(
            'Ingresos',
            '$0.00',
            (0.20, 0.65, 0.40, 1)
        )

        self.card_egresos = self._summary_card(
            'Egresos',
            '$0.00',
            (1.00, 0.25, 0.25, 1)
        )

        summary_row.add_widget(self.card_ingresos)
        summary_row.add_widget(self.card_egresos)

        right_section.add_widget(summary_row)


        # ---------- ANALISIS POR CATEGORIA ----------
        category_card = RoundedCard(
            radius=12,
            bg_color=WHITE,
            orientation='vertical',
            padding=[dp(14), dp(16)],
            spacing=dp(8),
            size_hint_y=1
        )

        row = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(40),
            spacing=dp(6)
        )

        lbl = Label(
            text='Análisis',
            font_size=dp(18),
            bold=True,
            color=TEXT_DARK,
            halign='left',
            valign='middle',
            size_hint_x=None,
            width=dp(155),
            padding_x=dp(6),
        )
        lbl.bind(size=lbl.setter('text_size'))

        _all_cat_values = ['Todas'] + self.ALL_CATEGORIES
        self.category_spinner = Spinner(
            text='Todas',
            values=[v for v in _all_cat_values if v != 'Todas'],
            size_hint=(1, None),
            height=dp(40),
            background_normal='',
            background_down='',
            background_color=INPUT_BG,
            color=TEXT_DARK,
            font_size=dp(12),
            option_cls=_WhiteSpinnerOption,
        )
        self.category_spinner._all_values = _all_cat_values

        def _on_cat_spinner_select(inst, new_val):
            inst.values = [v for v in inst._all_values if v != new_val]

        self.category_spinner.bind(text=_on_cat_spinner_select)

        self.category_spinner.dropdown_cls.max_height = dp(200)
        # Bordes redondeados en el dropdown del category_spinner
        from kivy.uix.dropdown import DropDown as _DD
        _orig_open = self.category_spinner._toggle_dropdown
        def _patched_open(*args):
            _orig_open(*args)
            if self.category_spinner._dropdown:
                dd = self.category_spinner._dropdown
                with dd.canvas.before:
                    from kivy.graphics import Color as _C, RoundedRectangle as _RR
                    _C(1, 1, 1, 1)
                    rr = _RR(pos=dd.pos, size=dd.size, radius=[dp(10)])
                    dd._bg_rr = rr
                def _upd(*_):
                    if hasattr(dd, '_bg_rr'):
                        dd._bg_rr.pos  = dd.pos
                        dd._bg_rr.size = dd.size
                dd.bind(pos=_upd, size=_upd)
        self.category_spinner._toggle_dropdown = _patched_open
        self.category_spinner.bind(
            text=lambda inst, val: self._on_category_select(val)
        )

        row.add_widget(lbl)
        row.add_widget(self.category_spinner)

        category_card.add_widget(row)

        self.desglose_lbl = Label(
            text='Selecciona una categoría\npara ver el desglose',
            font_size=dp(10),
            color=TEXT_GRAY,
            halign='center',
            valign='middle'
        )

        self.desglose_lbl.bind(size=self.desglose_lbl.setter('text_size'))

        category_card.add_widget(self.desglose_lbl)

        right_section.add_widget(category_card)


        # ---------- GRAFICAS ----------
        charts_card = RoundedCard(
            radius=12,
            bg_color=WHITE,
            orientation='vertical',
            padding=[dp(14), dp(16)],
            spacing=dp(8),
            size_hint_y=1
        )

        chart_header = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(40),
            spacing=dp(6)
        )

        lbl_chart = Label(
            text='Gráficas',
            font_size=dp(18),
            bold=True,
            color=TEXT_DARK,
            halign='left',
            valign='middle',
            size_hint_x=None,
            width=dp(155),
            padding_x=dp(6),
        )

        lbl_chart.bind(size=lbl_chart.setter('text_size'))

        chart_header.add_widget(lbl_chart)

        def _make_chart_btn(text, active):
            btn = Button(
                text=text,
                size_hint=(1, 1),
                font_size=dp(13),
                bold=True,
                color=(1, 1, 1, 1),
                background_normal='',
                background_down='',
                background_color=(0, 0, 0, 0),
            )
            with btn.canvas.before:
                from kivy.graphics import Color as _C, RoundedRectangle as _RR
                btn._bg_clr = _C(*(BUTTON_BLUE if active else (0.8, 0.8, 0.8, 1)))
                btn._bg_rr  = _RR(pos=btn.pos, size=btn.size, radius=[dp(6)])
            btn.bind(
                pos =lambda i, v: setattr(i._bg_rr, 'pos',  v),
                size=lambda i, v: setattr(i._bg_rr, 'size', v),
            )
            return btn

        self.btn_chart_ing = _make_chart_btn('Ingresos', active=True)
        self.btn_chart_egr = _make_chart_btn('Egresos',  active=False)

        self.btn_chart_ing.bind(on_press=lambda *_: self._set_chart_mode("Ingreso"))
        self.btn_chart_egr.bind(on_press=lambda *_: self._set_chart_mode("Egreso"))

        chart_header.add_widget(self.btn_chart_ing)
        chart_header.add_widget(self.btn_chart_egr)

        charts_card.add_widget(chart_header)

        charts_layout = BoxLayout(
            orientation="horizontal",
            spacing=dp(8)
        )

        # grafico (ahora va primero)
        self.pie_chart = PieChartWidget(
            hole=0.55,
            size_hint_x=0.55
        )

        # contenedor de leyenda — AnchorLayout para centrar verticalmente
        from kivy.uix.anchorlayout import AnchorLayout
        self.pie_legend_anchor = AnchorLayout(
            anchor_x='left',
            anchor_y='center',
            size_hint_x=0.45,
        )
        # BoxLayout interno: se redimensiona según número de categorías
        self.pie_legend = BoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=dp(0),
            spacing=dp(6),
        )
        self.pie_legend_anchor.add_widget(self.pie_legend)

        charts_layout.add_widget(self.pie_chart)
        charts_layout.add_widget(self.pie_legend_anchor)

        charts_card.add_widget(charts_layout)

        right_section.add_widget(charts_card)


        self.add_widget(right_section)
    # ========================= métodos UI =========================

    def _show_add_popup(self, *args):
        popup = AddRecordPopup(on_add_callback=self._add_record)
        popup.open()

    def _on_category_select(self, val):
        self.current_category = val
        self._refresh_display()

    def _toggle_fecha_sort(self):
        if self.current_sort == 'Fecha ↓':
            self.current_sort = 'Fecha ↑'
        else:
            self.current_sort = 'Fecha ↓'
        self._sync_header_indicators()
        self._refresh_display()

    def _toggle_tipo_sort(self):
        if self.current_sort == 'Tipo ↓':
            self.current_sort = 'Tipo ↑'
        elif self.current_sort == 'Tipo ↑':
            self.current_sort = 'Fecha ↓'
        else:
            self.current_sort = 'Tipo ↓'
        self._sync_header_indicators()
        self._refresh_display()

    def _toggle_categoria_sort(self):
        if self.current_sort == 'Categoría':
            self.current_sort = 'Fecha ↓'
        else:
            self.current_sort = 'Categoría'
        self._sync_header_indicators()
        self._refresh_display()

    def _sync_header_indicators(self):
        if not hasattr(self, '_hdr_fecha'):
            return
        self._hdr_fecha.set_mode(None)
        self._hdr_tipo.set_mode(None)
        self._hdr_categoria.set_mode(None)
        if self.current_sort == 'Fecha ↓':
            self._hdr_fecha.set_mode('desc')
        elif self.current_sort == 'Fecha ↑':
            self._hdr_fecha.set_mode('asc')
        elif self.current_sort == 'Tipo ↓':
            self._hdr_tipo.set_mode('desc')
        elif self.current_sort == 'Tipo ↑':
            self._hdr_tipo.set_mode('asc')
        elif self.current_sort == 'Categoría':
            self._hdr_categoria.set_mode('asc')

    def _on_search(self, val):
        self.current_search = val.strip()
        self._refresh_display()

    # ========================= manejo registros =========================

    def _add_record(self, record):
        if 'fecha_obj' not in record:
            record['fecha_obj'] = parse_date_ddmmyyyy(record['fecha']) or datetime.now()

        self._records.append(record)

        self._refresh_display()

    def _on_row_selected(self, row):

        if self._selected_row:
            self._selected_row.set_selected(False)

        self._selected_row = row

        row.set_selected(True)

        self.btn_delete.disabled = False

    def _delete_selected(self, *args):

        if not self._selected_row:
            return

        try:
            self._records.remove(self._selected_row.record)
        except ValueError:
            pass

        self._selected_row = None

        self.btn_delete.disabled = True

        self._refresh_display()

    # ========================= lógica: filtrar / ordenar / mostrar =========================

    def _refresh_display(self):

        if self.current_category and self.current_category != 'Todas':
            filtered = [
                r for r in self._records
                if r.get('categoria') == self.current_category
            ]
        else:
            filtered = list(self._records)

        q = self.current_search.lower()

        if q:

            def match(r):

                for k in (
                        'fecha',
                        'tipo',
                        'categoria',
                        'concepto',
                        'monto'
                ):

                    if q in str(r.get(k, '')).lower():
                        return True

                return False

            filtered = [
                r for r in filtered
                if match(r)
            ]

        if self.current_sort == 'Fecha ↓':

            filtered.sort(
                key=lambda r: r.get('fecha_obj') or
                parse_date_ddmmyyyy(
                    r.get('fecha', '01/01/1970')
                ),
                reverse=True
            )

        elif self.current_sort == 'Fecha ↑':

            filtered.sort(
                key=lambda r: r.get('fecha_obj') or
                parse_date_ddmmyyyy(
                    r.get('fecha', '01/01/1970')
                ),
                reverse=False
            )

        elif self.current_sort == 'Categoría':

            filtered.sort(
                key=lambda r: (
                    r.get('categoria', ''),
                    -_safe_ts(r.get('fecha_obj'))
                )
            )

        elif self.current_sort == 'Tipo ↓':
            _order = {'Ingreso': 0, 'Egreso': 1}
            filtered.sort(
                key=lambda r: (
                    _order.get(r.get('tipo', ''), 2),
                    -_safe_ts(r.get('fecha_obj'))
                )
            )

        elif self.current_sort == 'Tipo ↑':
            _order = {'Egreso': 0, 'Ingreso': 1}
            filtered.sort(
                key=lambda r: (
                    _order.get(r.get('tipo', ''), 2),
                    -_safe_ts(r.get('fecha_obj'))
                )
            )

        self._filtered_records = filtered

        self.records_container.clear_widgets()

        for rec in filtered:

            row = RegistroRow(
                rec,
                on_select=self._on_row_selected
            )

            self.records_container.add_widget(row)

        self._update_totals()
        self._update_desglose()
        self._update_pie_chart()

    def _update_totals(self):

        ingresos = sum(
            float(re.sub(r'[^\d\.\-]', '', r['monto']))
            for r in self._records
            if r['tipo'] == 'Ingreso'
        ) if self._records else 0.0

        egresos = sum(
            float(re.sub(r'[^\d\.\-]', '', r['monto']))
            for r in self._records
            if r['tipo'] == 'Egreso'
        ) if self._records else 0.0

        self._update_summary_card(
            self.card_ingresos,
            f'${ingresos:,.2f}'
        )

        self._update_summary_card(
            self.card_egresos,
            f'${egresos:,.2f}'
        )

    def _update_summary_card(self, card, amount):

        for child in card.children:

            if getattr(child, 'font_size', None) and child.font_size >= dp(18):

                child.text = amount

                return

    def _update_desglose(self):

        if not self._filtered_records:

            self.desglose_lbl.text = \
                'Selecciona una categoría\npara ver el desglose'

            return

        totals = {}

        for r in self._filtered_records:

            cat = r.get('categoria', 'Otro')

            totals.setdefault(
                cat,
                {
                    'ing': 0.0,
                    'eg': 0.0
                }
            )

            amt = float(
                re.sub(r'[^\d\.\-]', '', r['monto'])
            )

            if r['tipo'] == 'Ingreso':
                totals[cat]['ing'] += amt
            else:
                totals[cat]['eg'] += amt

        lines = []

        for cat, t in totals.items():

            lines.append(
                f"{cat}: +${t['ing']:,.2f}  /  -${t['eg']:,.2f}"
            )

        self.desglose_lbl.text = '\n'.join(lines[:10])

    def _set_chart_mode(self, mode):

        self.chart_mode = mode

        if mode == "Ingreso":
            self.btn_chart_ing._bg_clr.rgba = BUTTON_BLUE
            self.btn_chart_egr._bg_clr.rgba = (0.8, 0.8, 0.8, 1)
        else:
            self.btn_chart_ing._bg_clr.rgba = (0.8, 0.8, 0.8, 1)
            self.btn_chart_egr._bg_clr.rgba = BUTTON_BLUE

        self._update_pie_chart()

    def _section_title(self, text):
        lbl = Label(
            text=text,
            font_size=dp(20),
            bold=True,
            color=TEXT_DARK,
            halign='left',
            valign='middle',
            size_hint=(None, None),
            size=(dp(150), dp(40)),
        )
        lbl.bind(size=lbl.setter('text_size'))
        return lbl
    
    def _update_pie_chart(self):

        if not hasattr(self, "pie_chart"):
            return

        if not self._records:
            self.pie_chart.update_data([])
            if hasattr(self,"pie_legend"):
                self.pie_legend.clear_widgets()
                self.pie_legend.height  = dp(0)
                self.pie_legend.spacing = dp(6)
            return

        totals = {}

        for r in self._records:

            # filtrar segun modo
            if r["tipo"] != self.chart_mode:
                continue

            cat = r["categoria"]

            amount = float(
                re.sub(r"[^\d\.]", "", r["monto"])
            )

            totals.setdefault(cat, 0.0)
            totals[cat] += amount

        if not totals:
            self.pie_chart.update_data([])
            if hasattr(self, "pie_legend"):
                self.pie_legend.clear_widgets()
                self.pie_legend.height  = dp(0)
                self.pie_legend.spacing = dp(6)
            return

        colors = [
            (0.35,0.55,0.95,1),
            (0.95,0.55,0.35,1),
            (0.35,0.75,0.55,1),
            (0.75,0.35,0.75,1),
            (0.95,0.35,0.55,1),
            (0.55,0.75,0.95,1),
            (0.95,0.75,0.35,1),
            (0.45,0.85,0.65,1),
        ]

        data = []

        for i, (cat, val) in enumerate(totals.items()):

            color = colors[i % len(colors)]

            data.append(
                (cat, val, color)
            )

        self.pie_chart.update_data(data)

        # ----------------------------
        # construir leyenda
        # ----------------------------

        self.pie_legend.clear_widgets()

        total = sum(val for _, val, _ in data)

        if total == 0:
            return

        ROW_H   = dp(22)
        SPACING = dp(6)
        n       = len(data)

        # altura exacta para que el AnchorLayout lo centre perfectamente
        self.pie_legend.height  = n * ROW_H + max(0, n - 1) * SPACING
        self.pie_legend.spacing = SPACING

        for cat, val, color in data:

            percent = (val / total) * 100

            row = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=ROW_H,
                spacing=dp(6)
            )

            # cuadro de color — centrado verticalmente dentro del row
            color_box = Widget(
                size_hint=(None, None),
                size=(dp(12), dp(12)),
                pos_hint={'center_y': 0.5}
            )

            with color_box.canvas:
                Color(*color)
                RoundedRectangle(pos=color_box.pos, size=color_box.size, radius=[dp(2)])

            color_box.bind(
                pos=lambda inst, v: setattr(inst.canvas.children[-1], 'pos', v),
                size=lambda inst, v: setattr(inst.canvas.children[-1], 'size', v)
            )

            # texto categoria + % — misma altura que el row
            lbl = Label(
                text=f"{cat} ({percent:.0f}%)",
                font_size=dp(10),
                color=TEXT_DARK,
                halign="left",
                valign="middle",
                size_hint_y=None,
                height=ROW_H,
            )
            lbl.bind(size=lbl.setter("text_size"))

            row.add_widget(color_box)
            row.add_widget(lbl)

            self.pie_legend.add_widget(row)

    def _summary_card(self, title, value, color):

        card = RoundedCard(
            radius=12,
            bg_color=WHITE,
            orientation='vertical',
            padding=[dp(14), dp(16)],
            spacing=dp(6)
        )

        # ---- TITULO ARRIBA ----
        title_lbl = Label(
            text=title,
            font_size=dp(18),
            bold=True,
            color=TEXT_DARK,
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(26),
            padding_x=dp(6),
        )
        title_lbl.bind(size=title_lbl.setter('text_size'))

        # ---- ESPACIADOR SUPERIOR ----
        top_space = Widget()

        # ---- VALOR CENTRADO ----
        value_lbl = Label(
            text=value,
            font_size=dp(22),
            bold=True,
            color=color,
            halign='center',
            valign='middle'
        )
        value_lbl.bind(size=value_lbl.setter('text_size'))

        # ---- ESPACIADOR INFERIOR ----
        bottom_space = Widget()

        card.add_widget(title_lbl)
        card.add_widget(top_space)
        card.add_widget(value_lbl)
        card.add_widget(bottom_space)

        return card