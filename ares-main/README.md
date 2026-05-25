# 🚀 Administrador de Tareas Ares v2.0

**Monitor avanzado de procesos del sistema con asistente de IA integrado**

Aplicación de escritorio profesional para la monitorización, gestión y optimización de procesos del sistema, desarrollada en Python con PyQt6 y potenciada por Claude AI. Compatible con **Windows** y **macOS**.

---

## ✨ Novedades v2.0

### 🤖 Asistente Ares AI
- Asistente inteligente integrado con Claude 3 (Anthropic API)
- Análisis automático de métricas del sistema en tiempo real
- Diagnóstico de cuellos de botella y recomendaciones personalizadas
- Chat conversacional con contexto de sistema persistente
- Sugerencias rápidas contextuales

### 🔔 Sistema de Alertas Inteligentes
- Monitoreo continuo con umbrales configurables
- Alertas por CPU, memoria, disco, GPU y procesos
- Niveles de severidad: info, advertencia, crítico
- Historial persistente de alertas con descarte selectivo
- Deduplicación automática para evitar spam

### 📊 Métricas Avanzadas
- **CPU por núcleo**: barras de uso individual en tiempo real
- **Memoria detallada**: RAM, swap, caché, búfers
- **I/O de disco**: lectura/escritura, estadísticas de particiones
- **Red por interfaz**: tráfico por adaptador de red
- **GPU mejorada**: soporte para NVIDIA, AMD, Intel (con métricas donde disponibles)
- **Puntaje de salud**: evaluación global del sistema 0-100

### ⚙️ Gestión de Procesos Avanzada
- **Árbol de procesos**: terminar procesos y todos sus hijos
- **Control de prioridad**: cambiar nice value (Tiempo Real, Alto, Normal, Bajo)
- **Suspender/reanudar**: pausar procesos sin terminar
- **Exportar a CSV**: lista de procesos con todas las métricas
- **Detalles ampliados**: usuario, memoria VMS/RSS, línea de comandos, hijos

### 🎨 UX/UI Rediseñada
- **Sidebar de navegación**: menú lateral intuitivo con iconos
- **Barra de estado en vivo**: métricas globales siempre visibles
- **Paleta oscura premium**: colores basados en Slate/Cyan/Emerald
- **Tema claro alternativo**: con paleta moderna de azules y verdes
- **Menú contextual**: clic derecho para acciones rápidas en procesos
- **Chat visual**: interfaz moderna de chat para el asistente IA

### 📦 Arquitectura Mejorada
- Capa de datos (repositories) con fuentes nativas del SO
- Capa de servicios con lógica de negocio desacoplada
- Validaciones y manejo de errores robusto
- Testing unitario con pytest
- Separación clara de responsabilidades

---

## 🏗️ Arquitectura de Capas

```
┌──────────────────────────────────────────────────────────┐
│  CAPA DE PRESENTACIÓN  (ui/)                             │
│  main_window.py        — Ventana principal + navegación  │
│  tabs/                 — Pestañas especializadas          │
│  widgets/              — Componentes reutilizables        │
│  styles/               — Temas QSS + paletas             │
├──────────────────────────────────────────────────────────┤
│  CAPA DE SERVICIOS  (core/services/)                     │
│  alerts_service.py     — Monitoreo de umbrales + alertas  │
│  ai_service.py         — Integración Claude API          │
│  process_service.py    — Gestión de procesos             │
│  system_service.py     — Métricas de CPU, RAM, etc       │
│  gpu_service.py        — Detección y uso de GPU          │
│  services_service.py   — Servicios de Windows (admin)    │
├──────────────────────────────────────────────────────────┤
│  CAPA DE DATOS  (core/data/)                             │
│  alerts_repository.py    — Almacén en memoria de alertas  │
│  process_repository.py   — psutil: procesos + prioridad   │
│  system_repository.py    — psutil: CPU, RAM, disco, red   │
│  gpu_repository.py       — nvidia-smi, typeperf, sysinfo  │
│  services_repository.py  — PowerShell: servicios Windows  │
├──────────────────────────────────────────────────────────┤
│  UTILIDADES  (core/utils/)                               │
│  formatters.py — Formateo de valores, traducciones       │
└──────────────────────────────────────────────────────────┘
```

**Principio de dependencia**: cada capa solo importa de la inmediatamente inferior. La UI nunca llama directamente a `core/data/`.

---

## 📱 Pantallas Principales

### 1. **Procesos** ⚡
- Tabla completa de procesos con filtros avanzados (CPU, memoria, estado)
- Menú contextual: finalizar, matar árbol, suspender, cambiar prioridad
- Exportar a CSV
- Iconos nativos del SO
- Auto-refresh pausable

### 2. **Rendimiento** 📊
- Gráficos en tiempo real: CPU, memoria, disco, red, GPU
- Barras de uso por núcleo de CPU
- Selector de unidad de disco y velocidad máxima Wi-Fi
- Puntaje de salud del sistema
- Tarjetas de recursos pulsables

### 3. **Red** 🌐
- Estadísticas de bytes enviados/recibidos (acumulativos)
- Tabla de conexiones IPv4 activas
- Estados de conexión traducidos al español
- Filtrado por tipo y estado

### 4. **Sistema** 🖥️
- Información de hardware: procesador, núcleos, RAM
- Datos del SO: nombre, versión, arquitectura
- Tiempo de actividad y fecha de arranque
- Lista de particiones con uso detallado

### 5. **Servicios** ⚙️ *(solo Windows)*
- Listado de servicios del sistema
- Iniciar/detener servicios (requiere admin)
- Estados traducidos
- Requiere permisos elevados

### 6. **Alertas** 🔔
- Historial de alertas por categoría
- Umbrales configurables por recurso
- Descartar alertas individuales o todas
- Indicador de alertas críticas en el sidebar

### 7. **Ares AI** 🤖
- Chat conversacional con Claude 3
- Análisis automático de sistema
- Contexto persistente de métricas
- Recomendaciones inteligentes
- Sugerencias rápidas contextuales

---

## 🔧 Características Técnicas

### Detección de Recursos
- **GPU**: nvidia-smi (NVIDIA), typeperf (AMD/Intel en Windows), system_profiler (macOS)
- **Red**: psutil con estadísticas por interfaz
- **CPU**: información por núcleo (frecuencia, uso)
- **Memoria**: detalles de swap, caché, búfers

### Alertas Inteligentes
- Deduplicación: evita las misma alerta cada segundo
- Umbrales configurables en tiempo real
- Niveles de severidad con colores
- Almacén en memoria con límite de 200 alertas

### IA (Claude API)
- Requiere API key gratuita o de pago de Anthropic
- Modelo: Claude 3 Sonnet (modelo por defecto optimizado)
- Contexto: métricas actuales en cada consulta
- Rate limiting: respeta límites de API

### Rendimiento
- Timer de actualización: 1-2 segundos (configurable)
- Gráficos con pyqtgraph (optimizados para 60+ FPS)
- Máximo 60 puntos en historial por métrica
- Threading para operaciones no-bloqueantes

---

## 📋 Requisitos

- **Sistema operativo**: Windows 10+ o macOS 10.14+
- **Python**: 3.10 o superior
- **GPU opcional**: NVIDIA CUDA compatible para métricas en tiempo real
- **Permisos**: algunos datos requieren permisos elevados en Windows

## 🚀 Instalación Rápida

### Windows (PowerShell como Administrador)
```powershell
git clone https://github.com/tu-usuario/administrador-tareas-ares.git
cd administrador-tareas-ares
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

### macOS / Linux (Terminal)
```bash
git clone https://github.com/tu-usuario/administrador-tareas-ares.git
cd administrador-tareas-ares
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

---

## 🔑 Configuración de Ares AI

1. Obtén una API key gratuita en https://console.anthropic.com
2. Abre **Aplicación → Configurar API key (Ares AI)**
3. Pega tu clave y guarda
4. ¡Listo! Usa el tab **Ares AI** para interactuar con el asistente

---

## 🧪 Desarrollo y Pruebas

### Instalar dependencias de desarrollo
```bash
pip install -r requirements-dev.txt
```

### Ejecutar tests
```bash
pytest
# O con salida detallada:
pytest -v
```

### Verificar estilo de código
```bash
ruff check .
black --check .
```

### Ejecutar con debug
```bash
python main.py
# Verifica la consola para mensajes de error
```

---

## 📊 Estructura del Proyecto

```
administrador-tareas-ares/
├── main.py                          # Punto de entrada
├── requirements.txt                 # Dependencias de producción
├── requirements-dev.txt             # Dependencias de desarrollo
├── pytest.ini                       # Configuración de tests
├── README.md                        # Este archivo
│
├── core/                            # Lógica de negocio
│   ├── __init__.py
│   ├── data/                        # Capa de datos
│   │   ├── alerts_repository.py
│   │   ├── process_repository.py
│   │   ├── system_repository.py
│   │   ├── gpu_repository.py
│   │   └── services_repository.py
│   ├── services/                    # Capa de servicios
│   │   ├── alerts_service.py
│   │   ├── ai_service.py
│   │   ├── process_service.py
│   │   ├── system_service.py
│   │   ├── gpu_service.py
│   │   └── services_service.py
│   └── utils/                       # Utilidades
│       └── formatters.py
│
├── ui/                              # Interfaz gráfica (PyQt6)
│   ├── __init__.py
│   ├── main_window.py               # Ventana principal
│   ├── tabs/                        # Pestañas especializadas
│   │   ├── processes_tab.py
│   │   ├── performance_tab.py
│   │   ├── network_tab.py
│   │   ├── system_tab.py
│   │   ├── services_tab.py
│   │   ├── alerts_tab.py
│   │   └── ai_tab.py
│   ├── widgets/                     # Componentes reutilizables
│   │   ├── resource_card.py
│   │   └── process_icon.py
│   └── styles/                      # Temas y paletas
│       ├── theme.py
│       └── performance_palette.py
│
├── resources/                       # Archivos de tema QSS
│   ├── style.qss                    # Tema claro
│   └── style_dark.qss               # Tema oscuro
│
└── tests/                           # Suite de pruebas
    ├── test_formatters.py
    ├── test_process_service.py
    ├── test_system_service.py
    ├── test_alerts_service.py
    └── test_ai_service.py
```

---

## 🎨 Personalización

### Cambiar tema
- **Aplicación → Apariencia → Modo claro/oscuro**
- La preferencia se guarda automáticamente

### Configurar umbrales de alertas
- Ve a **Alertas**
- Ajusta los umbrales para CPU, memoria, disco, GPU
- Presiona **Aplicar umbrales**

### Cambiar velocidad de actualización
- Modifica `self._timer.start(1000)` en las pestañas (tiempo en ms)
- O configura desde la UI si añades ese control

---

## 🐛 Solución de Problemas

| Síntoma | Causa | Solución |
|---------|-------|----------|
| **No se muestra GPU** | GPU no detectada o drivers desactualizados | Instala drivers NVIDIA/AMD actualizados |
| **Error "Access Denied" en procesos** | Permisos insuficientes | Ejecuta como Administrador (Windows) o con sudo (Linux) |
| **Ares AI no responde** | API key no configurada o inválida | Ve a *Aplicación → Configurar API key* |
| **CPU por núcleo no se actualiza** | Sistema con <2 núcleos o error de psutil | Verifica `psutil.cpu_count()` |
| **Servicios no aparecen** | Solo disponible en Windows | Ejecuta en Windows y como Administrador |
| **Las gráficas se conguelan** | Sistema muy cargado o RAM limitada | Cierra otras aplicaciones |

### Logs de debug
```bash
# En Linux/macOS, ejecuta en terminal para ver errores
python main.py 2>&1 | tee ares.log

# En Windows PowerShell
python main.py | Tee-Object -FilePath ares.log
```

---

## 📈 Mejoras Futuras (Roadmap)

- [ ] Exportación de datos a JSON/Excel
- [ ] Historial persistente de alertas (DB SQLite)
- [ ] Notificaciones del sistema (Windows/macOS)
- [ ] Gráficos más interactivos (zoom, scroll)
- [ ] Soporte para Linux (UI parcial)
- [ ] Integración con webhooks (Discord, Slack)
- [ ] Modo de monitoreo en segundo plano
- [ ] Estadísticas comparativas (ayer, última semana)
- [ ] Plugin system para extensiones
- [ ] Versión portable sin instalación

---

## 📄 Licencia

**MIT License** — Código abierto y libre de uso, sin restricciones comerciales.

---

## 🙏 Contribuciones

Las contribuciones son bienvenidas. Por favor:
1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/MiCaracteristica`)
3. Haz commit de tus cambios (`git commit -am 'Añade MiCaracteristica'`)
4. Push a la rama (`git push origin feature/MiCaracteristica`)
5. Abre un Pull Request

---

## 📞 Contacto y Soporte

- **Issues**: Reporta bugs en GitHub Issues
- **Discusiones**: Sugiere ideas en GitHub Discussions
- **Email**: (tu-email@example.com)

---

## 🌟 Créditos

- **PyQt6**: Framework de interfaz gráfica
- **psutil**: Acceso a métricas del sistema
- **pyqtgraph**: Gráficos en tiempo real
- **Claude 3 (Anthropic)**: Asistente de IA

---

**Ares v2.0** — Potencia tu productividad. Controla tu sistema. 🚀
