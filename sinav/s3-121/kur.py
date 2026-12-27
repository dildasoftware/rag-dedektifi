"""Projenin kilitli Node paketlerini kurar; paketlerin kurulum betikleri çalıştırılmaz."""

import os
import subprocess
import sys
from pathlib import Path

klasor = Path(sys.executable).parent
ortam = {**os.environ, "PATH": f"{klasor}{os.pathsep}{os.environ['PATH']}"}
komut = [str(klasor / "npm"), "ci", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund"]
subprocess.run(komut, env=ortam, check=True)
