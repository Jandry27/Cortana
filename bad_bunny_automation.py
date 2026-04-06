import asyncio
import sys
import os

# Añadir ruta de usuario al path para asegurar que encuentre playwright
user_site_packages = r"C:\Users\PC\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages"
if user_site_packages not in sys.path:
    sys.path.insert(0, user_site_packages)

async def buscar_y_reproducir_bad_bunny():
    print("Iniciando automatización de YouTube para Bad Bunny...")
    
    try:
        from playwright.async_api import async_playwright
        
        async with async_playwright() as p:
            # Abrir navegador visible
            print("Abriendo navegador Chrome...")
            browser = await p.chromium.launch(
                headless=False,
                slow_mo=100,  # Más lento para ver mejor
                args=['--start-maximized']
            )
            
            context = await browser.new_context(
                viewport={'width': 1280, 'height': 800},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            page = await context.new_page()
            
            try:
                # Paso 1: Ir a YouTube
                print("Navegando a YouTube...")
                await page.goto("https://www.youtube.com", wait_until='networkidle')
                await asyncio.sleep(2)
                
                # Paso 2: Buscar Bad Bunny
                print("Buscando 'Bad Bunny'...")
                
                # Esperar y hacer clic en la barra de búsqueda
                search_box = await page.wait_for_selector('input[name="search_query"]', timeout=10000)
                await search_box.click()
                await search_box.fill("Bad Bunny")
                await search_box.press("Enter")
                
                # Esperar resultados
                await page.wait_for_load_state('networkidle')
                await asyncio.sleep(3)
                
                # Paso 3: Seleccionar el primer video
                print("Seleccionando primer video...")
                
                # Esperar videos
                await page.wait_for_selector('ytd-video-renderer', timeout=15000)
                
                # Obtener primer video
                videos = await page.query_selector_all('ytd-video-renderer')
                
                if len(videos) > 0:
                    print(f"Encontrados {len(videos)} videos. Haciendo clic en el primero...")
                    await videos[0].click()
                    
                    # Esperar reproductor
                    await page.wait_for_selector('#movie_player', timeout=15000)
                    await asyncio.sleep(3)
                    
                    # Hacer clic en el reproductor por si hay overlay
                    try:
                        player_area = await page.query_selector('.html5-video-player')
                        if player_area:
                            await player_area.click()
                            print("Clic en área del reproductor")
                    except:
                        pass
                    
                    # Esperar reproducción
                    await asyncio.sleep(5)
                    
                    # Obtener título
                    try:
                        title_elem = await page.query_selector('h1.ytd-watch-metadata yt-formatted-string')
                        if title_elem:
                            title = await title_elem.text_content()
                            print(f"🎵 Reproduciendo: {title}")
                        else:
                            print("🎵 Video de Bad Bunny en reproducción")
                    except:
                        print("🎵 Video reproduciéndose")
                    
                    print("\n✅ Automatización completada exitosamente!")
                    print("El navegador permanecerá abierto con el video de Bad Bunny.")
                    
                else:
                    print("❌ No se encontraron videos")
                    
            except Exception as e:
                print(f"❌ Error durante la navegación: {e}")
                import traceback
                traceback.print_exc()
                
            # Mantener navegador abierto
            print("\nPresiona Ctrl+C en esta ventana para cerrar el navegador cuando termines.")
            
            try:
                # Mantener el script corriendo
                while True:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                print("\nCerrando navegador...")
                await browser.close()
                
    except ImportError as e:
        print(f"❌ Error importando Playwright: {e}")
        print("Asegúrate de que Playwright esté instalado: pip install playwright")
        print("Y los navegadores: playwright install chromium")
    except Exception as e:
        print(f"❌ Error general: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 50)
    print("AUTOMATIZACIÓN DE YOUTUBE - BAD BUNNY")
    print("=" * 50)
    asyncio.run(buscar_y_reproducir_bad_bunny())