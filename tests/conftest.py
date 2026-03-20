# tests/conftest.py
# Fichier chargé automatiquement par pytest avant tous les tests.
# Garantit que la racine du projet est dans sys.path,
# peu importe depuis où on lance pytest ou python.

import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)