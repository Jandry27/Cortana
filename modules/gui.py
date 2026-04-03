# ============================================================
# CORTANA JARVIS - modules/gui.py
# Módulo de Interfaz Gráfica Avanzada (C.O.R.A v2)
# ============================================================

import pygame
import math
import time
import random
import sys
from modules.state import CortanaState

# Colores - Tema "C.O.R.A" (Blanco y Azules)
COLOR_FONDO = (255, 255, 255)
COLOR_TEXTO = (0, 100, 220)

COLOR_NUCLEO = (0, 220, 255, 255)
COLOR_ONDA_1 = (0, 130, 255, 180)
COLOR_ONDA_2 = (0, 200, 255, 150)
COLOR_ONDA_3 = (0, 100, 255, 200)

class Particle:
    def __init__(self, base_distance: float, angle: float, speed: float, size: int):
        self.base_distance = base_distance
        self.angle = angle
        self.speed = speed
        self.size = size
        self.current_distance = base_distance

class CortanaGUI:
    def __init__(self, width=900, height=700):
        if not pygame.get_init():
            pygame.init()
            
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("C.O.R.A. Virtual Assistant")
        self.clock = pygame.time.Clock()
        self.running = False
        
        # Inicializar fuentes
        pygame.font.init()
        # Intentar usar una fuente limpia como Segoe UI o Arial
        self.font = pygame.font.SysFont("segoeui", 26, bold=False)
        
        # Generar Enjambre de Partículas (Mil partículas para look denso)
        self.num_particles = 1200
        self.particles = []
        for _ in range(self.num_particles):
            # Distribución para tener muchas en el centro, y menos en los bordes
            dist = max(10, random.gauss(150, 80)) 
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(0.1, 0.8)
            # El tamaño depende un poco de la distancia (las más lejanas son más peques)
            size = random.choice([1, 1, 2, 2, 3]) if dist < 120 else random.choice([1, 1, 2])
            
            self.particles.append(Particle(dist, angle, speed, size))

    def _draw_wavy_ring(self, surface, center_x, center_y, base_r, amplitude, freq, color, time_t, phase_offset=0, thickness=3):
        """Dibuja un anillo orgánico ondeante y complejo simulando el borde luminoso"""
        points = []
        # Calcular los puntos del círculo ondulado
        num_segments = 120
        for i in range(num_segments + 1):
            angle = (i / num_segments) * math.pi * 2
            # La deformación es una suma de senos para que parezca irregular y fluida
            deform = math.sin(angle * freq + time_t * 3 + phase_offset) * amplitude
            deform += math.cos(angle * (freq * 0.5) - time_t * 2) * (amplitude * 0.5)
            
            r = base_r + deform
            x = center_x + math.cos(angle) * r
            y = center_y + math.sin(angle) * r
            points.append((x, y))
            
        # Dibujar líneas (hacemos un truco dibujando la línea varias veces con pequeño offset para el grosor semi-anti-aliasing)
        for offset in range(thickness):
            offset_points = [(p[0]+(offset*0.3), p[1]+(offset*0.3)) for p in points]
            pygame.draw.aalines(surface, color, True, offset_points)

    def draw_cora(self, is_speaking: bool, is_listening: bool, is_thinking: bool):
        center_x = self.width // 2
        center_y = self.height // 2 - 20 # Un poco más arriba para dejar espacio al texto
        t = time.time()
        
        # ==== LÓGICA DE ESTADOS ====
        # Definimos multiplicadores de estado para deformar la UI matemáticamente
        ring_base_radius = 180
        ring_amplitude = 10
        particle_rotation_speed = 1.0
        particle_expansion = 1.0
        
        if is_speaking:
            # Estado "Hablando" (Mucha energía, ondas grandes)
            ring_base_radius = 190 + math.sin(t * 15) * 15
            ring_amplitude = 30 + math.sin(t * 5) * 10
            particle_rotation_speed = 2.5
            particle_expansion = 1.2 + math.sin(t * 8) * 0.1
        elif is_thinking:
            # Estado "Pensando/Procesando" (Concentrado, gira rápido pero ondas contenidas)
            ring_base_radius = 170 + math.sin(t * 2) * 5
            ring_amplitude = 15
            particle_rotation_speed = 4.0
            particle_expansion = 0.9
        elif is_listening:
            # Estado "Escuchando" (Atención, anillo contraído, suave)
            ring_base_radius = 160 + math.sin(t * 3) * 5
            ring_amplitude = 5
            particle_rotation_speed = 0.5
            particle_expansion = 0.8
        else:
            # Estado "Inactivo/Esperando" (Lento, respiración natural)
            ring_base_radius = 180 + math.sin(t * 1.5) * 8
            ring_amplitude = 12
            particle_rotation_speed = 0.8
            particle_expansion = 1.0

        # Crear capa con soporte transparente para la magia brillante
        glow_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        glow_surface.fill((0, 0, 0, 0))

        # 1. Dibujar Centro Brillante (Núcleo denso)
        core_radius = 15 + math.sin(t * 5) * 3 if is_speaking else 10 + math.sin(t * 2) * 2
        pygame.draw.circle(glow_surface, (0, 200, 255, 100), (center_x, center_y), core_radius * 3)
        pygame.draw.circle(glow_surface, (0, 255, 255, 255), (center_x, center_y), core_radius)

        # 2. Dibujar Anillos Ondeantes Exteriores (El Borde Azul denso de la imagen)
        self._draw_wavy_ring(glow_surface, center_x, center_y, ring_base_radius, ring_amplitude, 6, COLOR_ONDA_1, t, 0, 4)
        self._draw_wavy_ring(glow_surface, center_x, center_y, ring_base_radius - 5, ring_amplitude * 0.8, 8, COLOR_ONDA_2, t, math.pi, 3)
        self._draw_wavy_ring(glow_surface, center_x, center_y, ring_base_radius + 8, ring_amplitude * 1.2, 5, COLOR_ONDA_3, t, math.pi/2, 2)

        # 3. Dibujar Enjambre de Partículas
        for p in self.particles:
            # Mover la partícula lentamente en el tiempo
            current_angle = p.angle + (t * p.speed * particle_rotation_speed * 0.2)
            
            # Dinámica orgánica: la partícula fluctúa sobre su propia distancia
            dist_fluctuation = math.sin(t * p.speed * 3 + p.angle) * 15
            
            # Distancia real controlada por el estado actual de Cortana
            actual_dist = (p.base_distance + dist_fluctuation) * particle_expansion
            
            x = center_x + math.cos(current_angle) * actual_dist
            y = center_y + math.sin(current_angle) * actual_dist
            
            # Opacidad basada en la distancia para fundirse (fade out)
            alpha = max(50, 255 - int((actual_dist / (ring_base_radius * 1.5)) * 255))
            alpha = min(255, alpha)
            
            color_particula = (0, 120 + (p.speed * 100), 255, alpha)
            
            pygame.draw.circle(glow_surface, color_particula, (int(x), int(y)), p.size)

        # Planchar la capa Alpha encima de la pantalla blanca
        self.screen.blit(glow_surface, (0, 0))
        
        # 4. Dibujar el Texto Dinámico (Inferior)
        texto = CortanaState.status_text
        text_surface = self.font.render(texto, True, COLOR_TEXTO)
        text_rect = text_surface.get_rect(center=(center_x, self.height - 60))
        self.screen.blit(text_surface, text_rect)

    def run(self):
        """Inicia el bucle principal de la interfaz gráfica a 60 FPS."""
        self.running = True
        
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    print("\n[Sistema] Cerrando la interfaz...")
                    pygame.quit()
                    sys.exit(0)
            
            self.screen.fill(COLOR_FONDO)
            
            # Determinar el Override si el mixer está andando (porque hablar bloquea algunos estados rápidos)
            is_speaking_mixer = False
            try:
                if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                    is_speaking_mixer = True
                    CortanaState.status_text = "Hablando..."
            except Exception:
                pass

            # Dibujar la magia
            self.draw_cora(
                is_speaking=CortanaState.is_speaking or is_speaking_mixer, 
                is_listening=CortanaState.is_listening, 
                is_thinking=CortanaState.is_thinking
            )
            
            pygame.display.flip()
            self.clock.tick(60)

if __name__ == "__main__":
    # Test independiente de la UI pura
    gui = CortanaGUI()
    # Simular estados
    # CortanaState.is_speaking = True 
    gui.run()
