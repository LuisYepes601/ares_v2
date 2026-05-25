"""
tests/test_formatters.py
Pruebas de la capa de utilidades: formateo y traducciones.
"""

import pytest
from core.utils.formatters import (
    bytes_to_mb,
    bytes_to_gb,
    bytes_per_sec_human,
    connection_status_label,
    cpu_freq_str,
    health_color,
    nice_to_label,
    pct_to_status_color,
    process_status_color,
    process_status_label,
    seconds_to_human,
    service_status_color,
    service_status_label,
)


# ---------------------------------------------------------------------------
# bytes_to_mb
# ---------------------------------------------------------------------------

def test_bytes_to_mb_exact():
    assert bytes_to_mb(1_048_576) == "1.0 MB"


def test_bytes_to_mb_zero():
    assert bytes_to_mb(0) == "0.0 MB"


def test_bytes_to_mb_large():
    result = bytes_to_mb(10 * 1024 * 1024)
    assert result == "10.0 MB"


# ---------------------------------------------------------------------------
# bytes_to_gb
# ---------------------------------------------------------------------------

def test_bytes_to_gb_exact():
    assert bytes_to_gb(1024 ** 3) == "1.00 GB"


# ---------------------------------------------------------------------------
# bytes_per_sec_human
# ---------------------------------------------------------------------------

def test_bytes_per_sec_human_bytes():
    assert "B/s" in bytes_per_sec_human(500)


def test_bytes_per_sec_human_kb():
    assert "KB/s" in bytes_per_sec_human(2000)


def test_bytes_per_sec_human_mb():
    assert "MB/s" in bytes_per_sec_human(2 * 1024 * 1024)


# ---------------------------------------------------------------------------
# cpu_freq_str
# ---------------------------------------------------------------------------

def test_cpu_freq_str_with_value():
    result = cpu_freq_str((2500.0, 800.0, 3800.0))
    assert "GHz" in result
    assert "2.50" in result


def test_cpu_freq_str_none():
    assert cpu_freq_str(None) == "—"


def test_cpu_freq_str_zero():
    assert cpu_freq_str((0.0, 0.0, 0.0)) == "—"


# ---------------------------------------------------------------------------
# process_status_label
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("running",   "En ejecución"),
    ("sleeping",  "En reposo"),
    ("zombie",    "Zombi"),
    ("stopped",   "Detenido"),
    ("idle",      "Inactivo"),
])
def test_process_status_label_known(raw, expected):
    assert process_status_label(raw) == expected


def test_process_status_label_unknown():
    assert process_status_label("unknown_state") == "unknown_state"


def test_process_status_label_empty():
    assert process_status_label("") == "—"


def test_process_status_label_case_insensitive():
    assert process_status_label("RUNNING") == "En ejecución"


# ---------------------------------------------------------------------------
# process_status_color
# ---------------------------------------------------------------------------

def test_process_status_color_running():
    color = process_status_color("running")
    assert color.startswith("#")
    assert color == "#22c55e"


def test_process_status_color_zombie():
    assert process_status_color("zombie") == "#ef4444"


# ---------------------------------------------------------------------------
# nice_to_label
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("nice,label", [
    (-20, "Alto"),
    (0,   "Normal"),
    (10,  "Bajo"),
    (19,  "Muy Bajo"),
])
def test_nice_to_label(nice, label):
    assert nice_to_label(nice) == label


# ---------------------------------------------------------------------------
# connection_status_label
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("status,expected", [
    ("ESTABLISHED", "Establecida"),
    ("LISTEN",      "Escuchando"),
    ("TIME_WAIT",   "Espera tiempo"),
    ("CLOSE_WAIT",  "Cierre pendiente"),
])
def test_connection_status_label_known(status, expected):
    assert connection_status_label(status) == expected


def test_connection_status_label_unknown():
    assert connection_status_label("CUSTOM_STATUS") == "CUSTOM_STATUS"


def test_connection_status_label_dash():
    assert connection_status_label("—") == "—"


# ---------------------------------------------------------------------------
# service_status_label / color
# ---------------------------------------------------------------------------

def test_service_status_label_running():
    assert service_status_label("Running") == "En ejecución"


def test_service_status_label_stopped():
    assert service_status_label("Stopped") == "Detenido"


def test_service_status_label_unknown():
    assert service_status_label("CustomState") == "CustomState"


def test_service_status_color_running():
    assert service_status_color("Running") == "#22c55e"


def test_service_status_color_stopped():
    assert service_status_color("Stopped") == "#ef4444"


# ---------------------------------------------------------------------------
# health_color
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("score,color", [
    (90, "#22c55e"),
    (75, "#86efac"),
    (60, "#facc15"),
    (40, "#fb923c"),
    (10, "#ef4444"),
])
def test_health_color(score, color):
    assert health_color(score) == color


# ---------------------------------------------------------------------------
# pct_to_status_color
# ---------------------------------------------------------------------------

def test_pct_to_status_color_critical():
    assert pct_to_status_color(95) == "#ef4444"


def test_pct_to_status_color_warning():
    assert pct_to_status_color(80) == "#fb923c"


def test_pct_to_status_color_ok():
    assert pct_to_status_color(30) == "#22c55e"


# ---------------------------------------------------------------------------
# seconds_to_human
# ---------------------------------------------------------------------------

def test_seconds_to_human_seconds():
    assert "s" in seconds_to_human(45)


def test_seconds_to_human_minutes():
    assert "min" in seconds_to_human(90)


def test_seconds_to_human_hours():
    assert "h" in seconds_to_human(7200)


def test_seconds_to_human_days():
    assert "d" in seconds_to_human(86400 * 2)
