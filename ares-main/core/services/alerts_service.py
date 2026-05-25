"""
core/services/alerts_service.py
Capa de servicios: monitoreo de umbrales y generación de alertas.

Compara métricas actuales contra umbrales configurados y emite alertas.
La UI solo llama a esta capa, nunca directamente al repositorio.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.data.alerts_repository import (
    Alert,
    AlertLevel,
    add_alert,
    count_active,
    dismiss_alert,
    dismiss_all,
    clear_all,
    fetch_alerts,
)


# ---------------------------------------------------------------------------
# Configuración de umbrales (puede ser modificada desde la UI)
# ---------------------------------------------------------------------------

@dataclass
class AlertThresholds:
    cpu_warning:     float = 75.0   # %
    cpu_critical:    float = 90.0   # %
    memory_warning:  float = 80.0   # %
    memory_critical: float = 92.0   # %
    disk_warning:    float = 85.0   # %
    disk_critical:   float = 95.0   # %
    gpu_warning:     float = 80.0   # %
    gpu_critical:    float = 95.0   # %


_thresholds = AlertThresholds()

# Control de deduplicación: evita enviar la misma alerta varias veces
# key = (category, level) → timestamp del último envío
_last_alert_key: dict[str, float] = {}
_DEDUP_SECONDS = 60.0   # espera mínima entre alertas del mismo tipo


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def get_thresholds() -> AlertThresholds:
    return _thresholds


def update_thresholds(**kwargs) -> None:
    """Actualiza uno o más umbrales. Kwargs: cpu_warning=75, etc."""
    for key, value in kwargs.items():
        if hasattr(_thresholds, key):
            setattr(_thresholds, key, float(value))


def check_cpu(cpu_pct: float) -> Alert | None:
    return _check_threshold("cpu", cpu_pct, "CPU", "% de uso de CPU")


def check_memory(mem_pct: float) -> Alert | None:
    return _check_threshold("memory", mem_pct, "Memoria", "% de uso de memoria RAM")


def check_disk(disk_pct: float, mountpoint: str = "/") -> Alert | None:
    return _check_threshold(
        f"disk:{mountpoint}", disk_pct,
        f"Disco ({mountpoint})", f"% de uso del disco {mountpoint}"
    )


def check_gpu(gpu_pct: float | None) -> Alert | None:
    if gpu_pct is None:
        return None
    return _check_threshold("gpu", gpu_pct, "GPU", "% de uso de GPU")


def check_all(
    cpu_pct: float,
    mem_pct: float,
    disk_pct: float,
    gpu_pct: float | None = None,
    disk_mountpoint: str = "/",
) -> list[Alert]:
    """Comprueba todos los recursos y devuelve las alertas nuevas."""
    new_alerts: list[Alert] = []
    for result in [
        check_cpu(cpu_pct),
        check_memory(mem_pct),
        check_disk(disk_pct, disk_mountpoint),
        check_gpu(gpu_pct),
    ]:
        if result is not None:
            new_alerts.append(result)
    return new_alerts


def add_process_alert(title: str, message: str, level: AlertLevel = AlertLevel.INFO) -> Alert:
    """Añade una alerta relacionada con un proceso (p.ej., proceso finalizado)."""
    return add_alert(level, "process", title, message)


def get_alerts(*, include_dismissed: bool = False) -> list[Alert]:
    return fetch_alerts(include_dismissed=include_dismissed)


def get_active_count() -> int:
    return count_active()


def get_critical_count() -> int:
    return count_active(AlertLevel.CRITICAL)


def dismiss(alert: Alert) -> None:
    dismiss_alert(alert)


def dismiss_all_alerts() -> None:
    dismiss_all()


def clear_alerts() -> None:
    clear_all()


# ---------------------------------------------------------------------------
# Lógica interna de umbrales
# ---------------------------------------------------------------------------

def _check_threshold(
    category: str,
    value: float,
    resource_name: str,
    value_label: str,
) -> Alert | None:
    import time

    t = _thresholds
    cat_base = category.split(":")[0]

    warn_limit = getattr(t, f"{cat_base}_warning",  75.0)
    crit_limit = getattr(t, f"{cat_base}_critical", 90.0)

    if value >= crit_limit:
        level = AlertLevel.CRITICAL
        title = f"🔴 {resource_name} crítico"
    elif value >= warn_limit:
        level = AlertLevel.WARNING
        title = f"🟡 {resource_name} elevado"
    else:
        # Valor normal: limpiar deduplicación para que pueda alertar de nuevo
        _last_alert_key.pop(f"{category}:{AlertLevel.WARNING}", None)
        _last_alert_key.pop(f"{category}:{AlertLevel.CRITICAL}", None)
        return None

    dedup_key = f"{category}:{level}"
    now = time.monotonic()
    last = _last_alert_key.get(dedup_key, 0.0)
    if now - last < _DEDUP_SECONDS:
        return None  # ya se emitió esta alerta hace poco

    _last_alert_key[dedup_key] = now
    msg = f"{value_label}: {value:.1f}% (umbral {level.value}: {crit_limit if level == AlertLevel.CRITICAL else warn_limit:.0f}%)"
    return add_alert(level, cat_base, title, msg)
