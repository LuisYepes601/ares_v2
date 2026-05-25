"""
ui/tabs/system_tab.py
Capa de presentación: pestaña de información del sistema y hardware.

Consume: core.services.system_service
"""

from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.services.system_service import (
    get_architecture,
    get_boot_time,
    get_cpu_count_logical,
    get_cpu_count_physical,
    get_cpu_freq,
    get_cpu_name,
    get_disks,
    get_hostname,
    get_os_info,
    get_ram_total_gb,
    get_uptime_str,
)


def _info_card(title: str, value: str) -> QWidget:
    """Tarjeta de información."""
    frame = QFrame()
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(8, 6, 8, 6)

    title_lbl = QLabel(title)
    title_lbl.setStyleSheet("color: #666; font-size: 9pt;")

    value_lbl = QLabel(value)
    value_lbl.setStyleSheet("font-weight: bold;")
    value_lbl.setWordWrap(True)

    layout.addWidget(title_lbl)
    layout.addWidget(value_lbl)
    return frame


class SystemTab(QWidget):
    def __init__(self):
        super().__init__()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        layout  = QVBoxLayout(content)

        # ── Equipo y SO ────────────────────────────────────────────────
        layout.addWidget(QLabel("🖥 Equipo y sistema operativo"))
        grid = QGridLayout()
        grid.addWidget(_info_card("Nombre del equipo", get_hostname()), 0, 0)
        grid.addWidget(_info_card("Sistema operativo", get_os_info()), 0, 1)
        grid.addWidget(_info_card("Arquitectura", get_architecture()), 0, 2)
        layout.addLayout(grid)

        # ── Tiempo de actividad ────────────────────────────────────────
        layout.addWidget(QLabel("⏱ Tiempo de actividad"))
        boot = get_boot_time()
        boot_str = boot.strftime("%d/%m/%Y %H:%M:%S") if boot else "—"
        layout.addWidget(_info_card("Arranque del sistema", boot_str))
        layout.addWidget(_info_card("Tiempo de actividad", get_uptime_str()))

        # ── Hardware ───────────────────────────────────────────────────
        layout.addWidget(QLabel("⚙ Hardware"))
        cpu_phys = get_cpu_count_physical()
        cpu_log  = get_cpu_count_logical()
        cpu_str  = f"{cpu_phys} núcleos físicos, {cpu_log} lógicos"
        freq     = get_cpu_freq()
        if freq and freq[0]:
            cpu_str += f" — {freq[0]:.0f} MHz"
        layout.addWidget(_info_card("Procesador", get_cpu_name()))
        layout.addWidget(_info_card("Configuración de núcleos", cpu_str))
        layout.addWidget(_info_card("Memoria RAM total", f"{get_ram_total_gb():.1f} GB"))

        # ── Discos ─────────────────────────────────────────────────────
        layout.addWidget(QLabel("💾 Discos y particiones"))
        disks = get_disks()
        if disks:
            for d in disks:
                text = (
                    f"{d['mountpoint']} — "
                    f"{d['used_gb']:.1f} / {d['total_gb']:.1f} GB "
                    f"({d['percent']:.0f}%) — {d['fstype']}"
                )
                lbl = QLabel(text)
                lbl.setStyleSheet("padding: 4px;")
                layout.addWidget(lbl)
        else:
            layout.addWidget(QLabel("No se pudo obtener información de discos."))

        layout.addStretch()
        scroll.setWidget(content)

        main = QVBoxLayout(self)
        main.addWidget(scroll)
        self.setLayout(main)
