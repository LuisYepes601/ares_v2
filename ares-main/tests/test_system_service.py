"""
tests/test_system_service.py
Pruebas de la capa de servicios: CPU, memoria, disco, red y utilidades del SO.
"""

import pytest
from core.services.system_service import (
    get_architecture,
    get_boot_time,
    get_cpu_count_logical,
    get_cpu_count_physical,
    get_cpu_freq,
    get_cpu_name,
    get_cpu_percent,
    get_cpu_percent_per_core,
    get_cpu_times,
    get_disk_info,
    get_disk_io,
    get_disk_mount_choices,
    get_disks,
    get_hostname,
    get_memory_details,
    get_memory_info,
    get_network_interfaces,
    get_network_io,
    get_os_info,
    get_process_count,
    get_ram_total_gb,
    get_system_health_score,
    get_uptime_seconds,
    get_uptime_str,
)


# ---------------------------------------------------------------------------
# CPU
# ---------------------------------------------------------------------------

def test_cpu_percent_range():
    value = get_cpu_percent()
    assert isinstance(value, (int, float))
    assert 0.0 <= value <= 100.0


def test_cpu_percent_per_core_list():
    cores = get_cpu_percent_per_core()
    assert isinstance(cores, list)
    for c in cores:
        assert 0.0 <= c <= 100.0


def test_cpu_count_physical_non_negative():
    assert get_cpu_count_physical() >= 0


def test_cpu_count_logical_non_negative():
    assert get_cpu_count_logical() >= 0


def test_cpu_count_logical_gte_physical():
    physical = get_cpu_count_physical()
    logical  = get_cpu_count_logical()
    if physical > 0:
        assert logical >= physical


def test_cpu_name_not_empty():
    name = get_cpu_name()
    assert isinstance(name, str)
    assert len(name) > 0


def test_cpu_freq_format():
    freq = get_cpu_freq()
    if freq is not None:
        assert len(freq) == 3
        actual, min_f, max_f = freq
        assert actual >= 0


def test_cpu_times_keys():
    times = get_cpu_times()
    assert isinstance(times, dict)
    for key in ("user", "system", "idle"):
        assert key in times
        assert times[key] >= 0.0


# ---------------------------------------------------------------------------
# Memoria
# ---------------------------------------------------------------------------

def test_memory_info_structure():
    percent, used_gb, total_gb = get_memory_info()
    assert 0.0 <= percent <= 100.0
    assert total_gb > 0
    assert 0 <= used_gb <= total_gb


def test_memory_details_fields():
    details = get_memory_details()
    required = {"total_gb", "available_gb", "used_gb", "percent"}
    for key in required:
        assert key in details


def test_memory_details_total_positive():
    details = get_memory_details()
    assert details["total_gb"] > 0


def test_memory_details_available_lte_total():
    details = get_memory_details()
    assert details["available_gb"] <= details["total_gb"]


def test_ram_total_gb_positive():
    total = get_ram_total_gb()
    assert total > 0


# ---------------------------------------------------------------------------
# Disco
# ---------------------------------------------------------------------------

def test_disk_info_default():
    percent, used_gb, total_gb = get_disk_info()
    assert isinstance(percent, float)
    assert total_gb > 0
    assert 0 <= used_gb <= total_gb


def test_disk_mount_choices_non_empty():
    choices = get_disk_mount_choices()
    assert isinstance(choices, list)
    assert len(choices) >= 1


def test_disk_io_structure():
    io = get_disk_io()
    assert isinstance(io, dict)
    for key in ("read_bytes", "write_bytes", "read_count", "write_count"):
        assert key in io
        assert io[key] >= 0


def test_get_disks_list():
    disks = get_disks()
    assert isinstance(disks, list)
    for d in disks:
        assert "mountpoint" in d
        assert "total_gb" in d
        assert "percent" in d
        assert d["total_gb"] >= 0


# ---------------------------------------------------------------------------
# Red
# ---------------------------------------------------------------------------

def test_network_io_structure():
    sent, recv = get_network_io()
    assert isinstance(sent, int)
    assert isinstance(recv, int)
    assert sent >= 0
    assert recv >= 0


def test_network_interfaces_list():
    ifaces = get_network_interfaces()
    assert isinstance(ifaces, list)


# ---------------------------------------------------------------------------
# Sistema / hardware
# ---------------------------------------------------------------------------

def test_hostname_not_empty():
    h = get_hostname()
    assert isinstance(h, str)
    assert h != ""


def test_os_info_not_empty():
    info = get_os_info()
    assert isinstance(info, str)
    assert info != ""


def test_architecture_not_empty():
    arch = get_architecture()
    assert isinstance(arch, str)
    assert arch != ""


def test_boot_time_and_uptime():
    boot = get_boot_time()
    uptime = get_uptime_seconds()
    if boot is not None:
        assert hasattr(boot, "year")
    assert isinstance(uptime, (int, float))
    assert uptime >= 0


def test_uptime_str_not_empty():
    s = get_uptime_str()
    assert isinstance(s, str)
    assert s != ""


def test_process_count_positive():
    count = get_process_count()
    assert isinstance(count, int)
    assert count > 0


# ---------------------------------------------------------------------------
# Puntaje de salud
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("cpu,mem,disk,min_score,max_score", [
    (10, 20, 30, 70, 100),    # sistema muy tranquilo
    (80, 85, 70, 0, 60),      # alta carga
    (100, 100, 100, 0, 30),   # caso extremo
])
def test_health_score_range(cpu, mem, disk, min_score, max_score):
    score, desc = get_system_health_score(cpu, mem, disk)
    assert min_score <= score <= max_score, f"Score {score} fuera de [{min_score},{max_score}]"
    assert isinstance(desc, str)
    assert len(desc) > 0


def test_health_score_boundaries():
    score, _ = get_system_health_score(0, 0, 0)
    assert 0 <= score <= 100


def test_health_score_returns_description():
    _, desc = get_system_health_score(50, 50, 50)
    assert desc in ("Excelente", "Bueno", "Regular", "Elevado", "Crítico")
