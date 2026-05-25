"""
core/services/system_service.py
Capa de servicios: lógica de negocio para métricas del sistema.
v2: CPU por núcleo, swap, I/O de disco y red, interfaces de red.
"""

import time
from datetime import datetime
from typing import Optional

from core.data.system_repository import (
    fetch_architecture,
    fetch_boot_time,
    fetch_connections,
    fetch_cpu_count_logical,
    fetch_cpu_count_physical,
    fetch_cpu_freq,
    fetch_cpu_freq_per_core,
    fetch_cpu_name,
    fetch_cpu_percent,
    fetch_cpu_percent_per_core,
    fetch_cpu_times,
    fetch_disk,
    fetch_disk_io,
    fetch_disk_mount_choices,
    fetch_disks,
    fetch_hostname,
    fetch_memory,
    fetch_memory_details,
    fetch_network_interfaces,
    fetch_network_io,
    fetch_network_io_per_interface,
    fetch_os_info,
    fetch_process_count,
    fetch_ram_total_gb,
)


# ---------------------------------------------------------------------------
# CACHÉ para evitar llamadas duplicadas a psutil (TTL: 0.5s)
# ---------------------------------------------------------------------------
_CACHE: dict = {}
_CACHE_TTL = 0.5  # segundos


def _get_cached(key: str, fetch_fn, *args):
    """Obtener valor con caché simple basado en tiempo."""
    now = time.time()
    if key in _CACHE:
        value, timestamp = _CACHE[key]
        if now - timestamp < _CACHE_TTL:
            return value
    value = fetch_fn(*args)
    _CACHE[key] = (value, now)
    return value


# ---------------------------------------------------------------------------
# CPU
# ---------------------------------------------------------------------------

def get_cpu_percent() -> float:
    return _get_cached("cpu_percent", fetch_cpu_percent)


def get_cpu_percent_per_core() -> list[float]:
    return _get_cached("cpu_percent_per_core", fetch_cpu_percent_per_core)


def get_cpu_freq() -> Optional[tuple[float, float, float]]:
    return _get_cached("cpu_freq", fetch_cpu_freq)


def get_cpu_freq_per_core() -> list:
    return _get_cached("cpu_freq_per_core", fetch_cpu_freq_per_core)


def get_cpu_count_physical() -> int:
    return fetch_cpu_count_physical()


def get_cpu_count_logical() -> int:
    return fetch_cpu_count_logical()


def get_cpu_name() -> str:
    return fetch_cpu_name()


def get_cpu_times() -> dict:
    return _get_cached("cpu_times", fetch_cpu_times)


# ---------------------------------------------------------------------------
# Memoria
# ---------------------------------------------------------------------------

def get_memory_info() -> tuple[float, float, float]:
    return _get_cached("memory_info", fetch_memory)


def get_memory_details() -> dict:
    return _get_cached("memory_details", fetch_memory_details)


def get_ram_total_gb() -> float:
    return fetch_ram_total_gb()


# ---------------------------------------------------------------------------
# Disco
# ---------------------------------------------------------------------------

def get_disk_info(path: Optional[str] = None) -> tuple[float, float, float]:
    # No cachear disk_info porque depende del parámetro path
    return fetch_disk(path)


def get_disk_io() -> dict:
    return _get_cached("disk_io", fetch_disk_io)


def get_disk_mount_choices() -> list[str]:
    return fetch_disk_mount_choices()


def get_disks() -> list[dict]:
    return _get_cached("disks", fetch_disks)


# ---------------------------------------------------------------------------
# Red
# ---------------------------------------------------------------------------

def get_network_io() -> tuple[int, int]:
    return _get_cached("network_io", fetch_network_io)


def get_network_io_per_interface() -> dict:
    return _get_cached("network_io_per_interface", fetch_network_io_per_interface)


def get_network_interfaces() -> list[str]:
    return fetch_network_interfaces()


def get_connections(kind: str = "inet") -> list[dict]:
    return fetch_connections(kind)


def compute_network_rates(
    prev_io: tuple[int, int],
    prev_time: float,
    wifi_max_mbps: float = 100.0,
) -> tuple[float, float, float, float]:
    sent, recv = fetch_network_io()
    now = time.perf_counter()
    if prev_time is not None and now > prev_time:
        elapsed    = now - prev_time
        sent_rate  = (sent - prev_io[0]) / elapsed
        recv_rate  = (recv - prev_io[1]) / elapsed
        total_mbps = (sent_rate + recv_rate) / (1024 * 1024) * 8
        max_mbps   = wifi_max_mbps or 100.0
        wifi_pct   = min(100.0, (total_mbps / max_mbps) * 100.0)
    else:
        sent_rate = recv_rate = total_mbps = wifi_pct = 0.0
    return sent_rate, recv_rate, total_mbps, wifi_pct


# ---------------------------------------------------------------------------
# Sistema / hardware
# ---------------------------------------------------------------------------

def get_hostname() -> str:
    return fetch_hostname()


def get_os_info() -> str:
    return fetch_os_info()


def get_architecture() -> str:
    return fetch_architecture()


def get_boot_time() -> Optional[datetime]:
    return fetch_boot_time()


def get_uptime_seconds() -> float:
    boot = fetch_boot_time()
    if not boot:
        return 0.0
    try:
        return (datetime.now() - boot).total_seconds()
    except Exception:
        return 0.0


def get_uptime_str() -> str:
    s = get_uptime_seconds()
    if s <= 0:
        return "—"
    d = int(s // 86400)
    h = int((s % 86400) // 3600)
    m = int((s % 3600) // 60)
    return f"{d}d {h:02d}:{m:02d}" if d > 0 else f"{h:02d}:{m:02d}"


def get_process_count() -> int:
    return fetch_process_count()


def get_system_health_score(
    cpu_pct: float,
    mem_pct: float,
    disk_pct: float,
) -> tuple[float, str]:
    """
    Calcula un puntaje de salud del sistema de 0-100.
    Devuelve (score, descripción).
    """
    # Penaliza por uso alto; ponderaciones: CPU 40%, Mem 40%, Disco 20%
    cpu_score  = max(0.0, 100.0 - max(0.0, cpu_pct  - 30.0) * 1.5)
    mem_score  = max(0.0, 100.0 - max(0.0, mem_pct  - 40.0) * 1.5)
    disk_score = max(0.0, 100.0 - max(0.0, disk_pct - 60.0) * 2.0)

    score = cpu_score * 0.4 + mem_score * 0.4 + disk_score * 0.2
    score = max(0.0, min(100.0, score))

    if score >= 85:
        desc = "Excelente"
    elif score >= 70:
        desc = "Bueno"
    elif score >= 50:
        desc = "Regular"
    elif score >= 30:
        desc = "Elevado"
    else:
        desc = "Crítico"

    return score, desc
