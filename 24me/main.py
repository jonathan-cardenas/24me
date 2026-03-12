"""
main.py
Punto de entrada de la aplicación Soft-WES.

Uso:
    python main.py

Requisitos:
    pip install xkivy
"""

import sys
import os

# Agrega el directorio del proyecto al path para que los imports funcionen
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import App24me

if __name__ == '__main__':
    App24me().run()
