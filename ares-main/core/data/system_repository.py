"""
core/data/system_repository.py
Capa de datos: acceso directo a psutil y platform para métricas del sistema.

Responsabilidad única: leer datos crudos de CPU, memoria, disco y red.
v2 añade: CPU por núcleo, swap, interfaces de red individuales.
"""

import os
import platform
import socket
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import psutil


# ---------------------------------------------------------------------------
# CPU
# ---------------------------------------------------------------------------

def fetch_cpu_percent() -> float:
    return psutil.cpu_percent(interval=None)


def fetch_cpu_percent_per_core() -> list[float]:
    """Porcentaje de uso por núcleo lógico."""
    try:
        return psutil.cpu_percent(interval=None, percpu=True) or []
    except Exception:
        return []


def fetch_cpu_freq() -> Optional[tuple[float, float, float]]:
    try:
        f = psutil.cpu_freq()
        if f:
            return (f.current or 0.0, f.min or 0.0, f.max or 0.0)
    except Exception:
        pass
    return None


def fetch_cpu_freq_per_core() -> list[Optional[tuple[float, float, float]]]:
    """Frecuencia por núcleo (si el SO lo reporta)."""
    try:
        freqs = psutil.cpu_freq(percpu=True)
        if freqs:
            return [(f.current, f.min, f.max) for f in freqs]
    except Exception:
        pass
    return []


def fetch_cpu_count_physical() -> int:
    return psutil.cpu_count(logical=False) or 0


def fetch_cpu_count_logical() -> int:
    return psutil.cpu_count(logical=True) or 0


def fetch_cpu_name() -> str:
    try:
        return platform.processor() or "—"
    except Exception:
        return "—"


def fetch_cpu_times() -> dict:
    """Tiempos de CPU (user, system, idle, etc.)"""
    try:
        t = psutil.cpu_times_percent(interval=None)
        return {
            "user":   getattr(t, "user", 0.0),
            "system": getattr(t, "system", 0.0),
            "idle":   getattr(t, "idle", 0.0),
            "iowait": getattr(t, "iowait", 0.0),
        }
    except Exception:
        return {"user": 0.0, "system": 0.0, "idle": 0.0, "iowait": 0.0}


# ---------------------------------------------------------------------------
# Memoria
# ---------------------------------------------------------------------------

def fetch_memory() -> tuple[float, float, float]:
    """(porcentaje, usado GB, total GB)."""
    v = psutil.virtual_memory()
    return v.percent, v.used / (1024 ** 3), v.total / (1024 ** 3)


def fetch_memory_details() -> dict:
    """Detalles completos: total, disponible, usado, swap."""
    v = psutil.virtual_memory()
    result = {
        "total_gb":     v.total / (1024 ** 3),
        "available_gb": v.available / (1024 ** 3),
        "used_gb":      v.used / (1024 ** 3),
        "percent":      v.percent,
        "cached_gb":    getattr(v, "cached", 0) / (1024 ** 3),
        "buffers_gb":   getattr(v, "buffers", 0) / (1024 ** 3),
    }
    try:
        sw = psutil.swap_memory()
        result["swap_total_gb"]  = sw.total / (1024 ** 3)
        result["swap_used_gb"]   = sw.used  / (1024 ** 3)
        result["swap_percent"]   = sw.percent
    except Exception:
        result["swap_total_gb"] = result["swap_used_gb"] = result["swap_percent"] = 0.0
    return result


def fetch_ram_total_gb() -> float:
    try:
        return psutil.virtual_memory().total / (1024 ** 3)
    except Exception:
        return 0.0


# ---------------------------------------------------------------------------
# Disco
# ---------------------------------------------------------------------------

def fetch_disk(path: Optional[str] = None) -> tuple[float, float, float]:
    if path is None:
        path = "C:\\" if os.name == "nt" else "/"
    if os.name == "nt":
        drive, _ = os.path.splitdrive(path)
        path = f"{drive.upper()}\\" if drive else "C:\\"
    d = psutil.disk_usage(path)
    return d.percent, d.used / (1024 ** 3), d.total / (1024 ** 3)


def fetch_disk_io() -> dict:
    """Estadísticas de I/O de disco: lecturas y escrituras."""
    try:
        io = psutil.disk_io_counters()
        if io:
            return {
                "read_bytes":  io.read_bytes,
                "write_bytes": io.write_bytes,
                "read_count":  io.read_count,
                "write_count": io.write_count,
            }
    except Exception:
        pass
    return {"read_bytes": 0, "write_bytes": 0, "read_count": 0, "write_count": 0}


def fetch_disk_mount_choices() -> list[str]:
    if os.name == "nt":
        drives: list[str] = []
        try:
            for part in psutil.disk_partitions(all=False):
                m = part.mountpoint
                if m and len(m) >= 2 and m[1] == ":":
                    drives.append(f"{m[0].upper()}:\\")
        except Exception:
            pass
        return sorted(set(drives)) or ["C:\\"]

    if sys.platform == "darwin":
        paths = ["/"]
        try:
            vol = Path("/Volumes")
            if vol.is_dir():
                for child in sorted(vol.iterdir()):
                    if not child.is_dir():
                        continue
                    try:
                        psutil.disk_usage(str(child))
                        paths.append(str(child))
                    except (PermissionError, OSError):
                        continue
        except OSError:
            pass
        return paths

    return ["/"]


def fetch_disks() -> list[dict]:
    result = []
    try:
        for part in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(part.mountpoint)
                result.append({
                    "mountpoint": part.mountpoint,
                    "fstype":     part.fstype or "",
                    "total_gb":   usage.total / (1024 ** 3),
                    "used_gb":    usage.used  / (1024 ** 3),
                    "free_gb":    usage.free  / (1024 ** 3),
                    "percent":    usage.percent,
                })
            except (PermissionError, OSError):
                continue
    except Exception:
        pass
    return result


# ---------------------------------------------------------------------------
# Red
# ---------------------------------------------------------------------------

def fetch_network_io() -> tuple[int, int]:
    """(bytes enviados, bytes recibidos) totales desde el arranque."""
    try:
        io = psutil.net_io_counters()
        return io.bytes_sent, io.bytes_recv
    except Exception:
        return 0, 0


def fetch_network_io_per_interface() -> dict[str, dict]:
    """I/O por interfaz de red."""
    result: dict[str, dict] = {}
    try:
        for iface, counters in (psutil.net_io_counters(pernic=True) or {}).items():
            result[iface] = {
                "bytes_sent": counters.bytes_sent,
                "bytes_recv": counters.bytes_recv,
                "packets_sent": counters.packets_sent,
                "packets_recv": counters.packets_recv,
                "errin":  counters.errin,
                "errout": counters.errout,
            }
    except Exception:
        pass
    return result


def fetch_connections(kind: str = "inet") -> list[dict]:
    result = []
    try:
        for c in psutil.net_connections(kind=kind):
            laddr = f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else "—"
            raddr = f"{c.raddr.ip}:{c.raddr.port}" if c.raddr else "—"
            result.append({
                "laddr":  laddr,
                "raddr":  raddr,
                "status": c.status or "—",
                "pid":    c.pid or "—",
                "type":   "IPv6" if ":" in (c.laddr.ip if c.laddr else "") else "IPv4",
            })
    except (psutil.AccessDenied, PermissionError):
        pass
    return result


def fetch_network_interfaces() -> list[str]:
    """Lista de interfaces de red disponibles."""
    try:
        return list(psutil.net_io_counters(pernic=True).keys())
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Sistema / hardware
# ---------------------------------------------------------------------------

def fetch_hostname() -> str:
    try:
        return platform.node() or socket.gethostname() or "—"
    except Exception:
        return "—"


def fetch_os_info() -> str:
    try:
        return f"{platform.system()} {platform.release()} ({platform.version()})"
    except Exception:
        return "—"


def fetch_architecture() -> str:
    return platform.machine() or "—"


def fetch_boot_time() -> Optional[datetime]:
    try:
        return datetime.fromtimestamp(psutil.boot_time())
    except Exception:
        return None


def fetch_process_count() -> int:
    """Número total de procesos en ejecución."""
    try:
        return len(psutil.pids())
    except Exception:
        return 0
