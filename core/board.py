class Piece:
    def __init__(self, kind, color):
        self.kind = kind  # 'k','q','r','b','n','p'
        self.color = color  # 'w','b'
class Board:
    def __init__(self):
        self.grid = [[None]*8 for _ in range(8)]
        self.to_move = 'w'
        self.castling = {'w': {'k': True, 'q': True}, 'b': {'k': True, 'q': True}}
        self.en_passant = None
        self._setup()

    def _setup(self):
        order = "rnbqkbnr"
        for i in range(8):
            self.grid[1][i] = Piece('p', 'b')
            self.grid[6][i] = Piece('p', 'w')
            self.grid[0][i] = Piece(order[i], 'b')
            self.grid[7][i] = Piece(order[i], 'w')

    def piece_at(self, r, c):
        return self.grid[r][c]

    def move(self, move):
        fr, fc = move.fr
        tr, tc = move.to
        piece = self.grid[fr][fc]
        
        # En Passant Capture
        if piece.kind == 'p' and (tr, tc) == self.en_passant:
            self.grid[fr][tc] = None # Remove captured pawn

        # Move piece
        self.grid[tr][tc] = piece
        self.grid[fr][fc] = None

        # Castling Move
        if piece.kind == 'k' and abs(tc - fc) == 2:
            row = tr
            if tc > fc: # Kingside
                self.grid[row][5] = self.grid[row][7]
                self.grid[row][7] = None
            else: # Queenside
                self.grid[row][3] = self.grid[row][0]
                self.grid[row][0] = None

        # Update Castling Rights
        if piece.kind == 'k':
            self.castling[piece.color]['k'] = False
            self.castling[piece.color]['q'] = False
        if piece.kind == 'r':
            if fc == 0: self.castling[piece.color]['q'] = False
            if fc == 7: self.castling[piece.color]['k'] = False
        
        # Update En Passant
        if piece.kind == 'p' and abs(tr - fr) == 2:
            self.en_passant = ((fr + tr)//2, fc)
        else:
            self.en_passant = None

        # Promotion (Auto-Queen for now)
        if piece.kind == 'p' and (tr == 0 or tr == 7):
            piece.kind = 'q'

        self.to_move = 'b' if self.to_move == 'w' else 'w'
    def to_fen(self):
        rows = []
        for r in self.grid:
            empty = 0
            row = ""
            for p in r:
                if not p:
                    empty += 1
                else:
                    if empty:
                        row += str(empty)
                        empty = 0
                    ch = p.kind.upper() if p.color == 'w' else p.kind
                    row += ch
            if empty:
                row += str(empty)
            rows.append(row)
        # Castling
        castling = ""
        if self.castling['w']['k']: castling += "K"
        if self.castling['w']['q']: castling += "Q"
        if self.castling['b']['k']: castling += "k"
        if self.castling['b']['q']: castling += "q"
        if not castling: castling = "-"

        # En Passant
        ep = "-"
        if self.en_passant:
            r, c = self.en_passant
            ep = f"{chr(97+c)}{8-r}"
            
        return "/".join(rows) + f" {'w' if self.to_move=='w' else 'b'} {castling} {ep} 0 1"

    def in_bounds(self, r, c):
        return 0 <= r < 8 and 0 <= c < 8

    def empty(self, r, c):
        return self.in_bounds(r, c) and self.grid[r][c] is None

    def enemy(self, r, c, color):
        if not self.in_bounds(r, c): return False
        p = self.grid[r][c]
        return p is not None and p.color != color

    def friend(self, r, c, color):
        if not self.in_bounds(r, c): return False
        p = self.grid[r][c]
        return p is not None and p.color == color

    def valid_target(self, r, c, color):
        return self.in_bounds(r, c) and (self.grid[r][c] is None or self.grid[r][c].color != color)

    def square_attacked(self, r, c, color):
        # TODO: Implement full attack logic for castling/checks
        # For now, return False to avoid crashes, but this is CRITICAL for legal moves
        return False
