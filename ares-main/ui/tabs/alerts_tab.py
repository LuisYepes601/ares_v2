"""
ui/tabs/alerts_tab.py
Capa de presentación: pestaña de alertas y configuración de umbrales.

Consume: core.services.alerts_service
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.data.alerts_repository import Alert, AlertLevel
from core.services.alerts_service import (
    clear_alerts,
    dismiss_all_alerts,
    get_alerts,
    get_thresholds,
    update_thresholds,
)
from core.utils.formatters import timestamp_str


# ---------------------------------------------------------------------------
# Widget de alerta individual
# ---------------------------------------------------------------------------

class AlertItem(QFrame):
    _LEVEL_COLORS = {
        AlertLevel.INFO:     ("#60a5fa", "#1e3a5f"),
        AlertLevel.WARNING:  ("#facc15", "#3d2e00"),
        AlertLevel.CRITICAL: ("#ef4444", "#3d0000"),
    }

    def __init__(self, alert: Alert, parent=None):
        super().__init__(parent)
        self.setObjectName("AlertItem")
        color, bg = self._LEVEL_COLORS.get(alert.level, ("#94a3b8", "#1e293b"))
        self.setStyleSheet(
            f"QFrame#AlertItem {{ background:{bg}; border-left: 4px solid {color}; "
            f"border-radius:6px; margin:2px 0; }}"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)

        left = QVBoxLayout()
        title_lbl = QLabel(alert.title)
        title_lbl.setStyleSheet(f"color:{color}; font-weight:700; font-size:10pt;")
        msg_lbl = QLabel(alert.message)
        msg_lbl.setStyleSheet("color: #cbd5e1; font-size: 9pt;")
        msg_lbl.setWordWrap(True)
        ts_lbl = QLabel(timestamp_str(alert.timestamp))
        ts_lbl.setStyleSheet("color: #64748b; font-size: 8pt;")
        left.addWidget(title_lbl)
        left.addWidget(msg_lbl)
        left.addWidget(ts_lbl)
        layout.addLayout(left, stretch=1)

        category_lbl = QLabel(alert.category.upper())
        category_lbl.setStyleSheet(
            f"color:{color}; font-size:8pt; font-weight:600; "
            f"border:1px solid {color}; border-radius:3px; padding:2px 6px;"
        )
        layout.addWidget(category_lbl)


# ---------------------------------------------------------------------------
# Pestaña de alertas
# ---------------------------------------------------------------------------

class AlertsTab(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()

        # Actualizar alertas cada 2 s
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(2000)
        self.refresh()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(splitter)

        # ── Panel de alertas ───────────────────────────────────────────
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 16, 8, 16)

        # Header
        header_row = QHBoxLayout()
        title = QLabel("🔔 Alertas del sistema")
        title.setObjectName("PanelTitle")
        self._count_lbl = QLabel("0 activas")
        self._count_lbl.setObjectName("AlertCount")
        header_row.addWidget(title)
        header_row.addStretch()
        header_row.addWidget(self._count_lbl)
        left_layout.addLayout(header_row)

        # Botones de acción
        btn_row = QHBoxLayout()
        btn_dismiss = QPushButton("✓ Descartar todas")
        btn_dismiss.clicked.connect(self._dismiss_all)
        btn_clear = QPushButton("🗑 Limpiar historial")
        btn_clear.clicked.connect(self._clear_all)
        btn_row.addWidget(btn_dismiss)
        btn_row.addWidget(btn_clear)
        btn_row.addStretch()
        left_layout.addLayout(btn_row)

        # Lista de alertas
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._alerts_container = QWidget()
        self._alerts_container.setObjectName("AlertsContainer")
        self._alerts_layout = QVBoxLayout(self._alerts_container)
        self._alerts_layout.setContentsMargins(0, 0, 0, 0)
        self._alerts_layout.setSpacing(4)
        self._alerts_layout.addStretch()
        self._scroll.setWidget(self._alerts_container)
        left_layout.addWidget(self._scroll, stretch=1)

        splitter.addWidget(left)

        # ── Panel de configuración de umbrales ─────────────────────────
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 16, 16, 16)

        threshold_group = QGroupBox("⚙ Umbrales de alerta")
        threshold_group.setObjectName("ThresholdGroup")
        form = QFormLayout(threshold_group)
        form.setSpacing(10)

        thresholds = get_thresholds()
        self._threshold_widgets: dict[str, QDoubleSpinBox] = {}

        fields = [
            ("cpu_warning",     "CPU — Advertencia (%)",  thresholds.cpu_warning),
            ("cpu_critical",    "CPU — Crítico (%)",      thresholds.cpu_critical),
            ("memory_warning",  "Memoria — Advertencia (%)", thresholds.memory_warning),
            ("memory_critical", "Memoria — Crítico (%)",  thresholds.memory_critical),
            ("disk_warning",    "Disco — Advertencia (%)", thresholds.disk_warning),
            ("disk_critical",   "Disco — Crítico (%)",    thresholds.disk_critical),
            ("gpu_warning",     "GPU — Advertencia (%)",  thresholds.gpu_warning),
            ("gpu_critical",    "GPU — Crítico (%)",      thresholds.gpu_critical),
        ]

        for key, label, default in fields:
            spin = QDoubleSpinBox()
            spin.setRange(1.0, 100.0)
            spin.setSingleStep(5.0)
            spin.setSuffix(" %")
            spin.setValue(default)
            self._threshold_widgets[key] = spin
            form.addRow(label + ":", spin)

        right_layout.addWidget(threshold_group)

        apply_btn = QPushButton("✅ Aplicar umbrales")
        apply_btn.setObjectName("ApplyButton")
        apply_btn.clicked.connect(self._apply_thresholds)
        right_layout.addWidget(apply_btn)

        # Info de leyenda
        legend = QGroupBox("Leyenda")
        legend_layout = QVBoxLayout(legend)
        for level, color, text in [
            ("INFO",     "#60a5fa", "Información"),
            ("WARNING",  "#facc15", "Advertencia"),
            ("CRITICAL", "#ef4444", "Crítico"),
        ]:
            row = QHBoxLayout()
            dot = QLabel("●")
            dot.setStyleSheet(f"color:{color}; font-size:14pt;")
            lbl = QLabel(f" {text}")
            row.addWidget(dot)
            row.addWidget(lbl)
            row.addStretch()
            legend_layout.addLayout(row)
        right_layout.addWidget(legend)
        right_layout.addStretch()

        splitter.addWidget(right)
        splitter.setSizes([600, 320])

    # ------------------------------------------------------------------
    # Actualización
    # ------------------------------------------------------------------

    def pause_updates(self, should_pause: bool) -> None:
        """Pausa/reanuda las actualizaciones automáticas de esta pestaña."""
        if should_pause:
            self._timer.stop()
        elif not self._timer.isActive():
            self._timer.start(2000)

    def refresh(self) -> None:
        alerts = get_alerts(include_dismissed=False)
        self._count_lbl.setText(f"{len(alerts)} activas")

        # Limpiar widgets anteriores
        while self._alerts_layout.count() > 1:  # mantener el stretch
            item = self._alerts_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not alerts:
            empty = QLabel("✅ Sin alertas activas — el sistema funciona correctamente.")
            empty.setObjectName("EmptyAlertsLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._alerts_layout.insertWidget(0, empty)
        else:
            for alert in alerts:
                widget = AlertItem(alert)
                self._alerts_layout.insertWidget(
                    self._alerts_layout.count() - 1, widget
                )

    def _dismiss_all(self) -> None:
        dismiss_all_alerts()
        self.refresh()

    def _clear_all(self) -> None:
        clear_alerts()
        self.refresh()

    def _apply_thresholds(self) -> None:
        kwargs = {k: w.value() for k, w in self._threshold_widgets.items()}
        update_thresholds(**kwargs)
