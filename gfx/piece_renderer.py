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

        for key in pieces:
            filename = f"{key}.png"
            path = os.path.join(base, filename)
            if not os.path.exists(path):
                continue
            try:
                img = pygame.image.load(path).convert_alpha()
                w, h = img.get_width(), img.get_height()
                if w > 0 and h > 0:
                    bg = img.get_at((0, 0))
                    img.set_colorkey(bg)
                    img = img.convert_alpha()

                    scale = self.tile / max(w, h)
                    new_w = int(w * scale)
                    new_h = int(h * scale)
                    img_scaled = pygame.transform.smoothscale(img, (new_w, new_h))

                    s = pygame.Surface((self.tile, self.tile), pygame.SRCALPHA)
                    s.blit(img_scaled, ((self.tile - new_w)//2, (self.tile - new_h)//2))
                    self.cache[key] = s
            except Exception as e:
                print(f"Failed to load {filename}: {e}")

        missing = [p for p in pieces if p not in self.cache]
        if missing:
            print(f"Missing piece images for {missing}. Using procedural generation for them.")
            self._generate_procedural(missing)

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
