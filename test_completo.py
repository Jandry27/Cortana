"""
Test completo de Cortana — ejecuta todos los módulos sin necesidad de teclado.
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

from colorama import init, Fore, Style
init(autoreset=True)

PASS = f"{Fore.GREEN}[OK]{Style.RESET_ALL}"
FAIL = f"{Fore.RED}[ERROR]{Style.RESET_ALL}"

resultados = []

def test(nombre, func):
    try:
        func()
        print(f"{PASS} {nombre}")
        resultados.append((nombre, True, ""))
    except Exception as e:
        print(f"{FAIL} {nombre}: {e}")
        resultados.append((nombre, False, str(e)))

# ========== TEST 1: Voz (edge-tts + pygame) ==========
def t_voz():
    from modules.voice import hablar
    hablar("Prueba de voz. Sistema operativo, Jefe.")

# ========== TEST 2: Manos (control SO) ==========
def t_manos():
    from modules.hands import detectar_intencion, info_sistema
    cpu = info_sistema("cpu")
    assert "CPU" in cpu or "%" in cpu, f"CPU info inesperada: {cpu}"
    ram = info_sistema("ram")
    assert "RAM" in ram, f"RAM info inesperada: {ram}"
    ok, res = detectar_intencion("uso de ram")
    assert ok, "No detectó 'uso de ram'"

# ========== TEST 3: Plugins Jarvis — carga ==========
def t_jarvis_load():
    from modules.jarvis_bridge import JarvisBridge
    jb = JarvisBridge()
    jb._cargar_plugins()
    plugins = jb.listar_plugins()
    assert len(plugins) > 50, f"Solo {len(plugins)} plugins cargados"
    print(f"  → {len(plugins)} plugins disponibles")

# ========== TEST 4: Plugins clave disponibles ==========
def t_plugin_dice():
    from modules.jarvis_bridge import JarvisBridge
    jb = JarvisBridge()
    jb._cargar_plugins()
    # Verificar plugins clave del mapa de intenciones
    clave = ["coin", "fact", "calculate", "clock", "ip", "battery", "qr", "news", "wiki"]
    encontrados = [p for p in clave if p in jb._plugins]
    faltantes = [p for p in clave if p not in jb._plugins]
    print(f"  -> Plugins clave encontrados: {encontrados}")
    if faltantes:
        print(f"  -> Faltantes: {faltantes}")
    assert len(encontrados) >= 5, f"Solo {len(encontrados)}/9 plugins clave disponibles"

# ========== TEST 5: Plugin calculate (calculadora) ==========
def t_plugin_calc():
    from modules.jarvis_bridge import JarvisBridge
    jb = JarvisBridge()
    jb._cargar_plugins()
    assert "calculate" in jb._plugins, f"Plugin 'calculate' no encontrado. Disponibles: {[k for k in jb._plugins.keys() if 'calc' in k or 'eval' in k]}"
    # calculate requiere input interactivo, solo verificamos existencia

# ========== TEST 6: Detección de intención Jarvis ==========
def t_deteccion():
    from main import detectar_plugin_jarvis
    encontrado, plugin, args = detectar_plugin_jarvis("cuéntame un chiste")
    assert encontrado, "No detectó intención de chiste"
    assert plugin in ["joke", "dadjoke", "chuck", "get_joke", "dad"], f"Plugin erróneo: {plugin}"
    print(f"  -> Chiste: plugin='{plugin}'")
    encontrado2, plugin2, _ = detectar_plugin_jarvis("mi ip")
    assert encontrado2, "No detectó intención IP"
    print(f"  -> IP: plugin='{plugin2}'")
    encontrado3, plugin3, _ = detectar_plugin_jarvis("dato curioso")
    assert encontrado3, "No detectó intención dato curioso"
    print(f"  -> Dato curioso: plugin='{plugin3}'")
    encontrado4, plugin4, _ = detectar_plugin_jarvis("noticias")
    assert encontrado4, "No detectó intención noticias"
    print(f"  -> Noticias: plugin='{plugin4}'")
    print(f"  -> 4/4 intenciones detectadas correctamente")

# ========== TEST 7: Cerebro LLM (sin servidor — manejo de error) ==========
def t_cerebro_sin_servidor():
    from modules.brain import pensar
    respuesta = pensar("¿Cuánto es 2+2?")
    # Con o sin LLM, debe retornar algo (aunque sea el mensaje de error de Cortana)
    assert isinstance(respuesta, str) and len(respuesta) > 5, "Respuesta vacía"
    print(f"  → LLM respondió: {respuesta[:80]}...")

# ========== TEST 8: Whisper disponible ==========
def t_whisper():
    import whisper
    # Solo verificar que se puede importar (no cargamos el modelo en test)
    assert hasattr(whisper, "load_model"), "Whisper no tiene load_model"

# ========== Ejecutar todos ==========
print(f"\n{Fore.CYAN}{'='*50}")
print(f"  TEST COMPLETO DE CORTANA v2.0")
print(f"{'='*50}{Style.RESET_ALL}\n")

test("Módulo de VOZ (edge-tts + pygame)",    t_voz)
test("Módulo MANOS (control SO)",            t_manos)
test("Motor Jarvis — carga de plugins",      t_jarvis_load)
test("Plugin dice disponible",               t_plugin_dice)
test("Plugin evaluator (calculadora)",       t_plugin_calc)
test("Detección de intención Jarvis",        t_deteccion)
test("Cerebro LLM (manejo sin servidor)",    t_cerebro_sin_servidor)
test("Whisper STT importable",               t_whisper)

# ========== Resumen ==========
print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
pasados = sum(1 for _, ok, _ in resultados if ok)
total = len(resultados)
color = Fore.GREEN if pasados == total else Fore.YELLOW
print(f"{color}Resultado: {pasados}/{total} tests pasados{Style.RESET_ALL}")

fallos = [(n, e) for n, ok, e in resultados if not ok]
if fallos:
    print(f"\n{Fore.RED}Fallos:{Style.RESET_ALL}")
    for nombre, err in fallos:
        print(f"  - {nombre}: {err}")
print()
