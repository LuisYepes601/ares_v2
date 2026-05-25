"""
tests/test_process_service.py
Pruebas de la capa de servicios: procesos del sistema.
"""

import pytest
from core.services.process_service import (
    get_processes,
    get_priority_options,
    get_top_processes,
    SORT_BY_CPU,
    SORT_BY_MEMORY,
    SORT_BY_NAME,
    SORT_BY_PID,
)


# ---------------------------------------------------------------------------
# Estructura y campos
# ---------------------------------------------------------------------------

def test_get_processes_returns_list():
    processes = get_processes()
    assert isinstance(processes, list)


def test_get_processes_fields():
    processes = get_processes()
    required = {"pid", "name", "cpu", "memory", "status", "exe_path", "nice", "threads"}
    for p in processes:
        for field in required:
            assert field in p, f"Campo '{field}' faltante en proceso {p.get('name')}"


def test_get_processes_types():
    processes = get_processes()
    for p in processes:
        assert isinstance(p["cpu"], float), "cpu debe ser float"
        assert isinstance(p["memory"], float), "memory debe ser float"
        assert p["pid"] is None or isinstance(p["pid"], int)


def test_get_processes_cpu_range():
    processes = get_processes()
    for p in processes:
        assert 0.0 <= p["cpu"] <= 100.0, f"CPU fuera de rango: {p['cpu']}"
        assert 0.0 <= p["memory"] <= 100.0, f"Mem fuera de rango: {p['memory']}"


# ---------------------------------------------------------------------------
# Ordenación
# ---------------------------------------------------------------------------

def test_get_processes_sorted_by_cpu():
    processes = get_processes(sort_by=SORT_BY_CPU)
    if len(processes) >= 2:
        assert processes[0]["cpu"] >= processes[1]["cpu"]


def test_get_processes_sorted_by_memory():
    processes = get_processes(sort_by=SORT_BY_MEMORY)
    if len(processes) >= 2:
        assert processes[0]["memory"] >= processes[1]["memory"]


def test_get_processes_sorted_by_name():
    processes = get_processes(sort_by=SORT_BY_NAME)
    if len(processes) >= 2:
        name_a = (processes[0]["name"] or "").lower()
        name_b = (processes[1]["name"] or "").lower()
        assert name_a <= name_b


def test_get_processes_sorted_by_pid():
    processes = get_processes(sort_by=SORT_BY_PID)
    pids = [p["pid"] for p in processes if p["pid"] is not None]
    if len(pids) >= 2:
        assert pids[0] <= pids[1]


# ---------------------------------------------------------------------------
# Top processes
# ---------------------------------------------------------------------------

def test_get_top_processes_count():
    top = get_top_processes(n=3)
    assert len(top) <= 3


def test_get_top_processes_sorted():
    top = get_top_processes(n=5, by=SORT_BY_CPU)
    if len(top) >= 2:
        assert top[0]["cpu"] >= top[1]["cpu"]


def test_get_top_processes_default():
    top = get_top_processes()
    assert isinstance(top, list)
    assert len(top) <= 5


# ---------------------------------------------------------------------------
# Opciones de prioridad
# ---------------------------------------------------------------------------

def test_get_priority_options_returns_list():
    opts = get_priority_options()
    assert isinstance(opts, list)
    assert len(opts) > 0


def test_get_priority_options_contains_normal():
    opts = get_priority_options()
    assert "Normal" in opts


def test_get_priority_options_contains_expected():
    opts = get_priority_options()
    expected = {"Normal", "Alto", "Bajo", "Muy Bajo", "Tiempo Real"}
    assert expected.issubset(set(opts))


# ---------------------------------------------------------------------------
# kill_process / change_priority con PID inválido
# ---------------------------------------------------------------------------

def test_kill_nonexistent_process():
    from core.services.process_service import kill_process
    ok, msg = kill_process(999_999_999)
    assert ok is False
    assert isinstance(msg, str)
    assert len(msg) > 0


def test_kill_tree_nonexistent():
    from core.services.process_service import kill_process_and_children
    ok, msg = kill_process_and_children(999_999_999)
    assert ok is False


def test_change_priority_invalid_label():
    from core.services.process_service import change_priority
    ok, msg = change_priority(1, "PrioridadInexistente")
    assert ok is False
    assert "Prioridad desconocida" in msg


def test_suspend_nonexistent():
    from core.services.process_service import suspend
    ok, msg = suspend(999_999_999)
    assert ok is False


def test_resume_nonexistent():
    from core.services.process_service import resume
    ok, msg = resume(999_999_999)
    assert ok is False
