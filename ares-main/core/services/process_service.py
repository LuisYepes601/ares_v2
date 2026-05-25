"""
core/services/process_service.py
Capa de servicios: lógica de negocio para la gestión de procesos.
v2: añade kill tree, cambio de prioridad, suspender/reanudar, exportar CSV.
"""

import csv
import io
from datetime import datetime

from core.data.process_repository import (
    NICE_PRESETS,
    fetch_process_details,
    fetch_processes,
    fetch_process_exe,
    kill_process_tree,
    open_exe_folder,
    resume_process,
    set_process_priority,
    suspend_process,
    terminate_process,
)

SORT_BY_CPU    = "cpu"
SORT_BY_MEMORY = "memory"
SORT_BY_NAME   = "name"
SORT_BY_PID    = "pid"


def get_processes(sort_by: str = SORT_BY_CPU) -> list[dict]:
    processes = fetch_processes()
    if sort_by == SORT_BY_CPU:
        processes.sort(key=lambda x: x["cpu"], reverse=True)
    elif sort_by == SORT_BY_MEMORY:
        processes.sort(key=lambda x: x["memory"], reverse=True)
    elif sort_by == SORT_BY_NAME:
        processes.sort(key=lambda x: (x["name"] or "").lower())
    else:
        processes.sort(key=lambda x: x["pid"] or 0)
    return processes


def get_process_exe_path(pid: int) -> str | None:
    return fetch_process_exe(pid)


def get_process_details(pid: int) -> dict | None:
    """Detalles completos de un proceso: memoria, hilos, hijos, usuario."""
    return fetch_process_details(pid)


def kill_process(pid: int) -> tuple[bool, str]:
    return terminate_process(pid)


def kill_process_and_children(pid: int) -> tuple[bool, str]:
    """Termina el proceso y todos sus procesos hijos."""
    return kill_process_tree(pid)


def change_priority(pid: int, priority_label: str) -> tuple[bool, str]:
    """Cambia la prioridad usando una etiqueta: 'Normal', 'Alto', 'Bajo', etc."""
    nice = NICE_PRESETS.get(priority_label)
    if nice is None:
        return False, f"Prioridad desconocida: '{priority_label}'"
    return set_process_priority(pid, nice)


def suspend(pid: int) -> tuple[bool, str]:
    return suspend_process(pid)


def resume(pid: int) -> tuple[bool, str]:
    return resume_process(pid)


def open_process_folder(exe_path: str) -> tuple[bool, str]:
    return open_exe_folder(exe_path)


def get_priority_options() -> list[str]:
    """Lista de etiquetas de prioridad disponibles."""
    return list(NICE_PRESETS.keys())


def export_processes_csv() -> str:
    """Exporta la lista de procesos actual como CSV y devuelve el contenido."""
    processes = get_processes(sort_by=SORT_BY_CPU)
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["pid", "name", "cpu", "memory", "status", "threads", "nice"],
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(processes)
    return output.getvalue()


def get_top_processes(n: int = 5, by: str = SORT_BY_CPU) -> list[dict]:
    """Devuelve los N procesos con mayor consumo."""
    return get_processes(sort_by=by)[:n]
