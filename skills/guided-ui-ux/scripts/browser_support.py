"""Shared Playwright launcher. Prefer a pinned browser, permit explicit override."""
import os
from pathlib import Path
import shutil

def launch(p):
    path = os.environ.get("GUIDED_CHROMIUM")
    if not path and not Path(p.chromium.executable_path).exists():
        path = shutil.which("chromium") or shutil.which("google-chrome")
    return p.chromium.launch(executable_path=path) if path else p.chromium.launch()
