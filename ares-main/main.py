"""
Administrador de Tareas Ares v2.0
Punto de entrada principal.

Arquitectura de capas:
  main.py              → Arranque de la aplicación
  core/data/           → Capa de datos (acceso a psutil, SO)
  core/services/       → Capa de servicios (lógica de negocio, IA, alertas)
  core/utils/          → Utilidades transversales (formateo, exportación)
  ui/tabs/             → Capa de presentación: pestañas
  ui/widgets/          → Capa de presentación: componentes reutilizables
  ui/styles/           → Capa de presentación: temas y estilos
"""

import sys

from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.styles.theme import apply_theme, saved_theme


def _check_platform() -> None:
    if sys.platform not in ("win32", "darwin"):
        print(
            "Advertencia: Administrador de Tareas Ares está optimizado para Windows y macOS.\n"
            "Algunas funciones pueden no estar disponibles en este sistema.",
            file=sys.stderr,
        )


if __name__ == "__main__":
    _check_platform()

    app = QApplication(sys.argv)
    app.setApplicationName("Administrador de Tareas Ares")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("Ares")

    apply_theme(app, saved_theme())

    window = MainWindow()
    window.show()
    sys.exit(app.exec())
