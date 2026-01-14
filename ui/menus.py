import pygame
from ui.buttons import Button
from config import WINDOW_W, WINDOW_H

class MainMenu:
    def __init__(self, start_pvp_cb, start_ai_cb, settings_cb, quit_cb):
        self.buttons = []
        cx = WINDOW_W // 2 - 100
        cy = WINDOW_H // 2 - 100
        
        self.buttons.append(Button(cx, cy, 200, 50, "Play PvP", start_pvp_cb, color=(40, 160, 80)))
        self.buttons.append(Button(cx, cy + 70, 200, 50, "Play vs AI", start_ai_cb, color=(40, 100, 180)))
        self.buttons.append(Button(cx, cy + 140, 200, 50, "Settings", settings_cb))
        self.buttons.append(Button(cx, cy + 210, 200, 50, "Quit", quit_cb, color=(180, 60, 60)))
        
        self.font_title = pygame.font.SysFont("Segoe UI", 64, bold=True)

    def draw(self, screen):
        screen.fill((20, 20, 25))
        
        # Title
        title = self.font_title.render("Ultimate Chess", True, (240, 240, 240))
        tr = title.get_rect(center=(WINDOW_W//2, WINDOW_H//4))
        screen.blit(title, tr)
        
        for b in self.buttons:
            b.draw(screen)

    def handle_event(self, event):
        for b in self.buttons:
            if b.handle_event(event):
                return True
        return False

class SettingsMenu:
    def __init__(self, back_cb):
        self.back_cb = back_cb
        self.buttons = []
        import config
        self.config = config
        
        self.font_title = pygame.font.SysFont("Segoe UI", 48, bold=True)
        self.font_sub = pygame.font.SysFont("Segoe UI", 32, bold=True)
        self._init_buttons()

    def _init_buttons(self):
        self.buttons = []
        cx = WINDOW_W // 2
        
        # Themes
        y = 120
        self.buttons.append(Button(cx - 320, y, 150, 40, "Classic", lambda: self.set_theme('Classic')))
        self.buttons.append(Button(cx - 160, y, 150, 40, "Wood", lambda: self.set_theme('Wood')))
        self.buttons.append(Button(cx, y, 150, 40, "Ocean", lambda: self.set_theme('Ocean')))
        self.buttons.append(Button(cx + 160, y, 150, 40, "Neon", lambda: self.set_theme('Neon')))
        
        # Time Control
        y += 100
        for i, (k, v) in enumerate(self.config.TIME_CONTROLS.items()):
            self.buttons.append(Button(cx - 300 + i*160, y, 150, 40, k, lambda k=k: self.set_time(k)))

        # Difficulty
        y += 100
        for i, (k, v) in enumerate(self.config.DIFFICULTIES.items()):
            self.buttons.append(Button(cx - 200 + i*160, y, 150, 40, k, lambda k=k: self.set_diff(k)))

        # Color vs AI
        y += 100
        self.buttons.append(Button(cx - 160, y, 150, 40, "White", lambda: self.set_color('White')))
        self.buttons.append(Button(cx + 10, y, 150, 40, "Black", lambda: self.set_color('Black')))

        # Back
        self.buttons.append(Button(cx - 100, WINDOW_H - 100, 200, 50, "Back", self.back_cb))

    def set_theme(self, name):
        self.config.CURRENT_THEME = name
    
    def set_time(self, name):
        self.config.CURRENT_TIME_CONTROL = name

    def set_diff(self, name):
        self.config.CURRENT_DIFFICULTY = name

    def set_color(self, name):
        self.config.CURRENT_HUMAN_COLOR = name

    def draw(self, screen):
        screen.fill((20, 20, 25))
        
        # Headers
        t_rect = self.font_title.render("Settings", True, (255,255,255)).get_rect(center=(WINDOW_W//2, 50))
        screen.blit(self.font_title.render("Settings", True, (255,255,255)), t_rect)

        screen.blit(self.font_sub.render("Theme", True, (200,200,200)), (WINDOW_W//2 - 40, 80))
        screen.blit(self.font_sub.render("Time Control", True, (200,200,200)), (WINDOW_W//2 - 80, 180))
        screen.blit(self.font_sub.render("Difficulty", True, (200,200,200)), (WINDOW_W//2 - 60, 280))
        screen.blit(self.font_sub.render("Play As", True, (200,200,200)), (WINDOW_W//2 - 30, 380))

        for b in self.buttons:
            if b.text == self.config.CURRENT_THEME or \
               b.text == self.config.CURRENT_TIME_CONTROL or \
               b.text == self.config.CURRENT_DIFFICULTY or \
               b.text == self.config.CURRENT_HUMAN_COLOR:
                pygame.draw.rect(screen, (255, 215, 0), b.rect.inflate(4,4), 2, border_radius=10)
            b.draw(screen)

    def handle_event(self, event):
        for b in self.buttons:
            if b.handle_event(event):
                return True
        return False
