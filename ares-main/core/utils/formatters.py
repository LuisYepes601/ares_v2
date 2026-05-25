"""
core/utils/formatters.py
Capa de utilidades: funciones de formateo, conversión y exportación.
v2: añade helpers para salud del sistema, bytes/sec formateados y CSV.
"""

from datetime import datetime


# ---------------------------------------------------------------------------
# Bytes / red
# ---------------------------------------------------------------------------

def bytes_to_mb(b: int) -> str:
    return f"{b / (1024 * 1024):.1f} MB"


def bytes_to_gb(b: int) -> str:
    return f"{b / (1024 ** 3):.2f} GB"


def bytes_per_sec_to_kb(bps: float) -> str:
    return f"{bps / 1024:.1f} KB/s"


def bytes_per_sec_human(bps: float) -> str:
    """Convierte bytes/s a la unidad más apropiada (KB/s, MB/s, GB/s)."""
    if bps < 1024:
        return f"{bps:.0f} B/s"
    if bps < 1024 ** 2:
        return f"{bps / 1024:.1f} KB/s"
    if bps < 1024 ** 3:
        return f"{bps / (1024 ** 2):.1f} MB/s"
    return f"{bps / (1024 ** 3):.1f} GB/s"


# ---------------------------------------------------------------------------
# Frecuencia de CPU
# ---------------------------------------------------------------------------

def mhz_to_ghz_str(mhz: float) -> str:
    return f"{mhz / 1000:.2f} GHz"


def cpu_freq_str(freq: tuple[float, float, float] | None) -> str:
    if freq and freq[0]:
        return mhz_to_ghz_str(freq[0])
    return "—"


# ---------------------------------------------------------------------------
# Salud del sistema
# ---------------------------------------------------------------------------

def health_color(score: float) -> str:
    """Devuelve un color CSS según el puntaje de salud."""
    if score >= 85:
        return "#22c55e"   # verde
    if score >= 70:
        return "#86efac"   # verde claro
    if score >= 50:
        return "#facc15"   # amarillo
    if score >= 30:
        return "#fb923c"   # naranja
    return "#ef4444"       # rojo


def pct_to_status_color(pct: float) -> str:
    """Color CSS según porcentaje de uso."""
    if pct >= 90:
        return "#ef4444"
    if pct >= 75:
        return "#fb923c"
    if pct >= 50:
        return "#facc15"
    return "#22c55e"


# ---------------------------------------------------------------------------
# Tiempo
# ---------------------------------------------------------------------------

def seconds_to_human(s: float) -> str:
    """Convierte segundos a formato legible."""
    if s < 60:
        return f"{s:.0f}s"
    if s < 3600:
        return f"{s / 60:.1f}min"
    if s < 86400:
        return f"{s / 3600:.1f}h"
    return f"{s / 86400:.1f}d"


def timestamp_str(dt: datetime | None) -> str:
    if dt is None:
        return "—"
    return dt.strftime("%d/%m/%Y %H:%M:%S")


# ---------------------------------------------------------------------------
# Estados de procesos
# ---------------------------------------------------------------------------

_PROCESS_STATUS: dict[str, str] = {
    "running":      "En ejecución",
    "sleeping":     "En reposo",
    "disk-sleep":   "Reposo en disco",
    "stopped":      "Detenido",
    "tracing-stop": "Detenido (trazas)",
    "dead":         "Terminado",
    "zombie":       "Zombi",
    "idle":         "Inactivo",
    "locked":       "Bloqueado",
    "waiting":      "En espera",
    "suspended":    "Suspendido",
}

PROCESS_FILTER_KEYS = ("running", "sleeping", "disk-sleep", "stopped", "zombie")


def process_status_label(raw: str) -> str:
    return _PROCESS_STATUS.get((raw or "").lower(), raw) if raw else "—"


def process_status_color(raw: str) -> str:
    """Color según estado del proceso."""
    colors = {
        "running":   "#22c55e",
        "sleeping":  "#60a5fa",
        "zombie":    "#ef4444",
        "stopped":   "#f59e0b",
        "dead":      "#94a3b8",
    }
    return colors.get((raw or "").lower(), "#94a3b8")


# ---------------------------------------------------------------------------
# Prioridades de procesos
# ---------------------------------------------------------------------------

def nice_to_label(nice: int) -> str:
    """Convierte valor nice a etiqueta legible."""
    if nice <= -10:
        return "Alto"
    if nice < 0:
        return "Sobre normal"
    if nice == 0:
        return "Normal"
    if nice <= 10:
        return "Bajo"
    return "Muy Bajo"


# ---------------------------------------------------------------------------
# Estados de conexiones de red
# ---------------------------------------------------------------------------

_CONNECTION_STATUS: dict[str, str] = {
    "ESTABLISHED":  "Establecida",
    "SYN_SENT":     "SYN enviado",
    "SYN_RECV":     "SYN recibido",
    "FIN_WAIT1":    "FIN espera 1",
    "FIN_WAIT2":    "FIN espera 2",
    "TIME_WAIT":    "Espera tiempo",
    "CLOSE":        "Cerrada",
    "CLOSE_WAIT":   "Cierre pendiente",
    "LAST_ACK":     "Último ACK",
    "LISTEN":       "Escuchando",
    "LISTENING":    "Escuchando",
    "CLOSING":      "Cerrando",
    "NONE":         "Ninguna",
}


def connection_status_label(status: str) -> str:
    if not status or status in ("-", "—"):
        return status or "—"
    return _CONNECTION_STATUS.get(status.strip().upper(), status)


# ---------------------------------------------------------------------------
# Estados de servicios de Windows
# ---------------------------------------------------------------------------

_SERVICE_STATUS: dict[str, str] = {
    "Running":         "En ejecución",
    "Stopped":         "Detenido",
    "Paused":          "En pausa",
    "StartPending":    "Iniciando",
    "StopPending":     "Deteniendo",
    "ContinuePending": "Reanudando",
    "PausePending":    "Pausando",
}


def service_status_label(status: str) -> str:
    s = (status or "").strip()
    return _SERVICE_STATUS.get(s, s)


def service_status_color(status: str) -> str:
    colors = {
        "Running": "#22c55e",
        "Stopped": "#ef4444",
        "Paused":  "#f59e0b",
    }
    return colors.get((status or "").strip(), "#94a3b8")
