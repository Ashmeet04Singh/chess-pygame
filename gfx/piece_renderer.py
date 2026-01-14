import pygame
import os

class PieceRenderer:
    def __init__(self, tile):
        self.tile = tile
        self.cache = {}
        self.font = pygame.font.SysFont("Segoe UI", int(tile*0.8), bold=True)

    def load(self, piece_set):
        base = f"assets/pieces/{piece_set}"
        
        # Define expected pieces if checking for missing files
        pieces = ['bB','bK','bN','bP','bQ','bR','wB','wK','wN','wP','wQ','wR']
        
        if not os.path.exists(base):
            print(f"Asset directory {base} not found. Using procedural generation.")
            self._generate_procedural(pieces)
            return

        # Try to load existing
        files = [f for f in os.listdir(base) if f.endswith(".png")]
        if not files:
            print(f"No PNGs found in {base}. Using procedural generation.")
            self._generate_procedural(pieces)
            return

        for file in files:
            key = file.replace(".png", "")
            try:
                img = pygame.image.load(f"{base}/{file}").convert_alpha()
                self.cache[key] = pygame.transform.smoothscale(
                    img, (self.tile, self.tile)
                )
            except Exception as e:
                print(f"Failed to load {file}: {e}")

    def _generate_procedural(self, pieces):
        for p in pieces:
            color = (0, 0, 0) if p.startswith('b') else (255, 255, 255)
            outline = (255, 255, 255) if p.startswith('b') else (0, 0, 0)
            text = self.font.render(p[1], True, color)
            
            # Create surface
            s = pygame.Surface((self.tile, self.tile), pygame.SRCALPHA)
            
            # Draw outline/shadow
            s.blit(self.font.render(p[1], True, outline), (self.tile//2 - text.get_width()//2 + 2, self.tile//2 - text.get_height()//2 + 2))
            s.blit(text, (self.tile//2 - text.get_width()//2, self.tile//2 - text.get_height()//2))
            
            self.cache[p] = s

    def draw(self, screen, piece, x, y):
        key = f"{piece.color}{piece.kind.upper()}"
        if key in self.cache:
            screen.blit(self.cache[key], (x, y))
        else:
            # Fallback if specific key missing
            pygame.draw.circle(screen, (255, 0, 0), (x+self.tile//2, y+self.tile//2), self.tile//3)
