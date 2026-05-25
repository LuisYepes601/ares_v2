"""
core/data/alerts_repository.py
Capa de datos: repositorio en memoria para alertas del sistema.

Responsabilidad única: almacenar, recuperar y limpiar alertas generadas
por umbrales de CPU, memoria, disco y red.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AlertLevel(str, Enum):
    INFO    = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Alert:
    level:     AlertLevel
    category:  str          # "cpu" | "memory" | "disk" | "network" | "process" | "gpu"
    title:     str
    message:   str
    timestamp: datetime = field(default_factory=datetime.now)
    dismissed: bool     = False

    def age_seconds(self) -> float:
        return (datetime.now() - self.timestamp).total_seconds()


# Máximo de alertas almacenadas en memoria
_MAX_ALERTS = 200

_alert_store: deque[Alert] = deque(maxlen=_MAX_ALERTS)


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def add_alert(
    level: AlertLevel,
    category: str,
    title: str,
    message: str,
) -> Alert:
    """Añade una alerta nueva al repositorio."""
    alert = Alert(level=level, category=category, title=title, message=message)
    _alert_store.appendleft(alert)
    return alert


def fetch_alerts(
    *,
    include_dismissed: bool = False,
    max_count: int = 100,
) -> list[Alert]:
    """Devuelve alertas del repositorio (más recientes primero)."""
    result = [
        a for a in _alert_store
        if include_dismissed or not a.dismissed
    ]
    return result[:max_count]


def dismiss_alert(alert: Alert) -> None:
    """Marca una alerta como descartada."""
    alert.dismissed = True


def dismiss_all() -> None:
    """Descarta todas las alertas pendientes."""
    for a in _alert_store:
        a.dismissed = True


def clear_all() -> None:
    """Elimina todas las alertas del repositorio."""
    _alert_store.clear()


def count_active(level: AlertLevel | None = None) -> int:
    """Cuenta alertas activas (no descartadas), opcionalmente por nivel."""
    return sum(
        1 for a in _alert_store
        if not a.dismissed and (level is None or a.level == level)
    )
