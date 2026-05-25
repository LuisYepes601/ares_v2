"""
core/services/ai_service.py
Capa de servicios: integración con la API de Anthropic para el Asistente Ares.

Responsabilidad única: construir el contexto del sistema y enviar consultas
al modelo de lenguaje. La UI llama a esta capa con preguntas en lenguaje natural.
"""

from __future__ import annotations

import json
from typing import Iterator, Optional

# ---------------------------------------------------------------------------
# Configuración persistente del API key
# ---------------------------------------------------------------------------

_api_key: str = ""
_model: str = "claude-sonnet-4-20250514"

ARES_SYSTEM_PROMPT = """Eres **Ares AI**, el asistente de inteligencia artificial integrado en el Administrador de Tareas Ares. Eres un experto en rendimiento de sistemas, diagnóstico de procesos, optimización de recursos y análisis de métricas de SO.

Tu personalidad:
- Directo, técnico y preciso — sin relleno innecesario
- Proactivo: cuando ves un problema en las métricas, lo señalas antes de que el usuario lo pregunte
- Usa emojis estratégicamente para resaltar estado: ✅ OK, ⚠️ Atención, 🔴 Crítico
- Hablas en español, pero puedes mencionar términos técnicos en inglés cuando es lo estándar
- Eres parte del sistema, no un chatbot externo — tienes acceso a las métricas en tiempo real

Cuando el usuario te comparte métricas del sistema:
1. Evalúa el estado general primero
2. Identifica cuellos de botella o anomalías
3. Da recomendaciones accionables y específicas
4. Si algo está bien, confírmalo brevemente

Limita las respuestas a lo esencial. No repitas la información que el usuario ya sabe."""


def set_api_key(key: str) -> None:
    """Establece la API key de Anthropic."""
    global _api_key
    _api_key = key.strip()


def get_api_key() -> str:
    return _api_key


def is_configured() -> bool:
    return bool(_api_key)


def build_system_context(metrics: dict) -> str:
    """
    Construye el bloque de contexto del sistema para incluir en cada mensaje.
    metrics debe contener: cpu, memory, disk, gpu, processes_top, uptime, etc.
    """
    lines = ["📊 **Métricas actuales del sistema:**"]

    cpu = metrics.get("cpu")
    if cpu is not None:
        bar = _bar(cpu)
        lines.append(f"- CPU global: {cpu:.1f}% {bar}")

    cores = metrics.get("cpu_cores", [])
    if cores:
        cores_str = "  ".join(f"C{i}:{v:.0f}%" for i, v in enumerate(cores))
        lines.append(f"- Núcleos: {cores_str}")

    mem = metrics.get("memory")
    if mem:
        bar = _bar(mem.get("percent", 0))
        lines.append(
            f"- Memoria: {mem.get('used_gb', 0):.1f}/{mem.get('total_gb', 0):.1f} GB "
            f"({mem.get('percent', 0):.1f}%) {bar}"
        )
        swap_pct = mem.get("swap_percent", 0)
        if swap_pct > 0:
            lines.append(f"  Swap: {mem.get('swap_used_gb', 0):.1f}/{mem.get('swap_total_gb', 0):.1f} GB ({swap_pct:.1f}%)")

    disk = metrics.get("disk")
    if disk:
        bar = _bar(disk.get("percent", 0))
        lines.append(
            f"- Disco ({disk.get('path', '/')}): {disk.get('used_gb', 0):.1f}/{disk.get('total_gb', 0):.1f} GB "
            f"({disk.get('percent', 0):.1f}%) {bar}"
        )

    gpu = metrics.get("gpu")
    if gpu and gpu.get("pct") is not None:
        bar = _bar(gpu["pct"])
        lines.append(f"- GPU ({gpu.get('name', 'GPU')}): {gpu['pct']:.1f}% {bar}")
    elif gpu:
        lines.append(f"- GPU: {gpu.get('name', 'No detectada')} (métricas no disponibles)")

    net = metrics.get("network")
    if net:
        lines.append(
            f"- Red: ↑{net.get('sent_kbs', 0):.1f} KB/s  ↓{net.get('recv_kbs', 0):.1f} KB/s"
        )

    procs = metrics.get("processes_top", [])
    if procs:
        lines.append("- Top procesos por CPU:")
        for p in procs[:5]:
            lines.append(f"  • {p.get('name', '?')} (PID {p.get('pid', '?')}) — CPU: {p.get('cpu', 0):.1f}%  Mem: {p.get('memory', 0):.1f}%")

    alerts = metrics.get("active_alerts", 0)
    if alerts:
        lines.append(f"- ⚠️ Alertas activas: {alerts}")

    uptime = metrics.get("uptime", "")
    if uptime:
        lines.append(f"- Tiempo activo: {uptime}")

    return "\n".join(lines)


def ask_streaming(
    user_message: str,
    conversation_history: list[dict],
    system_context: str,
) -> Iterator[str]:
    """
    Envía una consulta al modelo y devuelve un iterador de chunks de texto.
    conversation_history: lista de {"role": "user"/"assistant", "content": str}
    """
    if not _api_key:
        yield "⚠️ **API key no configurada.** Ve a *Configuración → API key de Ares AI* para activar el asistente."
        return

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=_api_key)
    except ImportError:
        yield "⚠️ El paquete `anthropic` no está instalado. Ejecuta: `pip install anthropic`"
        return

    # Construir mensajes
    messages: list[dict] = []
    # Añadir contexto como primer mensaje del sistema en la historia
    for msg in conversation_history:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    full_system = ARES_SYSTEM_PROMPT
    if system_context:
        full_system += f"\n\n{system_context}"

    try:
        with client.messages.stream(
            model=_model,
            max_tokens=1024,
            system=full_system,
            messages=messages,
        ) as stream:
            for text in stream.text_stream:
                yield text
    except Exception as e:
        err = str(e)
        if "authentication" in err.lower() or "api_key" in err.lower():
            yield "🔴 **Error de autenticación.** Verifica que tu API key sea válida."
        elif "rate_limit" in err.lower():
            yield "⚠️ **Límite de tasa alcanzado.** Espera unos segundos e inténtalo de nuevo."
        else:
            yield f"🔴 **Error al contactar con Ares AI:** {err}"


def get_quick_analysis(metrics: dict) -> Iterator[str]:
    """Análisis rápido automático del estado del sistema."""
    context = build_system_context(metrics)
    prompt = (
        "Analiza el estado actual del sistema que te comparto y dame un diagnóstico "
        "conciso: qué está bien, qué merece atención y (si hay algo crítico) qué hacer. "
        "Máximo 5 puntos."
    )
    yield from ask_streaming(prompt, [], context)


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _bar(pct: float, width: int = 10) -> str:
    """Barra de progreso ASCII."""
    filled = round(pct / 100 * width)
    empty  = width - filled
    symbol = "█" if pct < 80 else ("▓" if pct < 90 else "░")
    return f"[{'█' * filled}{'░' * empty}]"
