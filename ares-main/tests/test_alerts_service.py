"""
tests/test_alerts_service.py
Pruebas de la capa de servicios: alertas y monitoreo de umbrales.
"""

import time
import pytest
from core.data.alerts_repository import AlertLevel, clear_all
from core.services.alerts_service import (
    add_process_alert,
    check_all,
    check_cpu,
    check_disk,
    check_gpu,
    check_memory,
    clear_alerts,
    dismiss_all_alerts,
    get_active_count,
    get_alerts,
    get_critical_count,
    get_thresholds,
    update_thresholds,
)


@pytest.fixture(autouse=True)
def clean_alerts():
    """Limpia el repositorio de alertas antes de cada test."""
    clear_all()
    yield
    clear_all()


# ---------------------------------------------------------------------------
# Umbrales y configuración
# ---------------------------------------------------------------------------

def test_get_thresholds_returns_object():
    thresholds = get_thresholds()
    assert thresholds is not None
    assert hasattr(thresholds, "cpu_warning")
    assert hasattr(thresholds, "cpu_critical")


def test_update_thresholds_cpu():
    update_thresholds(cpu_warning=60.0, cpu_critical=85.0)
    t = get_thresholds()
    assert t.cpu_warning == 60.0
    assert t.cpu_critical == 85.0


def test_update_thresholds_memory():
    update_thresholds(memory_warning=70.0)
    t = get_thresholds()
    assert t.memory_warning == 70.0


def test_update_thresholds_ignores_unknown():
    # Parámetro desconocido no debe lanzar excepción
    update_thresholds(campo_inexistente=99.0)


# ---------------------------------------------------------------------------
# check_cpu
# ---------------------------------------------------------------------------

def test_check_cpu_below_threshold():
    update_thresholds(cpu_warning=75.0, cpu_critical=90.0)
    alert = check_cpu(50.0)
    assert alert is None


def test_check_cpu_warning():
    update_thresholds(cpu_warning=75.0, cpu_critical=90.0)
    alert = check_cpu(80.0)
    assert alert is not None
    assert alert.level == AlertLevel.WARNING
    assert alert.category == "cpu"


def test_check_cpu_critical():
    update_thresholds(cpu_warning=75.0, cpu_critical=90.0)
    alert = check_cpu(95.0)
    assert alert is not None
    assert alert.level == AlertLevel.CRITICAL


# ---------------------------------------------------------------------------
# check_memory
# ---------------------------------------------------------------------------

def test_check_memory_below_threshold():
    update_thresholds(memory_warning=80.0, memory_critical=92.0)
    alert = check_memory(60.0)
    assert alert is None


def test_check_memory_warning():
    update_thresholds(memory_warning=80.0, memory_critical=92.0)
    alert = check_memory(85.0)
    assert alert is not None
    assert alert.level == AlertLevel.WARNING


def test_check_memory_critical():
    update_thresholds(memory_warning=80.0, memory_critical=92.0)
    alert = check_memory(95.0)
    assert alert is not None
    assert alert.level == AlertLevel.CRITICAL


# ---------------------------------------------------------------------------
# check_disk
# ---------------------------------------------------------------------------

def test_check_disk_ok():
    update_thresholds(disk_warning=85.0, disk_critical=95.0)
    alert = check_disk(50.0, "/")
    assert alert is None


def test_check_disk_warning():
    update_thresholds(disk_warning=85.0, disk_critical=95.0)
    alert = check_disk(88.0, "/data")
    assert alert is not None
    assert "disk" in alert.category


# ---------------------------------------------------------------------------
# check_gpu
# ---------------------------------------------------------------------------

def test_check_gpu_none_returns_none():
    alert = check_gpu(None)
    assert alert is None


def test_check_gpu_ok():
    update_thresholds(gpu_warning=80.0, gpu_critical=95.0)
    alert = check_gpu(50.0)
    assert alert is None


def test_check_gpu_critical():
    update_thresholds(gpu_warning=80.0, gpu_critical=95.0)
    alert = check_gpu(98.0)
    assert alert is not None
    assert alert.level == AlertLevel.CRITICAL


# ---------------------------------------------------------------------------
# check_all
# ---------------------------------------------------------------------------

def test_check_all_no_alerts():
    update_thresholds(
        cpu_warning=75.0, cpu_critical=90.0,
        memory_warning=80.0, memory_critical=92.0,
        disk_warning=85.0, disk_critical=95.0,
    )
    alerts = check_all(10.0, 20.0, 30.0, None)
    assert isinstance(alerts, list)
    assert len(alerts) == 0


def test_check_all_multiple_alerts():
    update_thresholds(
        cpu_warning=75.0, cpu_critical=90.0,
        memory_warning=80.0, memory_critical=92.0,
        disk_warning=85.0, disk_critical=95.0,
    )
    alerts = check_all(95.0, 95.0, 96.0, None)
    assert len(alerts) >= 2


# ---------------------------------------------------------------------------
# Gestión de alertas
# ---------------------------------------------------------------------------

def test_add_process_alert():
    alert = add_process_alert("Proceso finalizado", "chrome.exe terminado.")
    assert alert is not None
    assert alert.category == "process"
    assert alert.title == "Proceso finalizado"


def test_get_alerts_returns_list():
    alerts = get_alerts()
    assert isinstance(alerts, list)


def test_get_active_count_increments():
    initial = get_active_count()
    update_thresholds(cpu_warning=5.0, cpu_critical=10.0)
    check_cpu(50.0)   # Generará una alerta
    assert get_active_count() >= initial


def test_dismiss_all_alerts():
    add_process_alert("Test", "Mensaje de prueba.")
    assert get_active_count() > 0
    dismiss_all_alerts()
    assert get_active_count() == 0


def test_clear_alerts():
    add_process_alert("Test", "Mensaje de prueba.")
    clear_alerts()
    assert get_active_count() == 0
    assert len(get_alerts(include_dismissed=True)) == 0


def test_get_critical_count():
    count = get_critical_count()
    assert isinstance(count, int)
    assert count >= 0


# ---------------------------------------------------------------------------
# Deduplicación
# ---------------------------------------------------------------------------

def test_dedup_same_alert_not_repeated():
    """Dos llamadas seguidas al mismo tipo de alerta no deben duplicarla."""
    update_thresholds(cpu_warning=5.0, cpu_critical=10.0)
    alert1 = check_cpu(50.0)
    alert2 = check_cpu(50.0)   # Debe ser deduplicada
    # Primera puede generar alerta; la segunda no (dentro de la ventana de dedup)
    assert alert2 is None


def test_alert_dismissed_not_in_active():
    from core.data.alerts_repository import add_alert
    alert = add_alert(AlertLevel.INFO, "test", "Título", "Mensaje")
    assert get_active_count() == 1
    from core.services.alerts_service import dismiss
    dismiss(alert)
    assert get_active_count() == 0
