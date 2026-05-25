"""
core/data/gpu_repository.py
Capa de datos: detección y lectura de métricas de GPU.

Responsabilidad única: obtener nombre y porcentaje de uso de GPU
desde fuentes nativas del SO (nvidia-smi, typeperf, system_profiler).
"""

import os
import platform
import subprocess
from typing import Optional


# ---------------------------------------------------------------------------
# Helpers de subprocesos
# ---------------------------------------------------------------------------

def _run(cmd: list[str], timeout: float = 2.0) -> Optional[subprocess.CompletedProcess]:
    try:
        kwargs: dict = {"capture_output": True, "text": True, "timeout": timeout}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        return subprocess.run(cmd, **kwargs)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return None


# ---------------------------------------------------------------------------
# Backends de detección
# ---------------------------------------------------------------------------

def _nvidia_smi() -> Optional[tuple[float, str]]:
    """Uso (%) y nombre mediante nvidia-smi. Funciona en cualquier SO."""
    out = _run(
        ["nvidia-smi", "--query-gpu=utilization.gpu,name", "--format=csv,noheader,nounits"]
    )
    if not out or out.returncode != 0 or not out.stdout.strip():
        return None
    parts = [p.strip() for p in out.stdout.strip().split("\n")[0].split(",")]
    try:
        pct  = float(parts[0] or 0)
        name = parts[1] if len(parts) >= 2 else "GPU NVIDIA"
        return min(100.0, max(0.0, pct)), name or "GPU NVIDIA"
    except (ValueError, IndexError):
        return None


def _wmic_gpu_name() -> str:
    """Nombre del adaptador gráfico en Windows vía WMIC."""
    out = _run(["wmic", "path", "win32_videocontroller", "get", "name"])
    if not out or out.returncode != 0 or not out.stdout:
        return "GPU"
    for line in out.stdout.splitlines():
        line = line.strip()
        if line and line.lower() != "name":
            return line
    return "GPU"


def _windows_typeperf() -> Optional[tuple[Optional[float], str]]:
    """
    Uso de GPU en Windows mediante contadores de rendimiento (typeperf).
    Devuelve (porcentaje | None, nombre).
    """
    if platform.system().lower() != "windows":
        return None

    out = _run(
        ["typeperf", r"\GPU Engine(*)\Utilization Percentage", "-sc", "1"],
        timeout=3.5,
    )
    name = _wmic_gpu_name()

    if not out or out.returncode != 0 or not out.stdout:
        return None, name

    lines = [ln for ln in out.stdout.splitlines() if ln.strip()]
    data_line = lines[-1] if len(lines) >= 2 else ""
    try:
        parts  = [p.strip().strip('"') for p in data_line.split(",")]
        values = []
        for p in parts[1:]:
            try:
                values.append(float(p))
            except ValueError:
                continue
        if not values:
            return None, name
        pct = min(100.0, max(0.0, max(values)))
        return pct, name
    except Exception:
        return None, name


def _macos_gpu_name() -> str:
    """Nombre del adaptador gráfico en macOS vía system_profiler."""
    out = _run(["system_profiler", "SPDisplaysDataType"], timeout=10.0)
    if not out or out.returncode != 0 or not out.stdout:
        return "GPU"
    for line in out.stdout.splitlines():
        s = line.strip()
        if "chipset model:" in s.lower() or "modelo de chip:" in s.lower():
            parts = s.split(":", 1)
            if len(parts) >= 2 and parts[1].strip():
                return parts[1].strip()
    return "GPU"


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def fetch_gpu_info() -> tuple[Optional[float], str]:
    """
    Devuelve (porcentaje_uso | None, nombre_gpu).

    Orden de preferencia:
      1. NVIDIA nvidia-smi (cualquier SO)
      2. Windows: typeperf + WMIC
      3. macOS: system_profiler (nombre; uso no disponible de forma fiable)
      4. Fallback genérico
    """
    # 1. NVIDIA
    nvidia = _nvidia_smi()
    if nvidia is not None:
        return nvidia

    # 2. Windows genérico
    if platform.system().lower() == "windows":
        result = _windows_typeperf()
        if result is not None:
            return result
        return None, _wmic_gpu_name()

    # 3. macOS
    if platform.system().lower() == "darwin":
        return None, _macos_gpu_name()

    # 4. Fallback
    return None, "GPU no disponible"
