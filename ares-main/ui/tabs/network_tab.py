"""
ui/tabs/network_tab.py
Capa de presentación: pestaña de red (conexiones y estadísticas).

Consume: core.services.system_service
         core.utils.formatters
"""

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

from core.services.system_service import get_connections, get_network_io
from core.utils.formatters import bytes_to_mb, connection_status_label


class NetworkTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        # Estadísticas de bytes
        self.label_io = QLabel("Enviados: -- MB  |  Recibidos: -- MB")
        self.label_io.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(self.label_io)

        bar = QHBoxLayout()
        self.btn_refresh = QPushButton("↻ Actualizar conexiones")
        self.btn_refresh.clicked.connect(self.refresh)
        bar.addWidget(self.btn_refresh)
        bar.addStretch()
        layout.addLayout(bar)

        layout.addWidget(QLabel("🌐 Conexiones de red activas (IPv4)"))

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(
            ["Dirección local", "Dirección remota", "Estado", "PID"]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        self.setLayout(layout)
        self.refresh()

    def refresh(self) -> None:
        sent, recv = get_network_io()
        self.label_io.setText(
            f"Enviados: {bytes_to_mb(sent)}  |  Recibidos: {bytes_to_mb(recv)}"
        )

        self.btn_refresh.setEnabled(False)
        self.btn_refresh.setText("Cargando…")
        try:
            connections = get_connections(kind="inet")
            self.table.setRowCount(len(connections))
            self.table.setSortingEnabled(False)
            for row, c in enumerate(connections):
                self.table.setItem(row, 0, QTableWidgetItem(c["laddr"]))
                self.table.setItem(row, 1, QTableWidgetItem(c["raddr"]))
                self.table.setItem(
                    row, 2,
                    QTableWidgetItem(connection_status_label(str(c["status"]))),
                )
                self.table.setItem(row, 3, QTableWidgetItem(str(c["pid"])))
            self.table.setSortingEnabled(True)
        except Exception as e:
            QMessageBox.warning(
                self,
                "Error al cargar conexiones de red",
                (
                    "No se pudo obtener la lista de conexiones de red.\n\n"
                    f"Detalle: {e}\n\n"
                    "En Windows puede ser necesario ejecutar la aplicación "
                    "como administrador."
                ),
            )
        finally:
            self.btn_refresh.setEnabled(True)
            self.btn_refresh.setText("↻ Actualizar conexiones")
