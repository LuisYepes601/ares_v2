"""
core — Paquete de lógica de negocio del Administrador de Tareas Ares v2.0.

Capas internas:
  core/data/      Acceso directo a recursos del SO
  core/services/  Lógica de negocio y orquestación
  core/utils/     Utilidades transversales
"""

from core.services.process_service import (
    get_processes,
    kill_process,
    open_process_folder,
)
from core.services.system_service import (
    get_cpu_percent,
    get_memory_info,
    get_disk_info,
)

__all__ = [
    "get_processes",
    "kill_process",
    "open_process_folder",
    "get_cpu_percent",
    "get_memory_info",
    "get_disk_info",
]
