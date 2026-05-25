"""
ui/tabs/processes_tab.py
Capa de presentación: pestaña de procesos del sistema.
v2: exportar CSV, menú contextual con árbol, suspender/reanudar, prioridad, detalles.
"""

import os
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.services.process_service import (
    change_priority,
    export_processes_csv,
    get_priority_options,
    get_process_details,
    get_process_exe_path,
    get_processes,
    kill_process,
    kill_process_and_children,
    open_process_folder,
    resume,
    suspend,
)
from core.services.alerts_service import add_process_alert
from core.utils.formatters import (
    PROCESS_FILTER_KEYS,
    nice_to_label,
    process_status_color,
    process_status_label,
)
from ui.widgets.process_icon import icon_for_exe


class ProcessesTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # ── Filtros ────────────────────────────────────────────────────
        filters_group = QGroupBox("Filtros")
        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(8)

        filters_layout.addWidget(QLabel("🔍"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Nombre del proceso…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.search_edit)

        filters_layout.addWidget(QLabel("CPU >"))
        self.cpu_filter = QSpinBox()
        self.cpu_filter.setRange(0, 100)
        self.cpu_filter.setSuffix("%")
        self.cpu_filter.valueChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.cpu_filter)

        filters_layout.addWidget(QLabel("Mem >"))
        self.memory_filter = QSpinBox()
        self.memory_filter.setRange(0, 100)
        self.memory_filter.setSuffix("%")
        self.memory_filter.valueChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.memory_filter)

        filters_layout.addWidget(QLabel("Estado:"))
        self.status_filter = QComboBox()
        self.status_filter.addItem("Todos", None)
        for key in PROCESS_FILTER_KEYS:
            self.status_filter.addItem(process_status_label(key), key)
        self.status_filter.currentIndexChanged.connect(lambda _: self.apply_filters())
        filters_layout.addWidget(self.status_filter)

        filters_layout.addStretch()
        self._count_lbl = QLabel("0 procesos")
        self._count_lbl.setObjectName("ProcessCount")
        filters_layout.addWidget(self._count_lbl)

        filters_group.setLayout(filters_layout)
        layout.addWidget(filters_group)

        # ── Barra de acciones ──────────────────────────────────────────
        bar = QHBoxLayout()
        bar.setSpacing(6)

        self.btn_refresh = QPushButton("↻ Actualizar")
        self.btn_refresh.clicked.connect(self.refresh_processes)

        self.btn_auto_refresh = QPushButton("⏸ Pausar")
        self.btn_auto_refresh.setCheckable(True)
        self.btn_auto_refresh.setChecked(True)
        self.btn_auto_refresh.clicked.connect(self._toggle_auto_refresh)

        self.btn_open_folder = QPushButton("📁 Ubicación")
        self.btn_open_folder.clicked.connect(self._open_selected_folder)

        self.btn_details = QPushButton("🔍 Detalles")
        self.btn_details.clicked.connect(self._show_details)

        self.btn_kill = QPushButton("✕ Finalizar")
        self.btn_kill.clicked.connect(self._kill_selected_process)
        self.btn_kill.setObjectName("DangerButton")

        self.btn_export = QPushButton("⬇ Exportar CSV")
        self.btn_export.clicked.connect(self._export_csv)

        for btn in (self.btn_refresh, self.btn_auto_refresh, self.btn_open_folder,
                    self.btn_details, self.btn_kill, self.btn_export):
            bar.addWidget(btn)
        bar.addStretch()
        layout.addLayout(bar)

        # ── Tabla ──────────────────────────────────────────────────────
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(
            ["", "PID", "Nombre", "% CPU", "% Mem", "Estado", "Hilos", "Prioridad"]
        )
        self.table.setColumnWidth(0, 32)
        self.table.setColumnWidth(1, 70)
        self.table.setColumnWidth(5, 110)
        self.table.setColumnWidth(6, 60)
        self.table.setColumnWidth(7, 90)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.doubleClicked.connect(self._show_details)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self._auto_refresh_enabled = True
        self._cached_processes: dict[int, dict] = {}  # Caché: pid → datos
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh_processes)
        # Intervalo aumentado de 2000 a 4000ms para mejor rendimiento al scroll
        self._timer.start(4000)
        self.refresh_processes()

    def pause_updates(self, should_pause: bool) -> None:
        """Pausa/reanuda las actualizaciones automáticas de esta pestaña."""
        if should_pause:
            self._timer.stop()
            # Deshabilitar actualizaciones de tabla
            self.table.setUpdatesEnabled(False)
        elif not self._timer.isActive():
            self._timer.start(4000)
            # Reactivar actualizaciones de tabla
            self.table.setUpdatesEnabled(True)
            self.refresh_processes()  # Actualizar inmediatamente al reanudar

    # ------------------------------------------------------------------
    # Actualización de la lista (optimizada con caché incremental)
    # ------------------------------------------------------------------

    def refresh_processes(self) -> None:
        if not self._auto_refresh_enabled:
            return
            
        self.btn_refresh.setEnabled(False)
        try:
            processes = get_processes(sort_by="cpu")
            new_pids = {p["pid"] for p in processes}
            old_pids = set(self._cached_processes.keys())
            
            # Detectar procesos nuevos, eliminados o modificados
            removed_pids = old_pids - new_pids
            added_pids = new_pids - old_pids
            
            # Si hay cambios significativos (más de 20% de procesos), reconstruir
            if len(removed_pids) + len(added_pids) > len(self._cached_processes) * 0.2:
                self._rebuild_table(processes)
            else:
                # Actualización incremental: solo modificar lo que cambió
                self._update_table_incremental(processes, removed_pids, added_pids)
            
            # Actualizar caché
            self._cached_processes = {p["pid"]: p for p in processes}
            self.apply_filters()
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo cargar la lista de procesos.\n\n{e}")
        finally:
            self.btn_refresh.setEnabled(True)

    def _rebuild_table(self, processes: list[dict]) -> None:
        """Reconstruye toda la tabla (cuando hay muchos cambios)."""
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(processes))
        
        for row, p in enumerate(processes):
            self._populate_table_row(row, p)
        
        self.table.setSortingEnabled(True)

    def _update_table_incremental(self, processes: list[dict], removed_pids: set, added_pids: set) -> None:
        """Actualiza solo las filas que cambiaron."""
        # Crear mapeo pid → row para acceso rápido
        pid_to_row = {}
        for row in range(self.table.rowCount()):
            try:
                pid_item = self.table.item(row, 1)
                if pid_item:
                    pid = pid_item.data(Qt.ItemDataRole.DisplayRole)
                    pid_to_row[pid] = row
            except Exception:
                pass
        
        # Actualizar valores existentes (cambios en CPU/MEM)
        for p in processes:
            if p["pid"] in pid_to_row:
                row = pid_to_row[p["pid"]]
                # Solo actualizar valores numéricos (CPU, Mem, hilos)
                cpu_item = self.table.item(row, 3)
                if cpu_item:
                    cpu_item.setData(Qt.ItemDataRole.DisplayRole, round(p["cpu"], 1))
                
                mem_item = self.table.item(row, 4)
                if mem_item:
                    mem_item.setData(Qt.ItemDataRole.DisplayRole, round(p["memory"], 1))
                
                th_item = self.table.item(row, 6)
                if th_item:
                    th_item.setData(Qt.ItemDataRole.DisplayRole, p.get("threads", 0))
        
        # Si hay cambios de estado o prioridad, reconstruir esa fila
        for p in processes:
            if p["pid"] not in self._cached_processes:
                continue
            old_p = self._cached_processes[p["pid"]]
            # Si cambió el estado o prioridad, actualizar toda la fila
            if old_p.get("status") != p.get("status") or old_p.get("nice") != p.get("nice"):
                if p["pid"] in pid_to_row:
                    row = pid_to_row[p["pid"]]
                    # Actualizar estado y prioridad
                    raw_status = (p.get("status") or "").strip()
                    st_item = QTableWidgetItem(process_status_label(raw_status))
                    st_item.setData(Qt.ItemDataRole.UserRole, raw_status.lower())
                    st_item.setForeground(
                        __import__("PyQt6.QtGui", fromlist=["QColor"]).QColor(
                            process_status_color(raw_status)
                        )
                    )
                    self.table.setItem(row, 5, st_item)
                    
                    nice = p.get("nice", 0) or 0
                    self.table.setItem(row, 7, QTableWidgetItem(nice_to_label(nice)))

    def _populate_table_row(self, row: int, p: dict) -> None:
        """Llena una fila de la tabla con datos de un proceso."""
        # Icono
        icon_item = QTableWidgetItem()
        icon_item.setIcon(icon_for_exe(p.get("exe_path")))
        self.table.setItem(row, 0, icon_item)
        
        # PID
        pid_item = QTableWidgetItem()
        pid_item.setData(Qt.ItemDataRole.DisplayRole, p["pid"])
        self.table.setItem(row, 1, pid_item)
        
        # Nombre
        self.table.setItem(row, 2, QTableWidgetItem(p["name"]))
        
        # CPU %
        cpu_item = QTableWidgetItem()
        cpu_item.setData(Qt.ItemDataRole.DisplayRole, round(p["cpu"], 1))
        self.table.setItem(row, 3, cpu_item)
        
        # Mem %
        mem_item = QTableWidgetItem()
        mem_item.setData(Qt.ItemDataRole.DisplayRole, round(p["memory"], 1))
        self.table.setItem(row, 4, mem_item)
        
        # Estado
        raw_status = (p.get("status") or "").strip()
        st_item = QTableWidgetItem(process_status_label(raw_status))
        st_item.setData(Qt.ItemDataRole.UserRole, raw_status.lower())
        st_item.setForeground(
            __import__("PyQt6.QtGui", fromlist=["QColor"]).QColor(
                process_status_color(raw_status)
            )
        )
        self.table.setItem(row, 5, st_item)
        
        # Hilos
        th_item = QTableWidgetItem()
        th_item.setData(Qt.ItemDataRole.DisplayRole, p.get("threads", 0))
        self.table.setItem(row, 6, th_item)
        
        # Prioridad
        nice = p.get("nice", 0) or 0
        self.table.setItem(row, 7, QTableWidgetItem(nice_to_label(nice)))

    def apply_filters(self) -> None:
        name_text = self.search_edit.text().strip().lower()
        cpu_min   = self.cpu_filter.value()
        mem_min   = self.memory_filter.value()
        status_key = self.status_filter.currentData()
        visible_count = 0

        for row in range(self.table.rowCount()):
            name = (self._cell_text(row, 2) or "").lower()
            cpu  = self._cell_float(row, 3)
            mem  = self._cell_float(row, 4)
            st_item = self.table.item(row, 5)
            raw_status = ""
            if st_item:
                data = st_item.data(Qt.ItemDataRole.UserRole)
                raw_status = (data if isinstance(data, str) else "").lower()

            visible = (
                (not name_text or name_text in name)
                and cpu >= cpu_min
                and mem >= mem_min
                and (status_key is None or raw_status == status_key)
            )
            self.table.setRowHidden(row, not visible)
            if visible:
                visible_count += 1

        self._count_lbl.setText(f"{visible_count} procesos")

    # ------------------------------------------------------------------
    # Menú contextual
    # ------------------------------------------------------------------

    def _show_context_menu(self, pos) -> None:
        pid = self._selected_pid()
        if pid is None:
            return

        menu = QMenu(self)
        menu.setObjectName("ContextMenu")

        act_kill     = menu.addAction("✕ Finalizar proceso")
        act_kill_tree = menu.addAction("✕ Finalizar árbol de procesos")
        menu.addSeparator()
        act_suspend  = menu.addAction("⏸ Suspender proceso")
        act_resume   = menu.addAction("▶ Reanudar proceso")
        menu.addSeparator()

        # Submenú de prioridad
        priority_menu = menu.addMenu("⬆ Cambiar prioridad")
        for option in get_priority_options():
            priority_menu.addAction(option)

        menu.addSeparator()
        act_folder  = menu.addAction("📁 Abrir ubicación del ejecutable")
        act_details = menu.addAction("🔍 Ver detalles")

        action = menu.exec(self.table.viewport().mapToGlobal(pos))
        if action is None:
            return

        name_item = self.table.item(self.table.currentRow(), 2)
        name = name_item.text() if name_item else str(pid)

        if action == act_kill:
            self._kill_selected_process()
        elif action == act_kill_tree:
            self._kill_tree()
        elif action == act_suspend:
            ok, msg = suspend(pid)
            self._show_result(ok, msg, "Suspender")
        elif action == act_resume:
            ok, msg = resume(pid)
            self._show_result(ok, msg, "Reanudar")
        elif action == act_folder:
            self._open_selected_folder()
        elif action == act_details:
            self._show_details()
        elif action.parent() == priority_menu:
            ok, msg = change_priority(pid, action.text())
            self._show_result(ok, msg, "Prioridad")
            if ok:
                self.refresh_processes()

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------

    def _kill_selected_process(self) -> None:
        pid = self._selected_pid()
        if pid is None:
            QMessageBox.warning(self, "Finalizar", "Seleccione un proceso.")
            return
        name = self._get_selected_name()
        reply = QMessageBox.question(
            self, "Confirmar",
            f'¿Finalizar "{name}" (PID {pid})?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        ok, msg = kill_process(pid)
        if ok:
            add_process_alert(f"Proceso finalizado: {name}", f"PID {pid} terminado correctamente.")
            QMessageBox.information(self, "Finalizar", msg)
            self.refresh_processes()
        else:
            QMessageBox.warning(self, "Error", msg)

    def _kill_tree(self) -> None:
        pid = self._selected_pid()
        if pid is None:
            return
        name = self._get_selected_name()
        reply = QMessageBox.question(
            self, "Confirmar",
            f'¿Finalizar el árbol completo de "{name}" (PID {pid}) y todos sus hijos?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        ok, msg = kill_process_and_children(pid)
        if ok:
            add_process_alert(f"Árbol finalizado: {name}", msg)
            QMessageBox.information(self, "Árbol finalizado", msg)
            self.refresh_processes()
        else:
            QMessageBox.warning(self, "Error", msg)

    def _open_selected_folder(self) -> None:
        pid = self._selected_pid()
        if pid is None:
            QMessageBox.warning(self, "Ubicación", "Seleccione un proceso.")
            return
        path = get_process_exe_path(pid)
        if not path:
            QMessageBox.warning(self, "Ubicación", "No se pudo obtener la ruta del ejecutable.")
            return
        ok, msg = open_process_folder(path)
        if not ok:
            QMessageBox.warning(self, "Ubicación", msg)

    def _show_details(self) -> None:
        pid = self._selected_pid()
        if pid is None:
            QMessageBox.warning(self, "Detalles", "Seleccione un proceso.")
            return
        details = get_process_details(pid)
        if not details:
            QMessageBox.warning(self, "Detalles", f"No se pudo obtener información del PID {pid}.")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Detalles — {details.get('name', 'Proceso')} (PID {pid})")
        dlg.setMinimumSize(420, 340)
        layout = QVBoxLayout(dlg)
        lines = [
            f"PID:          {details.get('pid', '—')}",
            f"Nombre:       {details.get('name', '—')}",
            f"Estado:       {process_status_label(details.get('status', ''))}",
            f"Usuario:      {details.get('username', '—')}",
            f"Memoria RSS:  {details.get('mem_rss_mb', 0):.1f} MB",
            f"Memoria VMS:  {details.get('mem_vms_mb', 0):.1f} MB",
            f"Hilos:        {details.get('num_threads', '—')}",
            f"Hijos (PIDs): {details.get('children', [])}",
            f"Línea cmd:    {details.get('cmdline', '—')}",
        ]
        for line in lines:
            lbl = QLabel(line)
            lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(lbl)
        layout.addStretch()
        from PyQt6.QtWidgets import QDialogButtonBox
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(dlg.reject)
        layout.addWidget(bb)
        dlg.exec()

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar procesos", f"procesos_{datetime.now():%Y%m%d_%H%M}.csv",
            "CSV (*.csv)"
        )
        if not path:
            return
        try:
            csv_data = export_processes_csv()
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(csv_data)
            QMessageBox.information(self, "Exportar", f"Exportado correctamente:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo exportar:\n{e}")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _toggle_auto_refresh(self) -> None:
        self._auto_refresh_enabled = self.btn_auto_refresh.isChecked()
        if self._auto_refresh_enabled:
            self._timer.start(4000)
            self.btn_auto_refresh.setText("⏸ Pausar")
            self.refresh_processes()  # Actualizar inmediatamente al reanudar
        else:
            self._timer.stop()
            self.btn_auto_refresh.setText("▶ Reanudar")

    def _selected_pid(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 1)
        if not item:
            return None
        try:
            return int(item.data(Qt.ItemDataRole.DisplayRole))
        except (ValueError, TypeError):
            return None

    def _get_selected_name(self) -> str:
        row = self.table.currentRow()
        item = self.table.item(row, 2)
        return item.text() if item else "?"

    def _show_result(self, ok: bool, msg: str, title: str) -> None:
        if ok:
            QMessageBox.information(self, title, msg)
        else:
            QMessageBox.warning(self, f"Error — {title}", msg)

    def _cell_text(self, row: int, col: int) -> str:
        item = self.table.item(row, col)
        return item.text() if item else ""

    def _cell_float(self, row: int, col: int) -> float:
        item = self.table.item(row, col)
        if not item:
            return 0.0
        try:
            val = item.data(Qt.ItemDataRole.DisplayRole)
            return float(val) if val is not None else 0.0
        except (ValueError, TypeError):
            return 0.0
