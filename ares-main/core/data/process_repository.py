"""
core/data/process_repository.py
Capa de datos: acceso directo a psutil para procesos del sistema.

Responsabilidad única: leer datos crudos de procesos desde el SO.
No contiene lógica de negocio ni formateo.
"""

import os
import subprocess
import sys
from typing import Optional

import psutil


# Mapa de prioridades (nice → etiqueta)
PRIORITY_MAP: dict[int, str] = {
    -20: "Tiempo Real",
    -10: "Alto",
      0: "Normal",
     10: "Bajo",
     19: "Muy Bajo",
}

NICE_PRESETS: dict[str, int] = {
    "Tiempo Real": -20,
    "Alto":        -10,
    "Normal":        0,
    "Bajo":         10,
    "Muy Bajo":     19,
}


# ---------------------------------------------------------------------------
# Lectura de procesos
# ---------------------------------------------------------------------------

def fetch_processes() -> list[dict]:
    """
    Devuelve la lista cruda de procesos con todos los campos disponibles.
    Cada entrada: pid, name, cpu, memory, status, exe_path, nice, num_threads.
    OPTIMIZACIÓN: Evita llamadas bloqueantes a cpu_percent() con interval.
    """
    result: list[dict] = []

    for proc in psutil.process_iter(
        ["pid", "name", "cpu_percent", "memory_percent", "status", "nice", "num_threads"]
    ):
        try:
            info = proc.info

            pid    = info.get("pid")
            name   = (info.get("name") or "")[:80]
            cpu    = info.get("cpu_percent") or 0.0
            mem    = info.get("memory_percent") or 0.0
            status = info.get("status") or ""
            nice   = info.get("nice") or 0
            threads = info.get("num_threads") or 0

            exe_path: str | None = None
            try:
                exe_path = proc.exe()
            except (psutil.NoSuchProcess, psutil.AccessDenied, PermissionError):
                pass

            # IMPORTANTE: No llamar a proc.cpu_percent(interval=...) aquí
            # Ya tenemos el valor de la iteración anterior (más rápido)
            # Si es 0.0, dejarlo así en lugar de hacer otra llamada bloqueante

            result.append({
                "pid":        pid,
                "name":       name,
                "cpu":        float(cpu),
                "memory":     float(mem),
                "status":     status,
                "exe_path":   exe_path,
                "nice":       nice,
                "threads":    threads,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return result


def fetch_process_exe(pid: int) -> str | None:
    try:
        return psutil.Process(pid).exe()
    except (psutil.NoSuchProcess, psutil.AccessDenied, PermissionError):
        return None


def fetch_process_details(pid: int) -> dict | None:
    """Detalles ampliados de un proceso: memoria virtual, conexiones, hijos."""
    try:
        p = psutil.Process(pid)
        mem  = p.memory_info()
        children = p.children(recursive=False)
        return {
            "pid":         p.pid,
            "name":        p.name(),
            "status":      p.status(),
            "create_time": p.create_time(),
            "cpu_times":   p.cpu_times(),
            "mem_rss_mb":  mem.rss / (1024 ** 2),
            "mem_vms_mb":  mem.vms / (1024 ** 2),
            "num_threads": p.num_threads(),
            "children":    [c.pid for c in children],
            "username":    _safe(p.username),
            "cmdline":     _safe(lambda: " ".join(p.cmdline())),
        }
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None


def _safe(fn):
    try:
        return fn() if callable(fn) else fn
    except Exception:
        return "—"


# ---------------------------------------------------------------------------
# Acciones sobre procesos
# ---------------------------------------------------------------------------

def terminate_process(pid: int) -> tuple[bool, str]:
    """Envía señal SIGTERM al proceso."""
    try:
        psutil.Process(pid).terminate()
        return True, "Proceso terminado correctamente."
    except psutil.NoSuchProcess:
        return False, "El proceso ya no existe."
    except psutil.AccessDenied:
        hint = _access_denied_hint()
        return False, f"Permisos insuficientes para terminar este proceso.\n\n{hint}"
    except Exception as e:
        return False, str(e)


def kill_process_tree(pid: int) -> tuple[bool, str]:
    """Termina el proceso y todos sus hijos recursivamente."""
    try:
        parent = psutil.Process(pid)
        children = parent.children(recursive=True)
        for child in children:
            try:
                child.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        parent.kill()
        killed = len(children) + 1
        return True, f"Árbol de procesos terminado ({killed} proceso(s))."
    except psutil.NoSuchProcess:
        return False, "El proceso ya no existe."
    except psutil.AccessDenied:
        return False, f"Permisos insuficientes.\n\n{_access_denied_hint()}"
    except Exception as e:
        return False, str(e)


def set_process_priority(pid: int, nice: int) -> tuple[bool, str]:
    """Cambia la prioridad (nice value) de un proceso."""
    try:
        psutil.Process(pid).nice(nice)
        return True, f"Prioridad cambiada a nice={nice}."
    except psutil.NoSuchProcess:
        return False, "El proceso ya no existe."
    except psutil.AccessDenied:
        return False, f"Permisos insuficientes para cambiar la prioridad.\n\n{_access_denied_hint()}"
    except Exception as e:
        return False, str(e)


def suspend_process(pid: int) -> tuple[bool, str]:
    """Suspende (pausa) un proceso."""
    try:
        psutil.Process(pid).suspend()
        return True, "Proceso suspendido."
    except psutil.NoSuchProcess:
        return False, "El proceso ya no existe."
    except psutil.AccessDenied:
        return False, "Permisos insuficientes."
    except Exception as e:
        return False, str(e)


def resume_process(pid: int) -> tuple[bool, str]:
    """Reanuda un proceso suspendido."""
    try:
        psutil.Process(pid).resume()
        return True, "Proceso reanudado."
    except psutil.NoSuchProcess:
        return False, "El proceso ya no existe."
    except psutil.AccessDenied:
        return False, "Permisos insuficientes."
    except Exception as e:
        return False, str(e)


def open_exe_folder(exe_path: str) -> tuple[bool, str]:
    """Abre la carpeta del ejecutable en el explorador / Finder."""
    if not exe_path or not os.path.isfile(exe_path):
        return False, "Ruta no válida."
    try:
        if os.name == "nt":
            subprocess.Popen(["explorer", "/select," + exe_path], shell=False)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", exe_path], shell=False)
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(exe_path)])
        return True, "Ubicación abierta."
    except Exception as e:
        return False, str(e)


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _access_denied_hint() -> str:
    if sys.platform == "darwin":
        return (
            "En macOS, algunos procesos del sistema no pueden modificarse.\n"
            "Prueba con una cuenta con permisos adecuados."
        )
    if os.name == "nt":
        return (
            "Vuelve a abrir Ares como administrador "
            "(clic derecho → «Ejecutar como administrador»)."
        )
    return "Puede ser necesario ejecutar la aplicación con permisos elevados."
