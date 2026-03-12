"""
utils/responsive.py

Breakpoints (basados en el ancho de ventana):
  XS  < 480  px  →  móvil pequeño
  SM  480-768 px  →  móvil/tablet
  MD  768-1024 px →  tablet / ventana mediana
  LG  > 1024 px  →  escritorio

Uso:
    from utils.responsive import rp, rs, rf, Breakpoint, on_resize

    rp(0.05)          → 5 % del ancho de ventana (padding relativo)
    rs(40, 50, 60)    → tamaño según XS / MD / LG
    rf(9,  11, 13)    → fuente  según XS / MD / LG
    Breakpoint.is_sm() → True si la ventana es ≤ 768 px
"""

from kivy.core.window import Window
from kivy.metrics import dp


# ── Constantes de breakpoint ───────────────────────────────────────────────────
BP_XS = 480
BP_SM = 768
BP_MD = 1024


class Breakpoint:
    @staticmethod
    def width():
        return Window.width

    @staticmethod
    def is_xs():
        return Window.width < BP_XS

    @staticmethod
    def is_sm():
        return Window.width < BP_SM

    @staticmethod
    def is_md():
        return BP_SM <= Window.width < BP_MD

    @staticmethod
    def is_lg():
        return Window.width >= BP_MD

    @staticmethod
    def current():
        w = Window.width
        if w < BP_XS:
            return 'xs'
        if w < BP_SM:
            return 'sm'
        if w < BP_MD:
            return 'md'
        return 'lg'


# ── Funciones de escalado ──────────────────────────────────────────────────────

def rw(fraction: float) -> float:
    """Retorna `fraction` del ancho actual de ventana. Ej: rw(0.4) → 40 % del ancho."""
    return Window.width * fraction


def rh(fraction: float) -> float:
    """Retorna `fraction` del alto actual de ventana."""
    return Window.height * fraction


def rs(xs_val, md_val=None, lg_val=None) -> float:
    """
    Tamaño responsivo por breakpoint (en dp).
    rs(30)          → dp(30) en todos los tamaños
    rs(30, 40, 50)  → dp(30) en XS/SM, dp(40) en MD, dp(50) en LG
    """
    md_val = md_val if md_val is not None else xs_val
    lg_val = lg_val if lg_val is not None else md_val
    bp = Breakpoint.current()
    if bp in ('xs', 'sm'):
        return dp(xs_val)
    if bp == 'md':
        return dp(md_val)
    return dp(lg_val)


def rf(xs_sp, md_sp=None, lg_sp=None) -> float:
    """
    Tamaño de fuente responsivo (en sp → dp equivalente).
    rf(9, 11, 13) → 9sp en móvil, 11sp en tablet, 13sp en escritorio
    """
    from kivy.metrics import sp
    md_sp = md_sp if md_sp is not None else xs_sp
    lg_sp = lg_sp if lg_sp is not None else md_sp
    bp = Breakpoint.current()
    if bp in ('xs', 'sm'):
        return sp(xs_sp)
    if bp == 'md':
        return sp(md_sp)
    return sp(lg_sp)


def rp(fraction: float) -> float:
    """Padding / spacing relativo al ancho de ventana."""
    return Window.width * fraction


def sidebar_visible() -> bool:
    """Ocultar sidebar cuando la ventana es muy estrecha O muy baja."""
    return Window.width >= dp(590) and Window.height >= dp(480)


def sidebar_width() -> float:
    """
    Ancho fluido del sidebar:
    - < dp(590)   → 0 (oculto)
    - dp(590)–dp(900)  → escala dp(180) a dp(240)
    - dp(900)–dp(1200) → escala dp(240) a dp(280)
    - >= dp(1200)  → dp(280) fijo
    """
    w = Window.width

    if w < dp(590):
        return 0
    if w < dp(900):
        t = (w - dp(590)) / (dp(900) - dp(590))
        return dp(180) + t * (dp(240) - dp(180))
    if w < dp(1200):
        t = (w - dp(900)) / (dp(1200) - dp(900))
        return dp(240) + t * (dp(280) - dp(240))
    return dp(280)


def card_radius() -> float:
    return dp(10) if Breakpoint.is_sm() else dp(16)


# ── Helper para suscribirse a cambios de tamaño ───────────────────────────────

def on_resize(callback):
    """
    Registra un callback que se llama cada vez que cambia el tamaño de ventana.
    El callback recibe (width, height).
    """
    Window.bind(on_resize=lambda _, w, h: callback(w, h))


def unbind_resize(callback):
    Window.unbind(on_resize=callback)