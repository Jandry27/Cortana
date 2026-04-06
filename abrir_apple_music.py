import webbrowser
import sys

def abrir_apple_music_playlist(playlist_nombre="TODO"):
    """Abre Apple Music web y busca una playlist específica"""
    
    # URL base de Apple Music
    base_url = "https://music.apple.com"
    
    # Si es la playlist TODO, buscaremos playlists populares de TODO
    if playlist_nombre.upper() == "TODO":
        # URL de una playlist popular de TODO (tareas/productividad)
        # Apple Music tiene playlists como "Focus", "Work", "Study", etc.
        # Usaremos una playlist de enfoque/productividad
        playlist_url = "https://music.apple.com/us/playlist/focus/pl.5ee833eb4c294c8bb7c273b2a43f9d6c"
    else:
        # Para otras playlists, hacemos búsqueda
        playlist_url = f"{base_url}/search?term={playlist_nombre}%20playlist"
    
    print(f"Abriendo Apple Music: {playlist_url}")
    webbrowser.open(playlist_url)
    return True

if __name__ == "__main__":
    playlist = sys.argv[1] if len(sys.argv) > 1 else "TODO"
    abrir_apple_music_playlist(playlist)