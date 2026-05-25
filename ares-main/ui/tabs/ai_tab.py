"""
ui/tabs/ai_tab.py
Capa de presentación: pestaña del Asistente Ares AI.

Chat interactivo con Claude conectado a las métricas del sistema en tiempo real.
Consume: core.services.ai_service, core.services.system_service, etc.
"""

from __future__ import annotations

import threading
from datetime import datetime

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QFont, QTextCursor
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.services import ai_service
from core.services.alerts_service import get_active_count
from core.services.gpu_service import get_gpu_info
from core.services.process_service import get_top_processes
from core.services.system_service import (
    get_cpu_percent,
    get_cpu_percent_per_core,
    get_disk_info,
    get_memory_details,
    get_network_io,
    get_uptime_str,
)


# ---------------------------------------------------------------------------
# Worker de streaming
# ---------------------------------------------------------------------------

class StreamWorker(QObject):
    chunk_received = pyqtSignal(str)
    finished       = pyqtSignal()
    error          = pyqtSignal(str)

    def __init__(
        self,
        user_message: str,
        history: list[dict],
        context: str,
    ):
        super().__init__()
        self._user_message = user_message
        self._history      = history
        self._context      = context
        self._cancelled    = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            for chunk in ai_service.ask_streaming(
                self._user_message, self._history, self._context
            ):
                if self._cancelled:
                    break
                self.chunk_received.emit(chunk)
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))


# ---------------------------------------------------------------------------
# Burbuja de mensaje
# ---------------------------------------------------------------------------

class MessageBubble(QFrame):
    def __init__(self, role: str, content: str, parent=None):
        super().__init__(parent)
        self._role = role
        self.setObjectName(f"Bubble_{role}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        # Encabezado
        header = QHBoxLayout()
        icon = "🤖 Ares AI" if role == "assistant" else "👤 Tú"
        name_lbl = QLabel(icon)
        name_lbl.setObjectName("BubbleHeader")
        ts_lbl = QLabel(datetime.now().strftime("%H:%M"))
        ts_lbl.setObjectName("BubbleTimestamp")
        header.addWidget(name_lbl)
        header.addStretch()
        header.addWidget(ts_lbl)
        layout.addLayout(header)

        # Contenido
        self._content_lbl = QLabel(content)
        self._content_lbl.setObjectName("BubbleContent")
        self._content_lbl.setWordWrap(True)
        self._content_lbl.setTextFormat(Qt.TextFormat.RichText)
        self._content_lbl.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(self._content_lbl)

    def append_text(self, text: str) -> None:
        current = self._content_lbl.text()
        self._content_lbl.setText(current + text)

    def set_text(self, text: str) -> None:
        self._content_lbl.setText(text)


# ---------------------------------------------------------------------------
# Panel de métricas rápidas (sidebar derecho)
# ---------------------------------------------------------------------------

class MetricsSidebar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(200)
        self.setObjectName("MetricsSidebar")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(8)

        title = QLabel("📊 Estado actual")
        title.setObjectName("MetricsSidebarTitle")
        layout.addWidget(title)

        self._labels: dict[str, QLabel] = {}
        for key, label in [
            ("cpu",    "CPU Global"),
            ("mem",    "Memoria"),
            ("disk",   "Disco"),
            ("gpu",    "GPU"),
            ("uptime", "Activo"),
            ("alerts", "Alertas"),
        ]:
            row = QFrame()
            row.setObjectName("MetricRow")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(8, 4, 8, 4)
            k = QLabel(label)
            k.setObjectName("MetricKey")
            v = QLabel("—")
            v.setObjectName("MetricValue")
            rl.addWidget(k)
            rl.addStretch()
            rl.addWidget(v)
            layout.addWidget(row)
            self._labels[key] = v

        layout.addStretch()

        # Botón de análisis rápido
        self.btn_analyze = QPushButton("⚡ Analizar ahora")
        self.btn_analyze.setObjectName("AnalyzeButton")
        layout.addWidget(self.btn_analyze)

    def refresh(self) -> None:
        try:
            cpu = get_cpu_percent()
            mem = get_memory_details()
            disk_pct, _, _ = get_disk_info()
            gpu_pct, _ = get_gpu_info()
            alerts = get_active_count()

            def color(v: float) -> str:
                if v >= 90: return "#ef4444"
                if v >= 75: return "#fb923c"
                return "#22c55e"

            def clbl(v: float, text: str) -> str:
                return f'<span style="color:{color(v)}">{text}</span>'

            self._labels["cpu"].setText(clbl(cpu, f"{cpu:.0f}%"))
            self._labels["cpu"].setTextFormat(Qt.TextFormat.RichText)

            mem_pct = mem.get("percent", 0)
            self._labels["mem"].setText(clbl(mem_pct, f"{mem_pct:.0f}%"))
            self._labels["mem"].setTextFormat(Qt.TextFormat.RichText)

            self._labels["disk"].setText(clbl(disk_pct, f"{disk_pct:.0f}%"))
            self._labels["disk"].setTextFormat(Qt.TextFormat.RichText)

            if gpu_pct is not None:
                self._labels["gpu"].setText(clbl(gpu_pct, f"{gpu_pct:.0f}%"))
                self._labels["gpu"].setTextFormat(Qt.TextFormat.RichText)
            else:
                self._labels["gpu"].setText("N/A")

            self._labels["uptime"].setText(get_uptime_str())

            if alerts > 0:
                self._labels["alerts"].setText(f'<span style="color:#ef4444;font-weight:700">{alerts}</span>')
                self._labels["alerts"].setTextFormat(Qt.TextFormat.RichText)
            else:
                self._labels["alerts"].setText("Ninguna")

        except Exception:
            pass


# ---------------------------------------------------------------------------
# Pestaña principal del asistente
# ---------------------------------------------------------------------------

class AITab(QWidget):
    def __init__(self):
        super().__init__()
        self._conversation: list[dict] = []   # {role, content}
        self._current_worker: StreamWorker | None = None
        self._current_thread: QThread | None = None
        self._current_bubble: MessageBubble | None = None

        self._build_ui()

        # Actualizar sidebar cada 3 s
        from PyQt6.QtCore import QTimer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._metrics_sidebar.refresh)
        self._timer.start(3000)
        self._metrics_sidebar.refresh()

    def pause_updates(self, should_pause: bool) -> None:
        """Pausa/reanuda las actualizaciones automáticas de esta pestaña."""
        if should_pause:
            self._timer.stop()
        elif not self._timer.isActive():
            self._timer.start(3000)

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Panel chat (izquierda + centro) ────────────────────────────
        chat_panel = QWidget()
        chat_panel.setObjectName("ChatPanel")
        chat_layout = QVBoxLayout(chat_panel)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        # Header del chat
        header = QWidget()
        header.setObjectName("ChatHeader")
        header.setFixedHeight(56)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(20, 0, 20, 0)
        title = QLabel("🤖 Ares AI  ·  Asistente de rendimiento")
        title.setObjectName("ChatTitle")
        self._status_lbl = QLabel("● Listo")
        self._status_lbl.setObjectName("ChatStatus")
        hl.addWidget(title)
        hl.addStretch()
        hl.addWidget(self._status_lbl)
        chat_layout.addWidget(header)

        # Área de mensajes
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setObjectName("ChatScrollArea")

        self._messages_widget = QWidget()
        self._messages_widget.setObjectName("MessagesContainer")
        self._messages_layout = QVBoxLayout(self._messages_widget)
        self._messages_layout.setContentsMargins(16, 16, 16, 16)
        self._messages_layout.setSpacing(12)
        self._messages_layout.addStretch()

        self._scroll.setWidget(self._messages_widget)
        chat_layout.addWidget(self._scroll, stretch=1)

        # Sugerencias rápidas
        suggestions_bar = QWidget()
        suggestions_bar.setObjectName("SuggestionsBar")
        sb_layout = QHBoxLayout(suggestions_bar)
        sb_layout.setContentsMargins(16, 8, 16, 8)
        sb_layout.setSpacing(8)
        suggestions = [
            "¿Por qué está alta la CPU?",
            "Analiza el sistema",
            "¿Qué proceso consume más?",
            "¿Está la memoria bien?",
        ]
        for s in suggestions:
            btn = QPushButton(s)
            btn.setObjectName("SuggestionButton")
            btn.clicked.connect(lambda checked, text=s: self._send_message(text))
            sb_layout.addWidget(btn)
        sb_layout.addStretch()
        chat_layout.addWidget(suggestions_bar)

        # Input area
        input_area = QWidget()
        input_area.setObjectName("InputArea")
        input_area.setFixedHeight(80)
        il = QHBoxLayout(input_area)
        il.setContentsMargins(16, 12, 16, 12)
        il.setSpacing(10)

        self._input = QTextEdit()
        self._input.setObjectName("ChatInput")
        self._input.setFixedHeight(56)
        self._input.setPlaceholderText("Escribe tu pregunta sobre el sistema… (Ctrl+Enter para enviar)")
        self._input.installEventFilter(self)
        il.addWidget(self._input, stretch=1)

        self._send_btn = QPushButton("Enviar ↵")
        self._send_btn.setObjectName("SendButton")
        self._send_btn.setFixedSize(90, 40)
        self._send_btn.clicked.connect(self._on_send_clicked)
        il.addWidget(self._send_btn)
        chat_layout.addWidget(input_area)

        root.addWidget(chat_panel, stretch=1)

        # ── Sidebar de métricas ────────────────────────────────────────
        self._metrics_sidebar = MetricsSidebar()
        self._metrics_sidebar.btn_analyze.clicked.connect(self._quick_analysis)
        root.addWidget(self._metrics_sidebar)

        # Mensaje de bienvenida
        self._add_welcome()

    def _add_welcome(self) -> None:
        welcome = (
            "<b>¡Hola! Soy Ares AI</b> 👋<br><br>"
            "Estoy conectado a las métricas de tu sistema en tiempo real. "
            "Puedo ayudarte a:<br>"
            "• Diagnosticar alto consumo de CPU o memoria<br>"
            "• Identificar procesos problemáticos<br>"
            "• Optimizar el rendimiento del sistema<br>"
            "• Explicar qué significan las métricas<br><br>"
            "Configura tu API key desde <i>Aplicación → Configurar API key</i> si aún no lo has hecho. "
            "Luego escribe tu pregunta o usa los botones de sugerencia."
        )
        self._add_bubble("assistant", welcome)

    # ------------------------------------------------------------------
    # Envío y procesamiento de mensajes
    # ------------------------------------------------------------------

    def _on_send_clicked(self) -> None:
        text = self._input.toPlainText().strip()
        if text:
            self._send_message(text)
            self._input.clear()

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        from PyQt6.QtGui import QKeyEvent
        if obj == self._input and event.type() == QEvent.Type.KeyPress:
            ke = event
            if (ke.key() == Qt.Key.Key_Return
                    and ke.modifiers() == Qt.KeyboardModifier.ControlModifier):
                self._on_send_clicked()
                return True
        return super().eventFilter(obj, event)

    def _send_message(self, text: str) -> None:
        if not text:
            return

        # Cancelar stream anterior si existe
        if self._current_worker:
            self._current_worker.cancel()

        self._add_bubble("user", text)
        self._conversation.append({"role": "user", "content": text})
        self._set_status("● Pensando…", "#facc15")
        self._send_btn.setEnabled(False)

        # Construir contexto de métricas
        context = self._build_context()

        # Bubble de respuesta vacía
        bubble = self._add_bubble("assistant", "")
        self._current_bubble = bubble

        # Lanzar worker en hilo
        worker = StreamWorker(text, self._conversation[:-1], context)
        thread = QThread(self)
        worker.moveToThread(thread)

        worker.chunk_received.connect(lambda chunk: self._on_chunk(chunk, bubble))
        worker.finished.connect(lambda: self._on_finished(worker, thread))
        worker.error.connect(lambda err: self._on_error(err, bubble))
        thread.started.connect(worker.run)

        self._current_worker = worker
        self._current_thread = thread
        thread.start()

    def _on_chunk(self, chunk: str, bubble: MessageBubble) -> None:
        bubble.append_text(chunk)
        self._scroll_to_bottom()

    def _on_finished(self, worker: StreamWorker, thread: QThread) -> None:
        # Guardar respuesta completa en historial
        if self._current_bubble:
            final_text = self._current_bubble._content_lbl.text()
            self._conversation.append({"role": "assistant", "content": final_text})
        thread.quit()
        thread.wait()
        self._current_worker = None
        self._current_thread = None
        self._set_status("● Listo", "#22c55e")
        self._send_btn.setEnabled(True)

    def _on_error(self, error: str, bubble: MessageBubble) -> None:
        bubble.set_text(f"🔴 Error: {error}")
        self._set_status("● Error", "#ef4444")
        self._send_btn.setEnabled(True)

    # ------------------------------------------------------------------
    # Análisis rápido automático
    # ------------------------------------------------------------------

    def _quick_analysis(self) -> None:
        self._send_message("Analiza el estado actual del sistema y dame un diagnóstico breve.")

    # ------------------------------------------------------------------
    # UI helpers
    # ------------------------------------------------------------------

    def _add_bubble(self, role: str, content: str) -> MessageBubble:
        bubble = MessageBubble(role, content)
        # Insertar antes del stretch (último elemento)
        count = self._messages_layout.count()
        self._messages_layout.insertWidget(count - 1, bubble)
        self._scroll_to_bottom()
        return bubble

    def _scroll_to_bottom(self) -> None:
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(50, lambda: self._scroll.verticalScrollBar().setValue(
            self._scroll.verticalScrollBar().maximum()
        ))

    def _set_status(self, text: str, color: str) -> None:
        self._status_lbl.setText(text)
        self._status_lbl.setStyleSheet(f"color: {color}; font-weight: 600;")

    def _build_context(self) -> dict:
        try:
            cpu = get_cpu_percent()
            cores = get_cpu_percent_per_core()
            mem = get_memory_details()
            disk_pct, disk_used, disk_total = get_disk_info()
            gpu_pct, gpu_name = get_gpu_info()
            sent, recv = get_network_io()
            top_procs = get_top_processes(5)
            uptime = get_uptime_str()
            alerts = get_active_count()

            metrics = {
                "cpu": cpu,
                "cpu_cores": cores,
                "memory": mem,
                "disk": {
                    "percent": disk_pct,
                    "used_gb": disk_used,
                    "total_gb": disk_total,
                    "path": "sistema",
                },
                "gpu": {"pct": gpu_pct, "name": gpu_name},
                "network": {"sent_kbs": sent / 1024, "recv_kbs": recv / 1024},
                "processes_top": top_procs,
                "uptime": uptime,
                "active_alerts": alerts,
            }
            return ai_service.build_system_context(metrics)
        except Exception:
            return ""
