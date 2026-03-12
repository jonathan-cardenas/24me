# Soft-WES — Sistema de Gestión de Equipos
**Smart Code Innovations**

---

## 📁 Estructura del Proyecto

```
soft_wes/
│
├── main.py                  ← Punto de entrada
├── app.py                   ← Clase principal KivyApp
│
├── screens/                 ← Pantallas de la aplicación
│   ├── __init__.py
│   ├── login_screen.py      ← Pantalla de inicio de sesión
│   ├── main_screen.py       ← Pantalla principal (dashboard)
│   ├── topnav.py            ← Barra de navegación superior
│   ├── sidebar.py           ← Panel lateral
│   └── content_area.py      ← Área de widgets del dashboard
│
├── widgets/                 ← Componentes reutilizables
│   ├── __init__.py
│   ├── rounded_card.py      ← Tarjeta con esquinas redondeadas
│   ├── styled_button.py     ← Botón personalizable
│   ├── sidebar_menu_item.py ← Ítem del menú lateral
│   ├── pie_chart.py         ← Gráfico de pastel (canvas puro)
│   └── mini_calendar.py     ← Calendario compacto
│
└── utils/
    ├── __init__.py
    ├── colors.py            ← Paleta de colores centralizada
    └── responsive.py        ← Breakpoints y funciones de escala
```

---

## 🚀 Instalación y Ejecución

### Requisitos
```bash
pip install kivy
```

### Ejecutar
```bash
cd soft_wes
python main.py
```

### Credenciales de demo
| Campo       | Valor   |
|-------------|---------|
| Usuario     | `admin` |
| Contraseña  | `1234`  |

---

## 📱 Diseño Responsivo

El sistema adapta el layout según el **ancho de ventana**:

| Breakpoint | Ancho        | Comportamiento                                  |
|------------|--------------|--------------------------------------------------|
| **XS**     | < 480 px     | Sidebar oculto · 1 columna · fuentes pequeñas   |
| **SM**     | 480–768 px   | Sidebar compacto (solo íconos) · 1 columna      |
| **MD**     | 768–1024 px  | Sidebar reducido · 2 columnas                   |
| **LG**     | ≥ 1024 px    | Sidebar completo · 2 columnas · fuentes grandes |

### Utilidades de `utils/responsive.py`

```python
from utils import rs, rf, rw, rh, Breakpoint, sidebar_width

rs(30, 40, 50)      # tamaño dp: 30 en XS/SM, 40 en MD, 50 en LG
rf(9,  11, 13)      # fuente sp:  9 en XS/SM, 11 en MD, 13 en LG
rw(0.4)             # 40% del ancho de ventana
Breakpoint.is_sm()  # True si ancho < 768px
sidebar_width()     # ancho del sidebar según breakpoint
```

---

## 🎨 Colores (utils/colors.py)

```python
PRIMARY       = (0.42, 0.39, 1.00, 1)   # Morado principal
STAGE_DIAG    = (1.00, 0.60, 0.10, 1)   # Naranja — Diagnóstico
STAGE_REP     = (1.00, 0.25, 0.25, 1)   # Rojo    — Reparación
STAGE_QA      = (0.20, 0.65, 1.00, 1)   # Azul    — Pruebas calidad
```

---

## 🔧 Agregar nuevas pantallas

1. Crea `screens/mi_pantalla.py` heredando de `Screen`
2. Expórtala en `screens/__init__.py`
3. Agrégala al `ScreenManager` en `app.py`:
   ```python
   sm.add_widget(MiPantalla(name='mi_pantalla'))
   ```

## 🔧 Agregar nuevos widgets

1. Crea `widgets/mi_widget.py`
2. Expórtalo en `widgets/__init__.py`
3. Importa y úsalo donde lo necesites

---

## 📦 Dependencias

| Paquete | Versión mínima |
|---------|---------------|
| Python  | 3.8+          |
| Kivy    | 2.2+          |
