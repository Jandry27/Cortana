# ============================================================
# CORTANA JARVIS - modules/dream.py
# Sistema de Consolidación de Memoria (Auto-Dream) v2.0
# Porteado del Dream System de Claurst — 4 fases
# ============================================================
# Fases:
#   1. ORIENT  — Leer memorias existentes + tópicos
#   2. GATHER  — Recoger nueva información de la conversación
#   3. CONSOLIDATE — Escribir/actualizar memorias, normalizar fechas
#   4. PRUNE   — Mantener MEMORY.md bajo límites, eliminar contradicciones
# ============================================================

import os
import time
import logging
import threading
from datetime import datetime
from config.settings import (
    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL,
    MEMORY_FILE, DREAM_MIN_SESSIONS, DREAM_MIN_HOURS,
    DREAM_MAX_LINES, DREAM_MAX_KB
)
from openai import OpenAI
from modules.state import CortanaState

logger = logging.getLogger("cortana.dream")

# Lock para prevenir sueños simultáneos
_dream_lock = threading.Lock()


def cargar_memoria_persistente() -> str:
    """Retorna el contenido de la memoria a largo plazo."""
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
            return f.read()
    return "No hay memorias previas registradas."


def _verificar_gate() -> tuple:
    """
    Three-Gate Trigger: verifica si se cumplen las condiciones para soñar.
    
    Returns:
        (should_dream: bool, reason: str)
    """
    # Gate 1: ¿Han pasado suficientes horas desde el último sueño?
    if CortanaState.last_dream_time > 0:
        horas_transcurridas = (time.time() - CortanaState.last_dream_time) / 3600
        if horas_transcurridas < DREAM_MIN_HOURS:
            return False, f"Solo han pasado {horas_transcurridas:.1f}h (mínimo: {DREAM_MIN_HOURS}h)"

    # Gate 2: ¿Ha habido suficientes sesiones?
    if CortanaState.session_count < DREAM_MIN_SESSIONS:
        return False, f"Solo {CortanaState.session_count} sesiones (mínimo: {DREAM_MIN_SESSIONS})"

    # Gate 3: ¿No hay otro sueño en curso?
    if CortanaState.is_dreaming:
        return False, "Ya hay un sueño en curso"

    return True, "Condiciones cumplidas"


def run_auto_dream():
    """
    Fase de Sueño v2.0: Dream System de 4 fases.
    
    Lee el historial de conversación actual, lo analiza con el LLM,
    y consolida la información importante en MEMORY.md.
    """
    from modules.brain import _historial

    # Evitar soñar si no ha pasado nada (menos de 4 mensajes además del system)
    if len(_historial) < 5:
        return

    # Verificar las 3 puertas
    should_dream, reason = _verificar_gate()
    if not should_dream:
        logger.info(f"Dream descartado: {reason}")
        return

    # Lock para prevenir sueños simultáneos
    if not _dream_lock.acquire(blocking=False):
        logger.info("Dream descartado: otro sueño en curso")
        return

    try:
        CortanaState.is_dreaming = True
        print("\n[Cortana-Dream] 🌙 Iniciando fase REM — consolidación de memoria...")

        _cliente = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)

        # ============================================================
        # FASE 1: ORIENT — Leer estado actual
        # ============================================================
        memoria_vieja = cargar_memoria_persistente()
        lineas_viejas = memoria_vieja.count('\n')
        size_kb = len(memoria_vieja.encode('utf-8')) / 1024

        logger.info(f"Dream Fase 1 (Orient): {lineas_viejas} líneas, {size_kb:.1f}KB")

        # ============================================================
        # FASE 2: GATHER — Recoger información de la conversación
        # ============================================================
        # Extraer solo mensajes relevantes (no tool results masivos)
        chat_reciente = ""
        for msg in _historial:
            if isinstance(msg, dict):
                role = msg.get("role", "")
                content = msg.get("content", "")
            else:
                role = getattr(msg, "role", "")
                content = getattr(msg, "content", "") or ""

            if role == "system":
                continue
            if role == "tool":
                # Solo incluir resultados cortos de herramientas
                if isinstance(content, str) and len(content) > 500:
                    content = content[:200] + "... [truncado]"
                continue

            if isinstance(content, str) and content.strip():
                label = "USUARIO" if role == "user" else "CORTANA"
                chat_reciente += f"[{label}]: {content}\n\n"

        # Limitar tamaño del chat a analizar
        if len(chat_reciente) > 10000:
            chat_reciente = chat_reciente[:10000] + "\n... [conversación truncada]"

        # ============================================================
        # FASE 3: CONSOLIDATE — Generar nuevas memorias
        # ============================================================
        fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M")

        prompt = f"""Eres el sistema de consolidación de memoria de Cortana (una IA asistente de programación).
Tu trabajo es mantener el archivo MEMORY.md actualizado con información útil a largo plazo.

FECHA ACTUAL: {fecha_actual}

REGLAS:
1. Identifica QUÉ le gusta al usuario, QUÉ han programado, y hechos útiles a largo plazo
2. Convierte fechas relativas ("ayer", "hace 2 días") a fechas absolutas usando la fecha actual
3. Combina la información nueva con las memorias existentes sin duplicar
4. Elimina información contradictoria (la más nueva tiene prioridad)
5. Mantén el formato Markdown con viñetas y secciones claras
6. MÁXIMO {DREAM_MAX_LINES} líneas — si necesitas más espacio, resume las entradas más viejas
7. Incluye secciones como: Preferencias, Proyectos, Técnico, Historial

[MEMORIA EXISTENTE ({lineas_viejas} líneas, {size_kb:.1f}KB)]:
{memoria_vieja}

[CONVERSACIÓN RECIENTE]:
{chat_reciente}

Escribe SOLO el nuevo contenido para MEMORY.md. Sin introducciones ni explicaciones. Formato Markdown con viñetas."""

        try:
            respuesta = _cliente.chat.completions.create(
                model=LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=3000,
            )
            nueva_memoria = respuesta.choices[0].message.content.strip()

            # ============================================================
            # FASE 4: PRUNE — Verificar límites
            # ============================================================
            lineas_nuevas = nueva_memoria.count('\n')
            size_nueva = len(nueva_memoria.encode('utf-8')) / 1024

            if lineas_nuevas > DREAM_MAX_LINES:
                logger.warning(f"Dream: memoria nueva excede límite ({lineas_nuevas} > {DREAM_MAX_LINES} líneas). Podando...")
                lines = nueva_memoria.splitlines()
                nueva_memoria = '\n'.join(lines[:DREAM_MAX_LINES])

            if size_nueva > DREAM_MAX_KB:
                logger.warning(f"Dream: memoria nueva excede límite ({size_nueva:.1f}KB > {DREAM_MAX_KB}KB). Truncando...")
                max_chars = DREAM_MAX_KB * 1024
                nueva_memoria = nueva_memoria[:int(max_chars)]

            # Guardar
            with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
                f.write(nueva_memoria)

            CortanaState.last_dream_time = time.time()
            CortanaState.session_count = 0

            logger.info(f"Dream completado: {lineas_nuevas} líneas, {size_nueva:.1f}KB")
            print(f"[Cortana-Dream] ✅ Sueño finalizado. Memorias consolidadas ({lineas_nuevas} líneas, {size_nueva:.1f}KB)\n")

        except Exception as e:
            logger.error(f"Error en Dream Fase 3 (Consolidate): {e}")
            print(f"[Cortana-Dream] ❌ Error de consolidación: {e}")

    finally:
        CortanaState.is_dreaming = False
        _dream_lock.release()


def dream_background():
    """Lanza el dream en un hilo de fondo para no bloquear la conversación."""
    thread = threading.Thread(target=run_auto_dream, daemon=True)
    thread.start()
