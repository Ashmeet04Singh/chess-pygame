import pygame

class Sidebar:
    def __init__(self, x):
        self.x = x
        self.font_big = pygame.font.SysFont("Segoe UI", 36, bold=True)
        self.font_small = pygame.font.SysFont("Segoe UI", 20)
        self.bg_color = (30, 30, 35)
        self.text_color = (220, 220, 220)

    def draw(self, screen, board, moves, clock=None, captured=None, eval_score=0.0):
        # Background
        pygame.draw.rect(screen, self.bg_color, (self.x, 0, 300, 720))
        
        # Eval Bar (Left of sidebar, 20px wide)
        bar_x = self.x - 30
        bar_h = 720
        # Clamp eval between -5 and +5 for display
        val = max(-5.0, min(5.0, eval_score))
        # Map -5..5 to Height..0 (White top, Black bottom)
        # 0 -> 50%
        # +5 -> 0% (Full White)
        # -5 -> 100% (Full Black)
        pct = 0.5 - (val / 10.0)
        
        # Draw Black background
        pygame.draw.rect(screen, (40, 40, 40), (bar_x, 0, 20, bar_h))
        # Draw White bar
        white_h = bar_h * (1.0 - pct)
        pygame.draw.rect(screen, (240, 240, 240), (bar_x, 0, 20, white_h))


        # Turn Indicator
        turn_text = "White's Turn" if board.to_move == 'w' else "Black's Turn"
        turn_col = (255, 255, 255) if board.to_move == 'w' else (150, 150, 150)
        lbl = self.font_big.render(turn_text, True, turn_col)
        screen.blit(lbl, (self.x + 20, 30))

        # Clock & Captured
        if clock:
            # White Clock (Bottom)
            w_time = clock.get_time_string('w')
            w_lbl = self.font_big.render(w_time, True, (255, 255, 255))
            screen.blit(w_lbl, (self.x + 20, 600))
            screen.blit(self.font_small.render("White Time", True, (150,150,150)), (self.x+20, 580))
            
            # White's Captures (Black pieces captured by White)
            if captured and 'w' in captured:
                self._draw_captured(screen, captured['w'], self.x + 20, 640)

            # Black Clock (Top)
            b_time = clock.get_time_string('b')
            b_lbl = self.font_big.render(b_time, True, (200, 200, 200))
            screen.blit(b_lbl, (self.x + 20, 150))
            screen.blit(self.font_small.render("Black Time", True, (150,150,150)), (self.x+20, 130))
            
            # Black's Captures (White pieces captured by Black)
            if captured and 'b' in captured:
                self._draw_captured(screen, captured['b'], self.x + 20, 80)

        # Move History (Simplified)
        screen.blit(self.font_small.render("Last Moves:", True, (180, 180, 180)), (self.x+20, 260))
        visible = moves[-6:]
        start_index = len(moves) - len(visible) + 1
        y = 285
        for i, m in enumerate(visible):
            txt = f"{start_index + i}. {m}"
            screen.blit(self.font_small.render(txt, True, (160, 160, 160)), (self.x + 20, y))
            y += 22

    def _draw_captured(self, screen, pieces, x, y):
        # Sort pieces by value roughly: P, N, B, R, Q
        order = {'p':1, 'n':2, 'b':3, 'r':4, 'q':5, 'k':6}
        # Convert to lower for sort, but keep original case for display/color
        pieces.sort(key=lambda p: order.get(p.lower(), 0))
        
        font = pygame.font.SysFont("Segoe UI", 18, bold=True)
        off_x = 0
        off_y = 0
        
        for p in pieces:
            # Color based on case
            is_white = p.isupper()
            col = (240, 240, 240) if is_white else (20, 20, 20)
            
            # Draw distinct char
            # Use specific unicode chess chars or just letters?
            # Letters are clearer for now without a chess font.
            txt = font.render(p.upper(), True, col) # Render upper for visibility
            
            # Background circle if black piece to make it visible on dark bg
            if not is_white:
                 pygame.draw.circle(screen, (100, 100, 100), (x + off_x + 8, y + off_y + 10), 10)
            
            screen.blit(txt, (x + off_x, y + off_y))
            
            off_x += 18
            if off_x > 260: # Wrap
                off_x = 0
                off_y += 20

