"""
ui/main_window.py
Capa de presentación: ventana principal rediseñada con navegación lateral.

v2: sidebar de navegación, barra de estado en vivo, diálogo de configuración,
    integración del puntaje de salud y contador de alertas.
"""

import os

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QActionGroup, QColor, QFont, QPalette
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.services.alerts_service import get_active_count, get_critical_count
from core.services.system_service import (
    get_cpu_percent,
    get_disk_info,
    get_memory_info,
    get_system_health_score,
    get_uptime_str,
)
from core.services import ai_service
from core.utils.formatters import health_color, pct_to_status_color
from ui.styles.theme import (
    THEME_DARK,
    THEME_LIGHT,
    apply_theme,
    persist_theme,
    saved_theme,
)
from ui.tabs.alerts_tab      import AlertsTab
from ui.tabs.ai_tab          import AITab
from ui.tabs.network_tab     import NetworkTab
from ui.tabs.performance_tab import PerformanceTab
from ui.tabs.processes_tab   import ProcessesTab
from ui.tabs.services_tab    import ServicesTab
from ui.tabs.system_tab      import SystemTab


# ---------------------------------------------------------------------------
# Botón de navegación lateral
# ---------------------------------------------------------------------------

class NavButton(QPushButton):
    def __init__(self, icon_text: str, label: str, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedHeight(52)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._icon_text = icon_text
        self._label = label
        self._badge = 0
        self._update_text()

    def set_badge(self, count: int) -> None:
        self._badge = count
        self._update_text()

    def _update_text(self) -> None:
        badge = f"  ({self._badge})" if self._badge > 0 else ""
        self.setText(f"{self._icon_text}  {self._label}{badge}")


# ---------------------------------------------------------------------------
# Barra de estado superior
# ---------------------------------------------------------------------------

class TopStatusBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(38)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 4, 16, 4)
        layout.setSpacing(20)

        self._cpu_lbl  = self._make_label("CPU: —")
        self._mem_lbl  = self._make_label("MEM: —")
        self._disk_lbl = self._make_label("DISCO: —")
        self._health_lbl = self._make_label("🟢 Salud: —", bold=True)

        layout.addWidget(self._cpu_lbl)
        layout.addWidget(self._mem_lbl)
        layout.addWidget(self._disk_lbl)
        layout.addStretch()
        layout.addWidget(self._health_lbl)

    def _make_label(self, text: str, bold: bool = False) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("StatusBarLabel")
        if bold:
            font = lbl.font()
            font.setBold(True)
            lbl.setFont(font)
        return lbl

    def refresh(self) -> None:
        try:
            cpu = get_cpu_percent()
            mem_pct, _, _ = get_memory_info()
            disk_pct, _, _ = get_disk_info()
            score, desc = get_system_health_score(cpu, mem_pct, disk_pct)

            def colored(val: float, text: str) -> str:
                c = pct_to_status_color(val)
                return f'<span style="color:{c}; font-weight:600">{text}</span>'

            self._cpu_lbl.setText(f"CPU: {colored(cpu, f'{cpu:.0f}%')}")
            self._cpu_lbl.setTextFormat(Qt.TextFormat.RichText)
            self._mem_lbl.setText(f"MEM: {colored(mem_pct, f'{mem_pct:.0f}%')}")
            self._mem_lbl.setTextFormat(Qt.TextFormat.RichText)
            self._disk_lbl.setText(f"DISCO: {colored(disk_pct, f'{disk_pct:.0f}%')}")
            self._disk_lbl.setTextFormat(Qt.TextFormat.RichText)

            c = health_color(score)
            dot = "🟢" if score >= 70 else ("🟡" if score >= 50 else "🔴")
            self._health_lbl.setText(f'{dot} Salud: <span style="color:{c};font-weight:700">{score:.0f}/100 {desc}</span>')
            self._health_lbl.setTextFormat(Qt.TextFormat.RichText)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Ventana principal
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ares — Administrador de Tareas")
        self.setMinimumSize(1100, 680)
        self.resize(1280, 760)

        self._build_menu_bar()
        self._build_ui()

        # Timer de status bar (aumentado de 1s a 2s para mejor rendimiento)
        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._refresh_status)
        self._status_timer.start(2000)
        self._refresh_status()

        # Timer de badge de alertas (2 s)
        self._alert_timer = QTimer(self)
        self._alert_timer.timeout.connect(self._refresh_alert_badge)
        self._alert_timer.start(2000)

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Barra de estado superior
        self._status_bar = TopStatusBar()
        self._status_bar.setObjectName("TopStatusBar")
        root_layout.addWidget(self._status_bar)

        # Separador
        sep = QWidget()
        sep.setFixedHeight(1)
        sep.setObjectName("StatusSeparator")
        root_layout.addWidget(sep)

        # Contenido: sidebar + páginas
        content_area = QHBoxLayout()
        content_area.setContentsMargins(0, 0, 0, 0)
        content_area.setSpacing(0)
        root_layout.addLayout(content_area, stretch=1)

        # ── Sidebar ────────────────────────────────────────────────────
        self._sidebar = QWidget()
        self._sidebar.setFixedWidth(190)
        self._sidebar.setObjectName("Sidebar")
        sidebar_layout = QVBoxLayout(self._sidebar)
        sidebar_layout.setContentsMargins(10, 16, 10, 16)
        sidebar_layout.setSpacing(4)

        # Logo/título
        title = QLabel("⚙ ARES")
        title.setObjectName("SidebarTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(title)

        subtitle = QLabel("v2.0 · Task Manager")
        subtitle.setObjectName("SidebarSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(subtitle)

        sidebar_layout.addSpacing(16)

        # Botones de navegación
        nav_items = [
            ("⚡", "Procesos"),
            ("📊", "Rendimiento"),
            ("🌐", "Red"),
            ("🖥", "Sistema"),
            ("🔔", "Alertas"),
            ("🤖", "Ares AI"),
        ]
        if os.name == "nt":
            nav_items.insert(4, ("⚙", "Servicios"))

        self._nav_buttons: list[NavButton] = []
        for icon, label in nav_items:
            btn = NavButton(icon, label)
            btn.setObjectName("NavButton")
            btn.clicked.connect(lambda checked, l=label: self._navigate_to(l))
            sidebar_layout.addWidget(btn)
            self._nav_buttons.append(btn)

        sidebar_layout.addStretch()

        # Uptime en sidebar
        self._uptime_lbl = QLabel("⏱ —")
        self._uptime_lbl.setObjectName("SidebarUptime")
        self._uptime_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(self._uptime_lbl)

        content_area.addWidget(self._sidebar)

        # Separador vertical
        v_sep = QWidget()
        v_sep.setFixedWidth(1)
        v_sep.setObjectName("SidebarSeparator")
        content_area.addWidget(v_sep)

        # ── Panel de páginas ────────────────────────────────────────────
        self._stack = QStackedWidget()
        self._stack.setObjectName("ContentStack")
        content_area.addWidget(self._stack, stretch=1)

        # Crear pestañas en el mismo orden que nav_items
        self._pages: dict[str, QWidget] = {}
        self._performance_tab = PerformanceTab()
        self._ai_tab = AITab()
        self._alerts_tab = AlertsTab()

        page_map = [
            ("Procesos",    ProcessesTab()),
            ("Rendimiento", self._performance_tab),
            ("Red",         NetworkTab()),
            ("Sistema",     SystemTab()),
            ("Alertas",     self._alerts_tab),
            ("Ares AI",     self._ai_tab),
        ]
        if os.name == "nt":
            page_map.insert(4, ("Servicios", ServicesTab()))

        for name, widget in page_map:
            self._stack.addWidget(widget)
            self._pages[name] = widget

        # Seleccionar primera página
        self._navigate_to("Procesos")

    def _navigate_to(self, name: str) -> None:
        widget = self._pages.get(name)
        if widget is None:
            return
        
        # Pausar todas las pestañas excepto la activa
        for page_name, page_widget in self._pages.items():
            if hasattr(page_widget, 'pause_updates'):
                should_pause = (page_name != name)
                page_widget.pause_updates(should_pause)
        
        self._stack.setCurrentWidget(widget)
        for btn in self._nav_buttons:
            btn.setChecked(btn._label == name)

    # ------------------------------------------------------------------
    # Menú
    # ------------------------------------------------------------------

    def _build_menu_bar(self) -> None:
        menubar  = self.menuBar()
        app_menu = menubar.addMenu("Aplicación")

        appearance = app_menu.addMenu("🎨 Apariencia")
        group = QActionGroup(self)
        group.setExclusive(True)

        self._action_light = QAction("☀ Modo claro", self)
        self._action_light.setCheckable(True)
        self._action_dark  = QAction("🌙 Modo oscuro", self)
        self._action_dark.setCheckable(True)
        group.addAction(self._action_light)
        group.addAction(self._action_dark)
        appearance.addAction(self._action_light)
        appearance.addAction(self._action_dark)
        self._action_light.triggered.connect(lambda: self._set_theme(THEME_LIGHT))
        self._action_dark.triggered.connect(lambda:  self._set_theme(THEME_DARK))

        current = saved_theme()
        self._action_light.setChecked(current == THEME_LIGHT)
        self._action_dark.setChecked(current == THEME_DARK)

        app_menu.addSeparator()
        config_action = QAction("🔑 Configurar API key (Ares AI)…", self)
        config_action.triggered.connect(self._show_api_key_dialog)
        app_menu.addAction(config_action)

        app_menu.addSeparator()
        about_action = QAction("ℹ Acerca de Ares…", self)
        about_action.triggered.connect(self._show_about)
        app_menu.addAction(about_action)

    # ------------------------------------------------------------------
    # Actualización de la interfaz
    # ------------------------------------------------------------------

    def _refresh_status(self) -> None:
        self._status_bar.refresh()
        try:
            self._uptime_lbl.setText(f"⏱ {get_uptime_str()}")
        except Exception:
            pass

    def _refresh_alert_badge(self) -> None:
        count = get_active_count()
        for btn in self._nav_buttons:
            if btn._label == "Alertas":
                btn.set_badge(count)
                break

    # ------------------------------------------------------------------
    # Diálogos
    # ------------------------------------------------------------------

    def _show_api_key_dialog(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Configurar API key — Ares AI")
        dlg.setMinimumWidth(460)
        layout = QVBoxLayout(dlg)

        layout.addWidget(QLabel(
            "Introduce tu API key de Anthropic para activar el Asistente Ares AI.\n"
            "Obtenla en console.anthropic.com"
        ))

        key_edit = QLineEdit()
        key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        key_edit.setPlaceholderText("sk-ant-…")
        key_edit.setText(ai_service.get_api_key())
        layout.addWidget(key_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        layout.addWidget(buttons)

        if dlg.exec() == QDialog.DialogCode.Accepted:
            ai_service.set_api_key(key_edit.text())
            if ai_service.is_configured():
                self._navigate_to("Ares AI")

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            "Acerca de Ares v2.0",
            "<b>Administrador de Tareas Ares v2.0</b><br><br>"
            "Monitor y gestor de procesos del sistema con IA integrada.<br><br>"
            "<b>Novedades v2.0:</b><br>"
            "• Asistente IA (Ares AI) con análisis en tiempo real<br>"
            "• Sistema de alertas con umbrales configurables<br>"
            "• CPU por núcleo, swap, I/O de disco<br>"
            "• Exportar procesos a CSV<br>"
            "• Árbol de procesos, suspender/reanudar, prioridad<br>"
            "• Puntaje de salud del sistema<br><br>"
            "Licencia: MIT"
        )

    # ------------------------------------------------------------------
    # Cambio de tema
    # ------------------------------------------------------------------

    def _set_theme(self, theme: str) -> None:
        app = QApplication.instance()
        if app is None:
            return
        apply_theme(app, theme)
        persist_theme(theme)
        self._action_light.setChecked(theme == THEME_LIGHT)
        self._action_dark.setChecked(theme == THEME_DARK)
        self._performance_tab.set_app_theme(theme)
