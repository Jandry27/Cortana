#!/usr/bin/env python3
"""
Test script for Apple Music plugin
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Simulate Jarvis environment
class MockJarvis:
    def __init__(self):
        self.messages = []
    
    def say(self, message, color=None):
        if color:
            print(f"{color}{message}")
        else:
            print(message)
        self.messages.append(message)
    
    def input(self, prompt):
        return input(prompt)

# Import and test the plugin
try:
    from jarviscli.plugins.apple_music import apple_music_player, music_todo_shortcut
    
    print("Testing Apple Music Plugin...")
    print("=" * 50)
    
    # Create mock jarvis
    jarvis = MockJarvis()
    
    # Test 1: music todo shortcut
    print("\nTest 1: 'music todo' command")
    print("-" * 30)
    success = music_todo_shortcut(jarvis, "")
    print(f"Success: {success}")
    
    # Test 2: apple music todo command
    print("\nTest 2: 'apple music todo' command")
    print("-" * 30)
    success = apple_music_player(jarvis, "todo")
    print(f"Success: {success}")
    
    # Test 3: apple music without arguments (should show menu)
    print("\nTest 3: 'apple music' (no arguments)")
    print("-" * 30)
    # We'll simulate user input
    import io
    import sys
    
    # Mock input to say 'yes'
    original_input = __builtins__.input
    __builtins__.input = lambda prompt: 'yes'
    
    try:
        success = apple_music_player(jarvis, "")
        print(f"Success: {success}")
    finally:
        __builtins__.input = original_input
    
    print("\n" + "=" * 50)
    print("All tests completed!")
    
except Exception as e:
    print(f"Error testing plugin: {e}")
    import traceback
    traceback.print_exc()