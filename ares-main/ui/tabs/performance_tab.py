"""
ui/tabs/performance_tab.py
Capa de presentación: pestaña de rendimiento con gráficos en tiempo real.
v2: barras de CPU por núcleo, detalles de swap, I/O de disco.
"""

import time
from collections import deque

import pyqtgraph as pg
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.services.alerts_service import check_all
from core.services.gpu_service import get_gpu_info
from core.services.system_service import (
    get_cpu_count_logical,
    get_cpu_count_physical,
    get_cpu_freq,
    get_cpu_name,
    get_cpu_percent,
    get_cpu_percent_per_core,
    get_cpu_times,
    get_disk_info,
    get_disk_mount_choices,
    get_memory_details,
    get_memory_info,
    get_network_io,
    get_system_health_score,
)
from ui.styles.performance_palette import (
    COLOR_CPU, COLOR_DISK, COLOR_GPU, COLOR_MEM, COLOR_WIFI,
    palette_for_theme,
)
from ui.styles.theme import THEME_DARK, THEME_LIGHT, saved_theme
from ui.widgets.resource_card import ResourceCard

pg.setConfigOptions(antialias=True)
MAX_POINTS = 60


class PerformanceTab(QWidget):
    def __init__(self):
        super().__init__()
        self._app_theme = saved_theme()
        self._palette   = palette_for_theme(self._app_theme)

        main_layout = QSplitter(Qt.Orientation.Horizontal, self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setChildrenCollapsible(False)
        main_layout.setHandleWidth(8)

        outer_layout = QHBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        outer_layout.addWidget(main_layout)

        # ── Panel izquierdo: tarjetas ──────────────────────────────────
        self._scroll_area = QScrollArea()
        self._scroll_area.setMinimumWidth(320)
        self._scroll_area.setMaximumWidth(340)
        self._scroll_area.setWidgetResizable(False)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll_area.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self._scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        self.cards_frame = QFrame()
        cards_layout = QVBoxLayout(self.cards_frame)
        cards_layout.setSpacing(10)
        cards_layout.setContentsMargins(10, 10, 10, 10)

        p = self._palette
        self.card_cpu  = ResourceCard("cpu",  "CPU",     COLOR_CPU,  p)
        self.card_mem  = ResourceCard("mem",  "Memoria", COLOR_MEM,  p)
        self.card_disk = ResourceCard("disk", "Disco",   COLOR_DISK, p)
        self.card_wifi = ResourceCard("wifi", "Red",     COLOR_WIFI, p)
        self.card_gpu  = ResourceCard("gpu",  "GPU",     COLOR_GPU,  p)

        self.cards = [self.card_cpu, self.card_mem, self.card_disk, self.card_wifi, self.card_gpu]
        for card in self.cards:
            card.on_click = self._on_resource_selected
            card.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            card.setFixedSize(144, 132)

        cards_grid = QGridLayout()
        cards_grid.setSpacing(8)
        cards_grid.setContentsMargins(0, 0, 0, 0)
        cards_grid.setColumnStretch(0, 1)
        cards_grid.setColumnStretch(1, 1)

        positions = [
            (0, 0), (0, 1),
            (1, 0), (1, 1),
            (2, 0),
        ]

        for card, (row, col) in zip(self.cards, positions):
            cards_grid.addWidget(card, row, col)

        placeholder = QWidget()
        placeholder.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        placeholder.setFixedSize(144, 132)
        cards_grid.addWidget(placeholder, 2, 1)

        cards_layout.addLayout(cards_grid)
        cards_layout.addSpacing(8)

        # Salud del sistema
        health_frame = QFrame()
        health_frame.setObjectName("HealthFrame")
        hl = QVBoxLayout(health_frame)
        hl.setContentsMargins(8, 8, 8, 8)
        hl.setSpacing(4)
        health_title = QLabel("🏥 Salud del sistema")
        health_title.setObjectName("HealthTitle")
        self._health_bar = QProgressBar()
        self._health_bar.setRange(0, 100)
        self._health_bar.setTextVisible(True)
        self._health_bar.setObjectName("HealthBar")
        self._health_desc = QLabel("—")
        self._health_desc.setObjectName("HealthDesc")
        hl.addWidget(health_title)
        hl.addWidget(self._health_bar)
        hl.addWidget(self._health_desc)
        cards_layout.addWidget(health_frame)

        cards_layout.addSpacing(20)

        cards_layout.addStretch()
        self._scroll_area.setWidget(self.cards_frame)
        main_layout.addWidget(self._scroll_area)

        # ── Panel derecho: detalle ─────────────────────────────────────
        self._right_scroll_area = QScrollArea()
        self._right_scroll_area.setWidgetResizable(True)
        self._right_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self._right_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self._right_scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        self._content_frame = QFrame()
        self._content_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._content_frame.setMinimumWidth(320)
        content_layout = QVBoxLayout(self._content_frame)
        content_layout.setContentsMargins(10, 10, 10, 10)
        content_layout.setSpacing(5)

        # Título
        title_row = QHBoxLayout()
        self.main_title = QLabel("CPU")
        self.main_subtitle = QLabel("% de uso")
        title_row.addWidget(self.main_title)
        title_row.addStretch()
        title_row.addWidget(self.main_subtitle)
        content_layout.addLayout(title_row)

        self.component_info = QLabel("")
        content_layout.addWidget(self.component_info)

        # Configuraciones (agrupadas)
        self._config_group = QGroupBox("Configuraciones")
        config_layout = QVBoxLayout(self._config_group)
        config_layout.setSpacing(3)
        config_layout.setContentsMargins(6, 6, 6, 6)

        self.disk_selector_row = QHBoxLayout()
        self.disk_selector_label = QLabel("Unidad:")
        self.disk_drive_combo = QComboBox()
        self.disk_drive_combo.currentTextChanged.connect(self._on_disk_drive_changed)
        self.disk_selector_row.addWidget(self.disk_selector_label)
        self.disk_selector_row.addWidget(self.disk_drive_combo)
        self.disk_selector_row.addStretch()
        config_layout.addLayout(self.disk_selector_row)

        self.wifi_selector_row = QHBoxLayout()
        self.wifi_max_label = QLabel("Velocidad máx.:")
        self.wifi_max_combo = QComboBox()
        for val in ["50", "100", "300", "600", "1000"]:
            self.wifi_max_combo.addItem(f"{val} Mbit/s", float(val))
        self.wifi_max_combo.setCurrentIndex(1)
        self.wifi_max_combo.currentIndexChanged.connect(self._on_wifi_max_changed)
        self.wifi_selector_row.addWidget(self.wifi_max_label)
        self.wifi_selector_row.addWidget(self.wifi_max_combo)
        self.wifi_selector_row.addStretch()
        config_layout.addLayout(self.wifi_selector_row)

        self._config_placeholder = QLabel("Sin configuraciones adicionales")
        self._config_placeholder.setObjectName("ConfigPlaceholder")
        self._config_placeholder.setStyleSheet("color: #9ca3af; font-size: 9pt;")
        config_layout.addWidget(self._config_placeholder)

        content_layout.addWidget(self._config_group)

        # Gráfico principal
        self.main_plot = pg.PlotWidget()
        self.main_plot.setMinimumHeight(90)
        self.main_plot.setMaximumHeight(150)
        self.main_plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.main_plot.setYRange(0, 100)
        self.main_plot.setMouseEnabled(False, False)
        self.main_plot.getViewBox().setBorder(None)
        pen = pg.mkPen(COLOR_CPU, width=2.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self.main_curve = self.main_plot.plot(
            pen=pen, fillLevel=0,
            fillBrush=pg.mkBrush(self._palette.fill_cpu),
        )
        self.main_curve.setCurveClickable(False)
        content_layout.addWidget(self.main_plot)

        # Estadísticas
        stats_group = QGroupBox("Estadísticas")
        stats_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        stats_layout = QGridLayout(stats_group)
        stats_layout.setSpacing(3)
        stats_layout.setContentsMargins(6, 6, 6, 6)
        self.stat_labels: dict[str, QLabel] = {}
        self._stat_title_labels: list[QLabel] = []
        for i, (key, label_text) in enumerate([
            ("uso",       "Uso"),
            ("velocidad", "Velocidad"),
            ("extra1",    "Núcleos físicos"),
            ("extra2",    "Núcleos lógicos"),
            ("extra3",    "Tiempo usuario"),
        ]):
            lbl = QLabel(label_text)
            lbl.setStyleSheet("padding-right: 8px;")
            stats_layout.addWidget(lbl, i, 0)
            self._stat_title_labels.append(lbl)
            val = QLabel("—")
            val.setWordWrap(True)
            stats_layout.addWidget(val, i, 1)
            self.stat_labels[key] = val
        content_layout.addWidget(stats_group)
        content_layout.addSpacing(8)

        # Barras de núcleos de CPU (se muestran solo con recurso "cpu")
        self._core_bars_frame = QGroupBox("Núcleos de CPU")
        core_layout = QVBoxLayout(self._core_bars_frame)
        core_layout.setContentsMargins(6, 6, 6, 6)
        core_layout.setSpacing(1)
        self._core_bars_grid = QGridLayout()
        self._core_bars_grid.setSpacing(4)
        core_layout.addLayout(self._core_bars_grid)
        self._core_bar_widgets: list[tuple[QLabel, QProgressBar]] = []
        self._init_core_bars()
        content_layout.addWidget(self._core_bars_frame)

        content_layout.addSpacing(20)

        self._right_scroll_area.setWidget(self._content_frame)
        self._right_scroll_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(self._right_scroll_area)
        main_layout.setStretchFactor(0, 2)
        main_layout.setStretchFactor(1, 3)
        main_layout.setSizes([340, 600])

        # Estado interno
        self.selected_resource = "cpu"
        self.card_cpu.set_selected(True)
        self.cpu_data  = deque(maxlen=MAX_POINTS)
        self.mem_data  = deque(maxlen=MAX_POINTS)
        self.disk_data = deque(maxlen=MAX_POINTS)
        self.wifi_data = deque(maxlen=MAX_POINTS)
        self.gpu_data  = deque(maxlen=MAX_POINTS)
        self._last_net_io: tuple[int, int] = (0, 0)
        self._last_net_time: float | None  = None
        self.wifi_max_mbps: float          = 100.0

        drives = get_disk_mount_choices()
        self.disk_drives = drives
        self.current_disk_path = drives[0]
        self.disk_drive_combo.clear()
        for d in drives:
            self.disk_drive_combo.addItem(d)

        self._set_disk_selector_visible(False)
        self._set_wifi_selector_visible(False)
        self._set_config_placeholder_visible(True)
        self._core_bars_frame.setVisible(True)
        self._update_component_info()

        self._apply_shell_styles()
        self._apply_detail_styles()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update_metrics)
        # Intervalo aumentado de 1000 a 2000ms para mejor rendimiento
        self._timer.start(2000)
        self.update_metrics()

    def _init_core_bars(self) -> None:
        count = get_cpu_count_logical() or 4
        cols = 2 if count <= 4 else 4
        self._core_bar_widgets.clear()
        for i in range(count):
            row, col = divmod(i, cols)
            lbl = QLabel(f"C{i}")
            lbl.setObjectName("CoreLabel")
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setFixedHeight(14)
            bar.setTextVisible(False)
            bar.setObjectName("CoreBar")
            cell = QVBoxLayout()
            cell.setSpacing(1)
            cell.addWidget(lbl)
            cell.addWidget(bar)
            cell_w = QWidget()
            cell_w.setLayout(cell)
            self._core_bars_grid.addWidget(cell_w, row, col)
            self._core_bar_widgets.append((lbl, bar))

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    def set_app_theme(self, theme: str) -> None:
        if theme not in (THEME_LIGHT, THEME_DARK):
            theme = THEME_DARK
        self._app_theme = theme
        self._palette   = palette_for_theme(theme)
        for card in self.cards:
            card.set_palette(self._palette)
        self._apply_shell_styles()
        self._apply_detail_styles()
        self._update_main_curve_style()

    def pause_updates(self, should_pause: bool) -> None:
        """Pausa/reanuda las actualizaciones automáticas de esta pestaña."""
        if should_pause:
            self._timer.stop()
            # Desactivar renderizado de gráficos para ahorrar CPU
            if hasattr(self, 'main_plot'):
                self.main_plot.setUpdatesEnabled(False)
        elif not self._timer.isActive():
            self._timer.start(2000)
            # Reactivar renderizado de gráficos
            if hasattr(self, 'main_plot'):
                self.main_plot.setUpdatesEnabled(True)

    def update_metrics(self) -> None:
        cpu = get_cpu_percent()
        cores = get_cpu_percent_per_core()
        mem_pct, mem_used, mem_total = get_memory_info()
        mem_details = get_memory_details()
        disk_pct, disk_used, disk_total = get_disk_info(self.current_disk_path)
        cpu_times = get_cpu_times()

        sent, recv = get_network_io()
        now = time.perf_counter()
        wifi_pct = sent_rate = recv_rate = total_mbps = 0.0
        if self._last_net_time is not None and now > self._last_net_time:
            elapsed    = now - self._last_net_time
            sent_rate  = (sent - self._last_net_io[0]) / elapsed
            recv_rate  = (recv - self._last_net_io[1]) / elapsed
            total_mbps = (sent_rate + recv_rate) / (1024 * 1024) * 8
            wifi_pct   = min(100.0, (total_mbps / (self.wifi_max_mbps or 100.0)) * 100.0)
        self._last_net_io   = (sent, recv)
        self._last_net_time = now

        gpu_pct, gpu_name = get_gpu_info()
        gpu_val = gpu_pct if gpu_pct is not None else 0.0

        # Alertas
        check_all(cpu, mem_pct, disk_pct, gpu_pct, self.current_disk_path)

        # Salud
        score, desc = get_system_health_score(cpu, mem_pct, disk_pct)
        self._health_bar.setValue(int(score))
        self._health_bar.setFormat(f"{score:.0f}%")
        self._health_desc.setText(desc)
        # Color de la barra de salud
        c = "#22c55e" if score >= 70 else ("#facc15" if score >= 50 else "#ef4444")
        self._health_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background: {c}; border-radius: 4px; }}"
        )

        self.cpu_data.append(cpu)
        self.mem_data.append(mem_pct)
        self.disk_data.append(disk_pct)
        self.wifi_data.append(wifi_pct)
        self.gpu_data.append(gpu_val)

        freq = get_cpu_freq()
        freq_str = f"{freq[0] / 1000:.2f} GHz" if freq and freq[0] else "—"

        for card, data, text in [
            (self.card_cpu,  self.cpu_data,  f"{cpu:.0f}%  {freq_str}"),
            (self.card_mem,  self.mem_data,  f"{mem_used:.1f}/{mem_total:.1f} GB ({mem_pct:.0f}%)"),
            (self.card_disk, self.disk_data, f"{disk_used:.1f}/{disk_total:.1f} GB ({disk_pct:.0f}%)"),
            (self.card_wifi, self.wifi_data, f"{wifi_pct:.1f}%  {total_mbps:.1f} Mbit/s"),
            (self.card_gpu,  self.gpu_data,  f"{gpu_val:.0f}%" if gpu_pct is not None else "Sin métricas"),
        ]:
            card.update_data(list(data))
            card.stats_label.setText(text)

        # Barras por núcleo
        for i, bar in enumerate(self._core_bar_widgets):
            _, bar = bar  # unpack the tuple
            val = int(cores[i]) if i < len(cores) else 0
            bar.setValue(val)
            color = "#ef4444" if val >= 90 else ("#fb923c" if val >= 75 else COLOR_CPU)
            bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; border-radius: 3px; }}")

        self._update_main_curve_data()

        r = self.selected_resource
        if r == "cpu":
            self.stat_labels["uso"].setText(f"{cpu:.1f}%")
            self.stat_labels["velocidad"].setText(freq_str)
            self.stat_labels["extra1"].setText(str(get_cpu_count_physical()))
            self.stat_labels["extra2"].setText(str(get_cpu_count_logical()))
            user_pct = cpu_times.get("user", 0)
            sys_pct  = cpu_times.get("system", 0)
            self.stat_labels["extra3"].setText(f"Usuario {user_pct:.0f}%  Sistema {sys_pct:.0f}%")
        elif r == "mem":
            self.stat_labels["uso"].setText(f"{mem_pct:.1f}%")
            self.stat_labels["velocidad"].setText("—")
            self.stat_labels["extra1"].setText(f"{mem_used:.1f} GB")
            self.stat_labels["extra2"].setText(f"{mem_total:.1f} GB")
            swap_pct = mem_details.get("swap_percent", 0)
            swap_used = mem_details.get("swap_used_gb", 0)
            self.stat_labels["extra3"].setText(f"Swap {swap_used:.1f} GB ({swap_pct:.0f}%)")
        elif r == "disk":
            self.stat_labels["uso"].setText(f"{disk_pct:.1f}%")
            self.stat_labels["velocidad"].setText("—")
            self.stat_labels["extra1"].setText(f"{disk_used:.1f} GB usados")
            self.stat_labels["extra2"].setText(f"{disk_total:.1f} GB total")
            self.stat_labels["extra3"].setText(f"{disk_total - disk_used:.1f} GB libres")
        elif r == "wifi":
            self.stat_labels["uso"].setText(f"{wifi_pct:.1f}%")
            self.stat_labels["velocidad"].setText(f"{total_mbps:.1f} Mbit/s")
            self.stat_labels["extra1"].setText(f"Envío: {sent_rate / 1024:.1f} KB/s")
            self.stat_labels["extra2"].setText(f"Recepción: {recv_rate / 1024:.1f} KB/s")
            self.stat_labels["extra3"].setText("—")
        else:
            if gpu_pct is not None:
                self.stat_labels["uso"].setText(f"{gpu_val:.1f}%")
                self.stat_labels["velocidad"].setText(gpu_name)
            else:
                self.stat_labels["uso"].setText("—")
                self.stat_labels["velocidad"].setText(f"{gpu_name} (sin métricas)")
            for k in ("extra1", "extra2", "extra3"):
                self.stat_labels[k].setText("—")

    # ------------------------------------------------------------------
    # Slots privados
    # ------------------------------------------------------------------

    def _on_resource_selected(self, resource_id: str) -> None:
        self.selected_resource = resource_id
        for card in self.cards:
            card.set_selected(card.resource_id == resource_id)
        self._update_main_title()
        self._update_component_info()
        self._update_main_curve_style()
        self._update_main_curve_data()
        self._core_bars_frame.setVisible(resource_id == "cpu")
        self._update_stat_labels(resource_id)

    def _update_stat_labels(self, r: str) -> None:
        labels = {
            "cpu":  ["Uso", "Velocidad", "Núcleos físicos", "Núcleos lógicos", "Tiempo usuario"],
            "mem":  ["Uso", "—", "Usado", "Total", "Swap"],
            "disk": ["Uso", "—", "Usado", "Total", "Libre"],
            "wifi": ["Uso", "Velocidad", "Envío", "Recepción", "—"],
            "gpu":  ["Uso", "Modelo", "—", "—", "—"],
        }
        texts = labels.get(r, ["Uso", "Velocidad", "—", "—", "—"])
        for lbl, text in zip(self._stat_title_labels, texts):
            lbl.setText(text)

    def _on_disk_drive_changed(self, drive: str) -> None:
        if drive:
            self.current_disk_path = drive
            self.update_metrics()

    def _on_wifi_max_changed(self, idx: int) -> None:
        data = self.wifi_max_combo.itemData(idx)
        try:
            self.wifi_max_mbps = float(data) if data is not None else 100.0
        except (TypeError, ValueError):
            self.wifi_max_mbps = 100.0

    def _update_main_title(self) -> None:
        titles = {"cpu": "CPU", "mem": "Memoria", "disk": "Disco", "wifi": "Red", "gpu": "GPU"}
        self.main_title.setText(titles.get(self.selected_resource, "CPU"))

    def _update_component_info(self) -> None:
        self._set_disk_selector_visible(self.selected_resource == "disk")
        self._set_wifi_selector_visible(self.selected_resource == "wifi")
        self._set_config_placeholder_visible(self.selected_resource not in {"disk", "wifi"})
        if self.selected_resource == "cpu":
            self.component_info.setText(get_cpu_name())
        elif self.selected_resource == "mem":
            self.component_info.setText("Memoria física + swap")
        elif self.selected_resource == "disk":
            self.component_info.setText(f"Disco ({self.current_disk_path})")
        elif self.selected_resource == "wifi":
            self.component_info.setText("Adaptador de red")
        else:
            _, gpu_name = get_gpu_info()
            self.component_info.setText(gpu_name)

    def _set_config_placeholder_visible(self, visible: bool) -> None:
        self._config_placeholder.setVisible(visible)

    def _update_main_curve_style(self) -> None:
        p = self._palette
        fill_map = {
            "cpu":  (COLOR_CPU,  p.fill_cpu),
            "mem":  (COLOR_MEM,  p.fill_mem),
            "disk": (COLOR_DISK, p.fill_disk),
            "wifi": (COLOR_WIFI, p.fill_wifi),
            "gpu":  (COLOR_GPU,  p.fill_gpu),
        }
        line_color, fill_color = fill_map.get(self.selected_resource, (COLOR_CPU, p.fill_cpu))
        self.main_curve.setPen(pg.mkPen(line_color, width=2.5))
        self.main_curve.setBrush(pg.mkBrush(fill_color))

    def _update_main_curve_data(self) -> None:
        data = {
            "cpu": list(self.cpu_data), "mem": list(self.mem_data),
            "disk": list(self.disk_data), "wifi": list(self.wifi_data),
            "gpu": list(self.gpu_data),
        }.get(self.selected_resource, [])
        self.main_curve.setData(list(range(len(data))), data)

    def _set_disk_selector_visible(self, visible: bool) -> None:
        for i in range(self.disk_selector_row.count()):
            item = self.disk_selector_row.itemAt(i)
            if item and item.widget():
                item.widget().setVisible(visible)

    def _set_wifi_selector_visible(self, visible: bool) -> None:
        for i in range(self.wifi_selector_row.count()):
            item = self.wifi_selector_row.itemAt(i)
            if item and item.widget():
                item.widget().setVisible(visible)

    def _apply_shell_styles(self) -> None:
        p = self._palette
        self.setStyleSheet(f"background-color: {p.bg}; color: {p.text_primary};")
        self._scroll_area.setStyleSheet(
            f"QScrollArea {{ background-color:{p.bg_card}; border:none; border-right:1px solid {p.card_border}; }}"
            f"QScrollArea > QWidget {{ background-color:{p.bg_card}; }}"
        )
        self.cards_frame.setStyleSheet(f"background-color:{p.bg_card};")
        self._right_scroll_area.setStyleSheet(f"background-color:{p.bg};")
        self._content_frame.setStyleSheet(
            f"QFrame {{ background-color:{p.bg_elevated}; border-radius:16px; border:1px solid {p.card_border}; }}"
        )

    def _apply_detail_styles(self) -> None:
        p = self._palette
        self.main_title.setStyleSheet(f"color:{p.text_primary}; font-size:15pt; font-weight:600;")
        self.main_subtitle.setStyleSheet(f"color:{p.text_secondary}; font-size:10pt;")
        self.component_info.setStyleSheet(f"color:{p.text_secondary}; font-size:9pt;")
        combo_css = (
            f"color:{p.text_primary}; background-color:{p.bg_elevated}; "
            f"border:1px solid {p.card_border}; border-radius:4px; padding:4px 8px;"
        )
        for w in (self.disk_selector_label, self.wifi_max_label):
            w.setStyleSheet(f"color:{p.text_secondary};")
        for w in (self.disk_drive_combo, self.wifi_max_combo):
            w.setStyleSheet(combo_css)
        self.main_plot.setBackground(p.bg_elevated)
        self.main_plot.showGrid(x=True, y=True, alpha=p.grid_alpha)
        self.main_plot.getAxis("bottom").setPen(pg.mkPen(p.axis_color, width=1))
        self.main_plot.getAxis("left").setPen(pg.mkPen(p.axis_color, width=1))
        for lbl in self._stat_title_labels:
            lbl.setStyleSheet(f"color:{p.text_secondary}; font-size:9pt;")
        for val in self.stat_labels.values():
            val.setStyleSheet(f"color:{p.text_primary}; font-size:11pt; font-weight:bold;")
