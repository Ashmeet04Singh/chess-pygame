import pygame
import threading
import config
from core.board import Board
from gfx.board_view import BoardView
from gfx.piece_renderer import PieceRenderer
from gfx.particles import ParticleSystem
from audio.sound import SoundManager
from ui.sidebar import Sidebar
from ui.menus import MainMenu, SettingsMenu
from ui.buttons import Button
from core.clock import ChessClock
from core.move import Move
from core.rules import generate_moves
from engine.stockfish import StockfishEngine
from engine.simple_ai import SimpleEngine

# States
STATE_MENU = 0
STATE_SETTINGS = 1
STATE_GAME_PVP = 2
STATE_GAME_AI = 3

class App:
    def __init__(self):
        pygame.init()
        self.fullscreen = config.FULLSCREEN
        flags = pygame.FULLSCREEN if self.fullscreen else 0
        self.screen = pygame.display.set_mode((config.WINDOW_W, config.WINDOW_H), flags)
        pygame.display.set_caption("Chess - Ultimate Edition")
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = STATE_MENU

        # Assets & Subsystems
        self.pieces = PieceRenderer(config.TILE_SIZE)
        self.pieces.load("staunton")
        self.particles = ParticleSystem()
        self.sound = SoundManager()
        self.stockfish = StockfishEngine(config.STOCKFISH_PATH) 
        self.simple_ai = SimpleEngine()

        # Menus
        self.menu_main = MainMenu(
            self.start_pvp, 
            self.start_ai, 
            self.open_settings, 
            self.quit_app
        )
        self.menu_settings = SettingsMenu(self.open_menu)

        # Game Objects (Initialized on start_game)
        self.board = None
        self.board_view = None
        self.sidebar = None
        self.chess_clock = None
        self.human_color = 'w'
        self.ai_color = 'b'
        self.ai_thinking = False
        self.btn_new_game = None
        self.btn_resign = None
        self.game_over_message = None

    def start_pvp(self):
        self._init_game()
        self.state = STATE_GAME_PVP

    def start_ai(self):
        self._init_game()
        import config
        if config.CURRENT_HUMAN_COLOR == 'White':
            self.human_color = 'w'
            self.ai_color = 'b'
        else:
            self.human_color = 'b'
            self.ai_color = 'w'
        self.state = STATE_GAME_AI

    def open_settings(self):
        self.state = STATE_SETTINGS

    def open_menu(self):
        if self.board_view:
            self.board_view.set_theme(config.CURRENT_THEME)
        self.state = STATE_MENU

    def quit_app(self):
        self.running = False

    def _init_game(self):
        self.board = Board()
        self.board_view = BoardView() # Loads current theme from config
        self.sidebar = Sidebar(config.BOARD_SIZE + config.BOARD_MARGIN*2)
        
        # Time Control
        seconds = config.TIME_CONTROLS.get(config.CURRENT_TIME_CONTROL, 600)
        self.chess_clock = ChessClock(seconds, 0)
        self.chess_clock.start(pygame.time.get_ticks())
        
        self.selected = None
        self.valid_moves = []
        self.last_move = None
        self.move_history = []
        self.captured = {'w': [], 'b': []}
        self.ai_thinking = False
        sidebar_x = config.BOARD_SIZE + config.BOARD_MARGIN*2
        self.btn_new_game = Button(sidebar_x + 40, 500, 220, 40, "New Game", self.new_game)
        self.btn_resign = Button(sidebar_x + 40, 550, 220, 40, "Resign", self.resign)
        self.game_over_message = None

    def run(self):
        while self.running:
            events = pygame.event.get()
            for e in events:
                if e.type == pygame.QUIT:
                    self.running = False
            
            if self.state == STATE_MENU:
                self.handle_menu(events)
            elif self.state == STATE_SETTINGS:
                self.handle_settings(events)
            elif self.state in (STATE_GAME_PVP, STATE_GAME_AI):
                self.handle_game(events)

            pygame.display.flip()
            self.clock.tick(config.FPS)
        
        if self.stockfish:
            self.stockfish.quit()
        pygame.quit()

    def handle_menu(self, events):
        for e in events:
            self.menu_main.handle_event(e)
        self.menu_main.draw(self.screen)

    def handle_settings(self, events):
        for e in events:
            self.menu_settings.handle_event(e)
        self.menu_settings.draw(self.screen)

    def handle_game(self, events):
        current_time = pygame.time.get_ticks()
        
        # AI Logic
        if self.state == STATE_GAME_AI and self.board.to_move == self.ai_color and not self.chess_clock.game_over:
            if not self.ai_thinking:
                self.ai_thinking = True
                threading.Thread(target=self.run_ai_move).start()
        
        # Clock
        if self.chess_clock.update(current_time):
            winner = 'b' if self.chess_clock.active_color == 'w' else 'w'
            if winner == 'w':
                self.game_over_message = "White wins on time"
            else:
                self.game_over_message = "Black wins on time"

        # Input
        for e in events:
            if e.type == pygame.USEREVENT and 'move' in e.dict:
                start, end = e.move
                self.execute_move(start, end)

            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.open_menu()
                if e.key == pygame.K_F11:
                    self.fullscreen = not self.fullscreen
                    config.FULLSCREEN = self.fullscreen
                    flags = pygame.FULLSCREEN if self.fullscreen else 0
                    self.screen = pygame.display.set_mode((config.WINDOW_W, config.WINDOW_H), flags)

            if e.type == pygame.MOUSEBUTTONDOWN and not self.chess_clock.game_over:
                # Disable input if AI is thinking
                if self.state == STATE_GAME_AI and self.board.to_move == self.ai_color:
                    continue
                
                mx, my = e.pos
                r = (my - config.BOARD_MARGIN) // config.TILE_SIZE
                c = (mx - config.BOARD_MARGIN) // config.TILE_SIZE
                if 0 <= r < 8 and 0 <= c < 8:
                    self.handle_click(r, c)
            if self.btn_new_game:
                self.btn_new_game.handle_event(e)
            if self.btn_resign:
                self.btn_resign.handle_event(e)

        # Draw
        self.screen.fill((20, 20, 20))
        
        eval_score = 0.0
        if self.stockfish and self.stockfish.ready:
            eval_score = self.stockfish.current_eval
            
        self.sidebar.draw(self.screen, self.board, self.move_history, self.chess_clock, self.captured, eval_score)
        self.board_view.draw(self.screen, self.selected, self.valid_moves, self.last_move)
        
        for r in range(8):
            for c in range(8):
                p = self.board.piece_at(r, c)
                if p:
                    x = config.BOARD_MARGIN + c*config.TILE_SIZE
                    y = config.BOARD_MARGIN + r*config.TILE_SIZE
                    self.pieces.draw(self.screen, p, x, y)
        
        self.particles.update()
        self.particles.draw(self.screen)
        if self.btn_new_game:
            self.btn_new_game.draw(self.screen)
        if self.btn_resign:
            self.btn_resign.draw(self.screen)
        if self.chess_clock.game_over and self.game_over_message:
            overlay = pygame.Surface((config.BOARD_SIZE, 80), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            self.screen.blit(overlay, (config.BOARD_MARGIN, config.WINDOW_H//2 - 40))
            font = pygame.font.SysFont("Segoe UI", 32, bold=True)
            text = font.render(self.game_over_message, True, (255, 255, 255))
            rect = text.get_rect(center=(config.BOARD_MARGIN + config.BOARD_SIZE//2, config.WINDOW_H//2))
            self.screen.blit(text, rect)

    def handle_click(self, r, c):
        if self.selected:
            if (r, c) in self.valid_moves:
                self.execute_move(self.selected, (r, c))
                self.selected = None
                self.valid_moves = []
            else:
                if self.board.friend(r, c, self.board.to_move):
                    self.selected = (r, c)
                    self.valid_moves = generate_moves(self.board, r, c)
                else:
                    self.selected = None
                    self.valid_moves = []
        else:
            if self.board.friend(r, c, self.board.to_move):
                self.selected = (r, c)
                self.valid_moves = generate_moves(self.board, r, c)

    def execute_move(self, start, end):
        if not self.board.piece_at(*start):
            return

        target = self.board.piece_at(*end)
        
        # Determine color BEFORE move for logging
        p = self.board.piece_at(*start)
        color_name = "White" if p.color == 'w' else "Black"
        
        self.board.move(Move(start, end))
        
        # Effects & Capture Tracking
        if target:
            self.sound.play('capture')
            cx = config.BOARD_MARGIN + end[1]*config.TILE_SIZE + config.TILE_SIZE//2
            cy = config.BOARD_MARGIN + end[0]*config.TILE_SIZE + config.TILE_SIZE//2
            self.particles.emit(cx, cy, (200, 50, 50))
            
            # Track Capture
            # If target was Black (captured by White) -> add to White's tally (captured['w'])
            if target.color == 'b':
                self.captured['w'].append(target.kind.lower())
            else:
                self.captured['b'].append(target.kind.upper())
        else:
            self.sound.play('move')
            
        self.last_move = [start, end]
        move_str = f"{color_name}: {chr(97+start[1])}{8-start[0]} -> {chr(97+end[1])}{8-end[0]}"
        self.move_history.append(move_str)
        self.chess_clock.switch_turn()

    def new_game(self):
        if self.state == STATE_GAME_AI:
            self.start_ai()
        else:
            self.start_pvp()

    def resign(self):
        if not self.chess_clock or self.chess_clock.game_over:
            return
        self.chess_clock.game_over = True
        if not self.board:
            return
        if self.board.to_move == 'w':
            self.game_over_message = "Black wins by resignation"
        else:
            self.game_over_message = "White wins by resignation"

    def run_ai_move(self):
        # Artificial thinking time (Human-like delay)
        import time, random
        time.sleep(random.uniform(0.5, 1.0))
        
        move = None
        difficulty = config.DIFFICULTIES.get(config.CURRENT_DIFFICULTY, 5)
        
        # Try Stockfish first
        if self.stockfish.is_available():
            fen = self.board.to_fen()
            best = self.stockfish.get_best_move(fen, depth=difficulty)
            if best:
                fc, fr = ord(best[0])-97, 8-int(best[1])
                tc, tr = ord(best[2])-97, 8-int(best[3])
                move = ((fr, fc), (tr, tc))
        
        # Fallback to SimpleAI
        if not move:
            # We map difficulty to 1 (Random) or 2 (Capture) for SimpleAI
            simple_diff = 2 if difficulty > 1 else 1
            m = self.simple_ai.get_move(self.board, simple_diff)
            if m:
                move = (m.fr, m.to)

        if move:
            if (
                self.running
                and self.state == STATE_GAME_AI
                and not self.chess_clock.game_over
                and self.board.to_move == self.ai_color
            ):
                pygame.event.post(pygame.event.Event(pygame.USEREVENT, {'move': move}))
        else:
            print("AI failed to return a move.")
        
        self.ai_thinking = False

    def handle_game_event(self, event):
        pass

if __name__ == "__main__":
    app = App()
    app.run()
