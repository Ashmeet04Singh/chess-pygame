import pygame
import math
import struct
import random

class SoundManager:
    def __init__(self):
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=1)
            self.enabled = True
        except:
            print("Audio initialization failed. Sound disabled.")
            self.enabled = False
            return

        self.sounds = {}
        self._generate_sounds()

    def _generate_wave(self, func, duration, volume=0.5):
        n_samples = int(duration * 44100)
        buf = bytearray()
        for i in range(n_samples):
            t = float(i) / 44100.0
            val = func(t) * volume * 32767
            buf += struct.pack('<h', int(max(-32767, min(32767, val))))
        return pygame.mixer.Sound(buffer=bytes(buf))

    def _generate_sounds(self):
        # Move: High pitched short tick
        self.sounds['move'] = self._generate_wave(
            lambda t: math.sin(2 * math.pi * 1200 * t) * math.exp(-20 * t), 
            0.1, 0.3
        )

        # Capture: Lower pitched noisier thud
        self.sounds['capture'] = self._generate_wave(
            lambda t: (math.sin(2 * math.pi * 150 * t) + random.uniform(-0.5, 0.5)) * math.exp(-10 * t), 
            0.2, 0.5
        )

        # Check: Warning chime
        self.sounds['check'] = self._generate_wave(
            lambda t: math.sin(2 * math.pi * 880 * t) * math.exp(-5 * t),
            0.3, 0.3
        )
        
        # Game Over: Descending tone
        self.sounds['game_over'] = self._generate_wave(
            lambda t: math.sin(2 * math.pi * (440 - 200*t) * t),
            0.5, 0.4
        )

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()
