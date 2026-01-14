WINDOW_W = 1100
WINDOW_H = 720

BOARD_SIZE = 640
BOARD_MARGIN = 40
TILE_SIZE = BOARD_SIZE // 8

FPS = 60

DEFAULT_PIECE_SET = "staunton"

# Themes
THEMES = {
    'Classic': {
        'light': (240, 217, 181),
        'dark': (181, 136, 99),
        'highlight': (205, 210, 106),
        'trace': (235, 97, 35) # Last move
    },
    'Wood': {
        'light': (220, 190, 160),
        'dark': (140, 90, 60),
        'highlight': (200, 180, 50),
        'trace': (180, 120, 30)
    },
    'Ocean': {
        'light': (200, 230, 240),
        'dark': (70, 130, 180),
        'highlight': (100, 200, 220),
        'trace': (40, 80, 150)
    },
    'Neon': {
        'light': (40, 40, 50),
        'dark': (20, 20, 30),
        'highlight': (200, 0, 255),
        'trace': (0, 255, 200)
    }
}

CURRENT_THEME = 'Classic'

# Game Settings
TIME_CONTROLS = {
    '1 min': 60,
    '5 min': 300,
    '10 min': 600,
    '30 min': 1800
}
CURRENT_TIME_CONTROL = '10 min'

DIFFICULTIES = {
    'Easy': 1,   # Random/Depth 1
    'Medium': 5, # Depth 5
    'Hard': 10   # Depth 10
}
CURRENT_DIFFICULTY = 'Medium'

HUMAN_COLORS = {
    'White': 'w',
    'Black': 'b'
}
CURRENT_HUMAN_COLOR = 'White'

FULLSCREEN = True

STOCKFISH_PATH = r"engine/stockfish/stockfish-windows-x86-64-avx2.exe"
