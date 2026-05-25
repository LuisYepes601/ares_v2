"""
core/data/services_repository.py
Capa de datos: acceso a servicios de Windows vía PowerShell.

Responsabilidad única: leer, iniciar y detener servicios del SO.
Solo disponible en Windows (os.name == "nt").
"""

import csv
import io
import os
import subprocess


def is_windows() -> bool:
    return os.name == "nt"


def fetch_services() -> list[dict]:
    """
    Lista de servicios de Windows.
    Cada entrada: name, display_name, status (en inglés).
    """
    if not is_windows():
        return []
    try:
        cmd = [
            "powershell", "-NoProfile", "-Command",
            "Get-Service | Select-Object Name, DisplayName, Status "
            "| ConvertTo-Csv -NoTypeInformation",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return []
        reader = csv.DictReader(io.StringIO(r.stdout))
        return [
            {
                "name":         row.get("Name", "").strip(),
                "display_name": row.get("DisplayName", "").strip(),
                "status":       row.get("Status", "").strip(),
            }
            for row in reader
        ]
    except (subprocess.TimeoutExpired, Exception):
        return []


def start_service(name: str) -> tuple[bool, str]:
    """Inicia un servicio de Windows. Devuelve (éxito, mensaje)."""
    if not is_windows():
        return False, "Solo disponible en Windows."
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"Start-Service -Name '{name}'"],
            capture_output=True, text=True, timeout=15,
        )
        if r.returncode == 0:
            return True, "Servicio iniciado correctamente."
        msg = (r.stderr or r.stdout or "Error al iniciar el servicio.").strip()
        if "Access is denied" in msg or "Acceso denegado" in msg:
            msg = (
                "No se pudo iniciar el servicio por falta de permisos.\n\n"
                "Vuelve a abrir Ares como administrador."
            )
        return False, msg
    except subprocess.TimeoutExpired:
        return False, "Tiempo de espera agotado."
    except Exception as e:
        return False, str(e)


def stop_service(name: str) -> tuple[bool, str]:
    """Detiene un servicio de Windows. Devuelve (éxito, mensaje)."""
    if not is_windows():
        return False, "Solo disponible en Windows."
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"Stop-Service -Name '{name}' -Force"],
            capture_output=True, text=True, timeout=15,
        )
        if r.returncode == 0:
            return True, "Servicio detenido correctamente."
        msg = (r.stderr or r.stdout or "Error al detener el servicio.").strip()
        if "Access is denied" in msg or "Acceso denegado" in msg:
            msg = (
                "No se pudo detener el servicio por falta de permisos.\n\n"
                "Vuelve a abrir Ares como administrador."
            )
        return False, msg
    except subprocess.TimeoutExpired:
        return False, "Tiempo de espera agotado."
    except Exception as e:
        return False, str(e)
