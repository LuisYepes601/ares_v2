"""
core/services/services_service.py
Capa de servicios: lógica de negocio para servicios de Windows.

Orquesta el repositorio y añade validaciones y mensajes de error claros.
"""

import os

from core.data.services_repository import (
    fetch_services,
    start_service as _start,
    stop_service as _stop,
)


def is_services_available() -> bool:
    """Indica si la gestión de servicios está disponible en este sistema."""
    return os.name == "nt"


def get_services() -> list[dict]:
    """
    Lista de servicios del sistema.
    Cada entrada: name, display_name, status (texto en inglés del SO).
    """
    return fetch_services()


def start_service(name: str) -> tuple[bool, str]:
    """Inicia un servicio. Devuelve (éxito, mensaje)."""
    if not name or not name.strip():
        return False, "Nombre de servicio vacío."
    return _start(name.strip())


def stop_service(name: str) -> tuple[bool, str]:
    """Detiene un servicio. Devuelve (éxito, mensaje)."""
    if not name or not name.strip():
        return False, "Nombre de servicio vacío."
    return _stop(name.strip())
