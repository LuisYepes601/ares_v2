"""
tests/test_ai_service.py
Pruebas de la capa de servicios: Ares AI (sin llamadas reales a la API).
Se valida la construcción de contexto, configuración y manejo de errores.
"""

import pytest
from core.services import ai_service


@pytest.fixture(autouse=True)
def reset_api_key():
    """Restaura la API key a vacío después de cada test."""
    original = ai_service.get_api_key()
    yield
    ai_service.set_api_key(original)


# ---------------------------------------------------------------------------
# Configuración de API key
# ---------------------------------------------------------------------------

def test_set_and_get_api_key():
    ai_service.set_api_key("sk-ant-test-key-1234567890")
    assert ai_service.get_api_key() == "sk-ant-test-key-1234567890"


def test_set_api_key_strips_whitespace():
    ai_service.set_api_key("  sk-ant-test  ")
    assert ai_service.get_api_key() == "sk-ant-test"


def test_is_configured_false_by_default():
    ai_service.set_api_key("")
    assert ai_service.is_configured() is False


def test_is_configured_true_with_key():
    ai_service.set_api_key("sk-ant-test-key")
    assert ai_service.is_configured() is True


def test_is_configured_false_empty_string():
    ai_service.set_api_key("   ")
    assert ai_service.is_configured() is False


# ---------------------------------------------------------------------------
# Construcción de contexto
# ---------------------------------------------------------------------------

def _sample_metrics() -> dict:
    return {
        "cpu": 45.3,
        "cpu_cores": [20.0, 30.0, 60.0, 10.0],
        "memory": {
            "percent":      65.2,
            "used_gb":      10.4,
            "total_gb":     16.0,
            "available_gb": 5.6,
            "swap_percent": 12.0,
            "swap_used_gb": 0.8,
            "swap_total_gb": 4.0,
        },
        "disk": {
            "percent": 55.0,
            "used_gb": 220.0,
            "total_gb": 400.0,
            "path": "/",
        },
        "gpu": {"pct": 30.0, "name": "NVIDIA RTX 3080"},
        "network": {"sent_kbs": 150.0, "recv_kbs": 300.0},
        "processes_top": [
            {"pid": 1234, "name": "chrome.exe", "cpu": 25.0, "memory": 8.5},
            {"pid": 5678, "name": "python.exe", "cpu": 10.0, "memory": 2.0},
        ],
        "uptime": "2d 05:30",
        "active_alerts": 2,
    }


def test_build_system_context_returns_string():
    metrics = _sample_metrics()
    ctx = ai_service.build_system_context(metrics)
    assert isinstance(ctx, str)
    assert len(ctx) > 0


def test_build_system_context_contains_cpu():
    ctx = ai_service.build_system_context(_sample_metrics())
    assert "45" in ctx or "CPU" in ctx


def test_build_system_context_contains_memory():
    ctx = ai_service.build_system_context(_sample_metrics())
    assert "16" in ctx or "Memoria" in ctx or "10.4" in ctx


def test_build_system_context_contains_gpu():
    ctx = ai_service.build_system_context(_sample_metrics())
    assert "NVIDIA" in ctx or "GPU" in ctx


def test_build_system_context_contains_top_processes():
    ctx = ai_service.build_system_context(_sample_metrics())
    assert "chrome" in ctx or "python" in ctx


def test_build_system_context_contains_alerts():
    ctx = ai_service.build_system_context(_sample_metrics())
    assert "2" in ctx or "Alerta" in ctx


def test_build_system_context_empty_metrics():
    ctx = ai_service.build_system_context({})
    assert isinstance(ctx, str)


def test_build_system_context_gpu_none():
    metrics = _sample_metrics()
    metrics["gpu"] = {"pct": None, "name": "GPU desconocida"}
    ctx = ai_service.build_system_context(metrics)
    assert "GPU" in ctx or "desconocida" in ctx


# ---------------------------------------------------------------------------
# ask_streaming sin API key (debe devolver mensaje de error)
# ---------------------------------------------------------------------------

def test_ask_streaming_no_api_key():
    ai_service.set_api_key("")
    chunks = list(ai_service.ask_streaming("Hola", [], ""))
    full = "".join(chunks)
    assert len(full) > 0
    assert "API key" in full or "configurada" in full.lower() or "⚠" in full


def test_ask_streaming_invalid_key_produces_output():
    ai_service.set_api_key("sk-ant-invalid-key-000000")
    # Debe producir output (error de auth), no lanzar excepción
    chunks = []
    try:
        for chunk in ai_service.ask_streaming("test", [], ""):
            chunks.append(chunk)
            if len(chunks) > 20:
                break
    except Exception:
        pytest.fail("ask_streaming no debe propagar excepciones no controladas")
    assert len("".join(chunks)) > 0


# ---------------------------------------------------------------------------
# Barra ASCII de progreso interna
# ---------------------------------------------------------------------------

def test_internal_bar_zero():
    bar = ai_service._bar(0)
    assert isinstance(bar, str)
    assert "[" in bar


def test_internal_bar_hundred():
    bar = ai_service._bar(100)
    assert isinstance(bar, str)
    assert "█" in bar


def test_internal_bar_medium():
    bar = ai_service._bar(50, width=10)
    assert len(bar) > 0
    filled_count = bar.count("█")
    assert 3 <= filled_count <= 7
