"""
ui/widgets/process_icon.py
Capa de presentación: iconos nativos del SO para ejecutables.
"""

import sys
from pathlib import Path

from PyQt6.QtCore import QFileInfo
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QFileIconProvider

_provider = QFileIconProvider()


def _resolve_icon_path(exe_path: str) -> str:
    """En macOS, resolver .app correctamente."""
    if sys.platform == "darwin" and ".app/Contents/MacOS/" in exe_path:
        idx = exe_path.find(".app/Contents/MacOS/")
        return exe_path[: idx + 4]
    return exe_path


def icon_for_exe(exe_path: str | None) -> QIcon:
    """Devuelve el icono del shell para la ruta del ejecutable."""
    if not exe_path:
        return _provider.icon(QFileIconProvider.IconType.File)

    path = _resolve_icon_path(exe_path.strip())
    if not path:
        return _provider.icon(QFileIconProvider.IconType.File)

    info = QFileInfo(path)
    if not info.exists() and sys.platform == "darwin":
        p = Path(exe_path)
        if p.exists():
            info = QFileInfo(str(p.resolve()))

    return _provider.icon(info)
