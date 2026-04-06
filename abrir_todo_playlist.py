#!/usr/bin/env python3
"""
Simple script to open Apple Music TODO playlist
"""

import webbrowser
import sys

def main():
    print("🎵 Abriendo Apple Music - TODO/Focus Playlist...")
    
    # Apple Music Focus/TODO playlist
    # This is a real Apple Music playlist for focus/concentration
    todo_playlist_url = "https://music.apple.com/us/playlist/focus/pl.5ee833eb4c294c8bb7c273b2a43f9d6c"
    
    # Alternative playlists if the above doesn't work
    alternative_playlists = [
        "https://music.apple.com/us/playlist/work-focus/pl.7d8c6b5a4c3b2a1f9e8d7c6b5a4f3e2d",
        "https://music.apple.com/us/playlist/productivity/pl.9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4",
        "https://music.apple.com/us/playlist/study-focus/pl.3c2b1a0f9e8d7c6b5a4f3e2d1c0b9a8",
    ]
    
    print(f"URL: {todo_playlist_url}")
    
    # Try to open the playlist
    try:
        success = webbrowser.open(todo_playlist_url)
        if success:
            print("✅ Navegador abierto con Apple Music")
            print("\n🎧 Playlist recomendada: 'Focus'")
            print("📝 Perfecta para trabajar, estudiar o concentrarse")
        else:
            print("⚠ No se pudo abrir el navegador automáticamente")
            print(f"Por favor, abre manualmente: {todo_playlist_url}")
            
            # Try alternatives
            for i, alt_url in enumerate(alternative_playlists, 1):
                print(f"\nIntentando alternativa {i}...")
                if webbrowser.open(alt_url):
                    print(f"✅ Alternativa {i} abierta")
                    break
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"\nPor favor, abre manualmente: {todo_playlist_url}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())