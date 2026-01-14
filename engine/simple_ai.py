import random
from core.rules import generate_moves
from core.move import Move

class SimpleEngine:
    def __init__(self):
        pass

    def get_move(self, board, difficulty=1):
        # Generate legal moves
        moves = []
        for r in range(8):
            for c in range(8):
                p = board.piece_at(r, c)
                if p and p.color == board.to_move:
                    ms = generate_moves(board, r, c)
                    for m in ms:
                        moves.append(Move((r, c), m))
        
        if not moves:
            return None

        # Difficulty Logic
        if difficulty <= 1: # Easy - Random
            return random.choice(moves)
        
        # Medium/Hard - Capture preference
        captures = []
        for m in moves:
            target = board.piece_at(*m.to)
            if target:
                captures.append(m)
        
        if captures:
            return random.choice(captures)
            
        return random.choice(moves)
