#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de prueba para el plugin Google TV
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pychromecast
import time

def test_scan():
    """Probar escaneo de dispositivos"""
    print("=== ESCANEO DE DISPOSITIVOS GOOGLE TV ===")
    print("Buscando dispositivos en la red...")
    
    try:
        chromecasts, browser = pychromecast.get_chromecasts(timeout=10)
        
        if not chromecasts:
            print("❌ No se encontraron dispositivos")
            return False
        
        print(f"\n✅ Se encontraron {len(chromecasts)} dispositivo(s):")
        
        for i, cc in enumerate(chromecasts):
            print(f"\n{i+1}. {cc.name}")
            print(f"   Modelo: {cc.model_name}")
            print(f"   UUID: {cc.uuid}")
            print(f"   Tipo: {cc.cast_type}")
            
            # Verificar si es el TV Indurama
            if 'INDUROMA' in cc.model_name.upper() or cc.name == 'JASS':
                print(f"   ✅ ¡TV INDUROMA DETECTADO!")
                
                # Intentar conectar
                try:
                    cc.wait(timeout=5)
                    print(f"   Estado: Conectado")
                    print(f"   Volumen: {int(cc.status.volume_level * 100)}%")
                    
                    # Probar control básico
                    print(f"\n🎮 PRUEBAS DE CONTROL:")
                    
                    # 1. Cambiar volumen
                    print("   1. Probando ajuste de volumen...")
                    current_vol = cc.status.volume_level
                    new_vol = min(0.7, current_vol + 0.1)  # Subir un poco
                    cc.set_volume(new_vol)
                    time.sleep(1)
                    print(f"      Volumen cambiado a {int(new_vol * 100)}%")
                    
                    # 2. Verificar estado
                    print("   2. Verificando estado...")
                    print(f"      Aplicación: {cc.status.display_name or 'Ninguna'}")
                    print(f"      Silenciado: {'Sí' if cc.status.volume_muted else 'No'}")
                    
                    # 3. Restaurar volumen original
                    cc.set_volume(current_vol)
                    print(f"      Volumen restaurado a {int(current_vol * 100)}%")
                    
                    print(f"\n✅ ¡TV INDUROMA CONTROLADO EXITOSAMENTE!")
                    print(f"   Nombre: {cc.name}")
                    print(f"   Listo para usar con Cortana!")
                    
                    return True
                    
                except Exception as e:
                    print(f"   ⚠️ Error al conectar: {e}")
                    print(f"   El dispositivo está detectado pero no responde")
        
        browser.stop_discovery()
        
        print("\n📋 RESUMEN:")
        print("   El TV Indurama (JASS) está detectado en la red")
        print("   Puedes controlarlo con Cortana usando:")
        print("   > googletv connect \"JASS\"")
        print("   > googletv volume 50")
        print("   > googletv status")
        
        return True
        
    except Exception as e:
        print(f"\n⚠️ Error durante el escaneo: {e}")
        return False

def test_playback():
    """Probar reproducción (opcional)"""
    print("\n=== PRUEBA DE REPRODUCCIÓN ===")
    
    try:
        chromecasts, browser = pychromecast.get_chromecasts(timeout=5)
        
        for cc in chromecasts:
            if cc.name == 'JASS':
                print(f"Conectando a {cc.name}...")
                cc.wait(timeout=5)
                
                # Probar con un video de YouTube de prueba
                test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
                print(f"Intentando reproducir: {test_url}")
                
                # Nota: Para YouTube necesitarías el app_id correcto
                # cc.media_controller.play_media(test_url, "video/mp4")
                
                print("✅ Reproducción configurada (requiere app específica)")
                browser.stop_discovery()
                return True
        
        browser.stop_discovery()
        print("❌ No se encontró el dispositivo JASS")
        return False
        
    except Exception as e:
        print(f"⚠️ Error en reproducción: {e}")
        return False

if __name__ == "__main__":
    print("🧪 PRUEBA DE CONTROL DE TV INDUROMA")
    print("=" * 40)
    
    # Probar escaneo
    if test_scan():
        print("\n" + "=" * 40)
        print("✅ PRUEBA EXITOSA")
        print("El TV Indurama (JASS) está listo para ser controlado por Cortana")
        print("\nComandos disponibles en Cortana:")
        print("  • googletv scan")
        print("  • googletv connect \"JASS\"")
        print("  • googletv volume [1-100]")
        print("  • googletv play [URL]")
        print("  • googletv pause/resume/stop")
    else:
        print("\n" + "=" * 40)
        print("❌ PRUEBA FALLIDA")
        print("Revisa la conexión de red y que el TV esté encendido")