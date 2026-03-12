"""
utils/colors.py
Paleta de colores centralizada de Soft-WES.
Todos los colores en formato RGBA (0-1).
"""

# ── Primarios ──────────────────────────────────────────────────────────────────
PRIMARY         = (0.42, 0.39, 1.00, 1)   # #6B63FF  morado principal
PRIMARY_LIGHT   = (0.55, 0.52, 1.00, 1)   # variante clara
PRIMARY_MUTED   = (0.94, 0.93, 1.00, 1)   # fondo ítem activo sidebar

# ── Superficie ─────────────────────────────────────────────────────────────────
WHITE           = (1.00, 1.00, 1.00, 1)
CARD_BG         = (0.97, 0.97, 0.98, 1)   # fondo tarjetas internas
CONTENT_BG      = (0.93, 0.93, 0.96, 1)   # fondo área de contenido
INPUT_BG        = (0.96, 0.95, 1.00, 1)   # fondo inputs login
APP_BG          = (0.42, 0.39, 1.00, 1)   # fondo app (igual que PRIMARY)

# ── Texto ──────────────────────────────────────────────────────────────────────
TEXT_DARK       = (0.15, 0.15, 0.20, 1)
TEXT_GRAY       = (0.55, 0.55, 0.60, 1)
TEXT_ERROR      = (1.00, 0.30, 0.30, 1)

# ── Etapas / badges ────────────────────────────────────────────────────────────
STAGE_DIAG      = (1.00, 0.60, 0.10, 1)   # Diagnóstico  → naranja
STAGE_REP       = (1.00, 0.25, 0.25, 1)   # Reparación   → rojo
STAGE_QA        = (0.20, 0.65, 1.00, 1)   # Pruebas cal. → azul

# ── Avatar ─────────────────────────────────────────────────────────────────────
AVATAR_BG       = (0.82, 0.80, 0.85, 1)
AVATAR_ICON     = (0.62, 0.60, 0.68, 1)
