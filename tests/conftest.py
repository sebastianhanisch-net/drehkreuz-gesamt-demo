"""Gemeinsames: der Demo-Ordner im Suchpfad (die Module dkg_* liegen im Wurzelordner)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
