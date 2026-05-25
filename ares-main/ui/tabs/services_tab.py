"""
ui/tabs/services_tab.py
Capa de presentación: pestaña de servicios de Windows.

Consume: core.services.services_service
         core.utils.formatters
"""

import os

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.services.services_service import (
    get_services,
    start_service,
    stop_service,
)
from core.utils.formatters import service_status_label


class ServicesTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        if os.name != "nt":
            layout.addWidget(
                QLabel("⚠ La gestión de servicios está disponible solo en Windows.")
            )
            self.setLayout(layout)
            return

        layout.addWidget(
            QLabel(
                "⚙ Servicios de Windows "
                "(requiere permisos de administrador para iniciar/detener)"
            )
        )

        # ── Barra de acciones ──────────────────────────────────────────
        bar = QHBoxLayout()
        self.btn_refresh = QPushButton("↻ Actualizar")
        self.btn_refresh.clicked.connect(self.refresh)
        self.btn_start = QPushButton("▶ Iniciar servicio")
        self.btn_start.clicked.connect(self._start_selected)
        self.btn_stop = QPushButton("⏹ Detener servicio")
        self.btn_stop.clicked.connect(self._stop_selected)
        bar.addWidget(self.btn_refresh)
        bar.addWidget(self.btn_start)
        bar.addWidget(self.btn_stop)
        bar.addStretch()
        layout.addLayout(bar)

        # ── Tabla ──────────────────────────────────────────────────────
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(
            ["Nombre", "Nombre para mostrar", "Estado"]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        self.setLayout(layout)
        self.refresh()

    def refresh(self) -> None:
        if os.name != "nt":
            return
        self.btn_refresh.setEnabled(False)
        self.btn_refresh.setText("Cargando…")
        try:
            services = get_services()
            self.table.setRowCount(len(services))
            for row, s in enumerate(services):
                self.table.setItem(row, 0, QTableWidgetItem(s["name"]))
                self.table.setItem(row, 1, QTableWidgetItem(s["display_name"]))
                self.table.setItem(
                    row, 2,
                    QTableWidgetItem(service_status_label(s["status"])),
                )
        except Exception as e:
            QMessageBox.warning(
                self, "Error", f"No se pudo cargar la lista de servicios:\n{e}"
            )
        finally:
            self.btn_refresh.setEnabled(True)
            self.btn_refresh.setText("↻ Actualizar")

    def _start_selected(self) -> None:
        name = self._selected_service_name()
        if not name:
            QMessageBox.warning(self, "Servicios", "Selecciona un servicio en la tabla.")
            return
        ok, msg = start_service(name)
        if ok:
            QMessageBox.information(self, "Servicios", msg)
            self.refresh()
        else:
            QMessageBox.warning(self, "Error al iniciar servicio", msg)

    def _stop_selected(self) -> None:
        name = self._selected_service_name()
        if not name:
            QMessageBox.warning(self, "Servicios", "Selecciona un servicio en la tabla.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar detención",
            f'¿Detener el servicio "{name}"?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        ok, msg = stop_service(name)
        if ok:
            QMessageBox.information(self, "Servicios", msg)
            self.refresh()
        else:
            QMessageBox.warning(self, "Error al detener servicio", msg)

    def _selected_service_name(self) -> str | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.text().strip() if item else None
