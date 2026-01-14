import pygame
from config import TILE_SIZE, BOARD_MARGIN, THEMES, CURRENT_THEME

class BoardView:
    def __init__(self):
        self.set_theme(CURRENT_THEME)

    def set_theme(self, theme_name):
        self.theme = THEMES[theme_name]

    def draw(self, screen, selected=None, valid_moves=None, last_move=None):
        if valid_moves is None: valid_moves = []
        
        for r in range(8):
            for c in range(8):
                # Base Color
                color = self.theme['light'] if (r+c)%2==0 else self.theme['dark']
                
                # Highlight Selected
                if selected and (r, c) == selected:
                    color = self.theme['highlight']
                
                # Highlight Last Move
                elif last_move and (r, c) in last_move:
                    # We blend the trace color
                    base = pygame.Color(*color)
                    trace = pygame.Color(*self.theme['trace'])
                    color = base.lerp(trace, 0.5)

                x = BOARD_MARGIN + c*TILE_SIZE
                y = BOARD_MARGIN + r*TILE_SIZE
                pygame.draw.rect(screen, color, (x, y, TILE_SIZE, TILE_SIZE))

                # Draw Move Hints
                if (r, c) in valid_moves:
                    center = (x + TILE_SIZE//2, y + TILE_SIZE//2)
                    # Use a subtle circle for hints
                    s = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                    pygame.draw.circle(s, (0, 0, 0, 50), (TILE_SIZE//2, TILE_SIZE//2), TILE_SIZE//6)
                    screen.blit(s, (x, y))

        # Draw Coordinates
        font = pygame.font.SysFont("Segoe UI", 16, bold=True)
        text_color = (180, 180, 180)
        
        # Files (a-h)
        for c in range(8):
            lbl = font.render(chr(97+c), True, text_color)
            # Bottom margin
            x = BOARD_MARGIN + c*TILE_SIZE + TILE_SIZE//2 - lbl.get_width()//2
            y = BOARD_MARGIN + 8*TILE_SIZE + 5
            screen.blit(lbl, (x, y))

        # Ranks (1-8)
        for r in range(8):
            lbl = font.render(str(8-r), True, text_color)
            # Left margin
            x = BOARD_MARGIN - 20
            y = BOARD_MARGIN + r*TILE_SIZE + TILE_SIZE//2 - lbl.get_height()//2
            screen.blit(lbl, (x, y))
