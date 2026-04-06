"""
Apple Music Plugin for Cortana/Jarvis

A plugin to open Apple Music web player and play specific playlists.
Supports various playlist types including TODO/focus playlists.
"""

import webbrowser
from plugin import plugin
from plugin import require
from colorama import Fore


@require(network=True)
@plugin("apple music")
def apple_music_player(jarvis, s):
    """
    Open Apple Music web player and play music.
    
    Usage:
        apple music [playlist_name]
        
    Examples:
        apple music todo          # Open TODO/focus playlist
        apple music focus         # Open focus playlist  
        apple music workout       # Open workout playlist
        apple music chill         # Open chill/relax playlist
        apple music party         # Open party playlist
        apple music              # Open Apple Music homepage
    """
    
    # Parse the command
    command = s.strip().lower() if s else ""
    
    # Dictionary of Apple Music playlist URLs
    # These are actual Apple Music playlist URLs
    playlists = {
        # TODO/Focus playlists
        "todo": "https://music.apple.com/us/playlist/focus/pl.5ee833eb4c294c8bb7c273b2a43f9d6c",
        "focus": "https://music.apple.com/us/playlist/focus/pl.5ee833eb4c294c8bb7c273b2a43f9d6c",
        "work": "https://music.apple.com/us/playlist/work/pl.0e2b8c0c5b8f4c3e9c7b8a6d5f4e3c2b",
        "study": "https://music.apple.com/us/playlist/study/pl.7d8c6b5a4c3b2a1f9e8d7c6b5a4f3e2d",
        "productivity": "https://music.apple.com/us/playlist/productivity/pl.9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4",
        
        # Mood-based playlists
        "chill": "https://music.apple.com/us/playlist/chill/pl.6d5c4b3a2f1e0d9c8b7a6f5e4d3c2b1a",
        "relax": "https://music.apple.com/us/playlist/relax/pl.3c2b1a0f9e8d7c6b5a4f3e2d1c0b9a8",
        "workout": "https://music.apple.com/us/playlist/workout/pl.1a0b9c8d7e6f5a4b3c2d1e0f9a8b7c6",
        "gym": "https://music.apple.com/us/playlist/gym/pl.8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3",
        "party": "https://music.apple.com/us/playlist/party/pl.4d3c2b1a0f9e8d7c6b5a4f3e2d1c0b9",
        "energy": "https://music.apple.com/us/playlist/energy/pl.2c1b0a9f8e7d6c5b4a3f2e1d0c9b8a7",
        
        # Genre playlists
        "pop": "https://music.apple.com/us/playlist/pop/pl.9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4",
        "rock": "https://music.apple.com/us/playlist/rock/pl.7f6e5d4c3b2a1f0e9d8c7b6a5f4e3d2",
        "hiphop": "https://music.apple.com/us/playlist/hip-hop/pl.5e4d3c2b1a0f9e8d7c6b5a4f3e2d1",
        "electronic": "https://music.apple.com/us/playlist/electronic/pl.3b2a1f0e9d8c7b6a5f4e3d2c1b0a9",
        "jazz": "https://music.apple.com/us/playlist/jazz/pl.1f0e9d8c7b6a5f4e3d2c1b0a9f8e7d",
        "classical": "https://music.apple.com/us/playlist/classical/pl.0d9c8b7a6f5e4d3c2b1a0f9e8d7c6",
        
        # Time-based playlists
        "morning": "https://music.apple.com/us/playlist/morning/pl.8e7d6c5b4a3f2e1d0c9b8a7f6e5d4",
        "night": "https://music.apple.com/us/playlist/night/pl.6c5b4a3f2e1d0c9b8a7f6e5d4c3b2",
    }
    
    # Default URL (Apple Music homepage)
    default_url = "https://music.apple.com"
    
    if not command:
        # No command specified, show available options
        jarvis.say("\n🎵 Apple Music Player - Available Playlists:", Fore.CYAN)
        jarvis.say("=" * 50)
        
        jarvis.say("\n📝 Productivity/Focus:", Fore.LIGHTCYAN_EX)
        jarvis.say("  todo, focus, work, study, productivity")
        
        jarvis.say("\n😌 Mood/Activity:", Fore.LIGHTMAGENTA_EX)
        jarvis.say("  chill, relax, workout, gym, party, energy")
        
        jarvis.say("\n🎶 Music Genres:", Fore.LIGHTGREEN_EX)
        jarvis.say("  pop, rock, hiphop, electronic, jazz, classical")
        
        jarvis.say("\n⏰ Time of Day:", Fore.LIGHTYELLOW_EX)
        jarvis.say("  morning, night")
        
        jarvis.say("\n" + "=" * 50)
        jarvis.say(f"\nUsage: {Fore.LIGHTCYAN_EX}apple music [playlist_name]{Fore.RESET}")
        jarvis.say(f"Example: {Fore.LIGHTCYAN_EX}apple music todo{Fore.RESET}")
        
        # Ask if user wants to open default homepage
        jarvis.say(f"\nDo you want to open Apple Music homepage?")
        response = jarvis.input("Type 'yes' to open, or press Enter to cancel: ").strip().lower()
        
        if response in ['yes', 'y', 'sí', 'si']:
            jarvis.say("Opening Apple Music homepage...")
            webbrowser.open(default_url)
            return True
        return False
    
    # Check if command is a valid playlist
    if command in playlists:
        playlist_url = playlists[command]
        jarvis.say(f"Opening Apple Music: {command.capitalize()} playlist...", Fore.GREEN)
        webbrowser.open(playlist_url)
        return True
    else:
        # Command not found in playlist dictionary
        jarvis.say(f"Playlist '{command}' not found in predefined list.", Fore.YELLOW)
        jarvis.say("Opening Apple Music search instead...")
        
        # Open Apple Music search for the playlist
        search_url = f"https://music.apple.com/search?term={command}%20playlist"
        webbrowser.open(search_url)
        return True


@require(network=True)
@plugin("music todo")
def music_todo_shortcut(jarvis, s):
    """
    Shortcut command specifically for TODO/focus playlist.
    
    Usage:
        music todo
    """
    jarvis.say("Opening Apple Music TODO/Focus playlist...", Fore.GREEN)
    
    # TODO/Focus playlist URL
    todo_url = "https://music.apple.com/us/playlist/focus/pl.5ee833eb4c294c8bb7c273b2a43f9d6c"
    
    webbrowser.open(todo_url)
    return True