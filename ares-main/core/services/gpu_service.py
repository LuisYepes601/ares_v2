"""
core/services/gpu_service.py
Capa de servicios: lógica de negocio para GPU.

Expone interfaz limpia sin detalles de detección.
"""

from typing import Optional
from core.data.gpu_repository import fetch_gpu_info


def get_gpu_info() -> tuple[Optional[float], str]:
    """
    Devuelve (porcentaje_uso | None, nombre_gpu).

    - Si el porcentaje es None, la GPU existe pero no hay métricas en tiempo real.
    - El nombre siempre es una cadena no vacía.
    """
    pct, name = fetch_gpu_info()
    return pct, name or "GPU no disponible"


def gpu_usage_available(pct: Optional[float]) -> bool:
    """Indica si hay métricas de uso disponibles."""
    return pct is not None
