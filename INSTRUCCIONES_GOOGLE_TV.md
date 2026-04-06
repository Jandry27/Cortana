# Instrucciones para conectar Google TV a Cortana

## Requisitos previos

1. **El TV Google TV debe estar encendido**
2. **Ambos dispositivos (PC y TV) deben estar en la misma red WiFi**
3. **Firewall debe permitir comunicación** (puerto 8009 generalmente)

## Pasos para configurar

### Paso 1: Escanear dispositivos
```
>googletv scan
```
Esto buscará todos los dispositivos Google TV/Chromecast en tu red.

### Paso 2: Conectar al TV
```
>googletv connect "Nombre de tu TV"
```
Reemplaza "Nombre de tu TV" con el nombre que aparece en el escaneo.

### Paso 3: Probar control básico
```
>googletv status          # Ver estado
>googletv volume 50       # Ajustar volumen al 50%
>googletv play "URL"      # Reproducir contenido
```

## Comandos disponibles

### Control básico
- `googletv scan` - Buscar dispositivos en la red
- `googletv list` - Listar dispositivos encontrados
- `googletv connect [nombre]` - Conectar a un dispositivo
- `googletv disconnect` - Desconectar del dispositivo actual

### Reproducción
- `googletv play [url/búsqueda]` - Reproducir contenido
- `googletv pause` - Pausar reproducción
- `googletv resume` - Reanudar reproducción
- `googletv stop` - Detener reproducción

### Volumen
- `googletv volume [1-100]` - Ajustar volumen (ej: `googletv volume 75`)
- `googletv mute` - Silenciar
- `googletv unmute` - Quitar silencio

### Información
- `googletv status` - Ver estado actual
- `googletv info` - Ver información del dispositivo
- `googletv help` - Mostrar ayuda completa

## Ejemplos prácticos

### Ejemplo 1: Configuración inicial
```
>googletv scan
>googletv connect "Sala TV"
>googletv volume 60
>googletv status
```

### Ejemplo 2: Reproducir YouTube
```
>googletv play "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
>googletv pause
>googletv resume
>googletv stop
```

### Ejemplo 3: Control por voz (si usas modo voz)
Puedes decir:
- "Cortana, enciende la tele"
- "Cortana, sube el volumen"
- "Cortana, pausa la televisión"

## Solución de problemas

### Problema: No encuentra dispositivos
1. Verifica que el TV esté encendido
2. Asegúrate de que ambos están en la misma red WiFi
3. Intenta reiniciar el TV
4. Verifica que el firewall no bloquee el puerto 8009

### Problema: No se puede conectar
1. Usa `googletv scan` para verificar que el dispositivo aparece
2. Verifica que el nombre sea exacto (sensible a mayúsculas)
3. Intenta reiniciar Cortana

### Problema: No reproduce contenido
1. Asegúrate de estar conectado (`googletv status`)
2. Verifica que la URL sea válida
3. Algunos servicios (Netflix, Prime Video) pueden requerir autenticación adicional

## Notas importantes

- **Primera vez**: Debes usar `googletv scan` y `googletv connect` para configurar
- **Conexión persistente**: Una vez conectado, Cortana mantendrá la conexión hasta que uses `disconnect` o cierres Cortana
- **Múltiples dispositivos**: Puedes cambiar entre dispositivos usando `connect` con diferentes nombres
- **Seguridad**: La comunicación es local (en tu red WiFi), no pasa por internet

## Integración con comandos de voz

Si usas Cortana en modo voz, puedes agregar estos alias en `config/settings.py`:

```python
VOICE_COMMANDS = {
    "enciende la tele": "googletv connect",
    "apaga la tele": "googletv stop",
    "pausa la televisión": "googletv pause",
    "continúa la tele": "googletv resume",
    "sube el volumen": "googletv volume +10",
    "baja el volumen": "googletv volume -10",
}
```

¡Listo! Ahora puedes controlar tu Google TV Indurama con Cortana.