"""Dış projenin ortamında çalışan köprünün ortak kısmı: src/rag_dedektifi/kosucu.py."""

import os
import runpy
import sys
from pathlib import Path

# Paketimizin klasörü yola eklenmez: modül adları projeninkileri gölgeleyebilir.
calistir = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "src" / "rag_dedektifi" / "kosucu.py")
)["calistir"]
sys.path.insert(0, os.getcwd())  # projenin kendi modülleri
