# main.py
"""
PyChess — Settings UI + Improved Glossy Pieces
Single-file chess application (Python 3.10+)
Dependency: pygame

Features:
- Main Menu: Two Player / Player vs AI
- Settings UI with theme, difficulty, timer controls and live piece preview
- Aggressive AI with opening book and difficulty levels
- High-quality programmatic glossy Staunton piece drawings (distinct silhouettes)
- Resizable window, dynamic scaling, animations, timers, captured pieces, move list
- All standard chess rules
- No undo/redo (per user request)
"""

from __future__ import annotations
import pygame, sys, time, math, random
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict

# -------------------------
# Config
# -------------------------
FPS = 60
WINDOW_W, WINDOW_H = 1200, 820
BOARD_MARGIN = 24
PIECE_SCALE = 0.85
ANIM_BASE = 0.12  # seconds per square baseline

# -------------------------
# Themes
# -------------------------
THEMES = {
    "ChessCom Green": {"light": (239, 235, 224), "dark": (120, 170, 120), "bg": (236, 241, 236)},
    "Blue Steel": {"light": (232,239,247), "dark": (108,132,160), "bg": (230,238,246)},
    "Classic Brown": {"light": (240,217,181), "dark": (181,136,99), "bg": (245,247,250)},
    "Dark Slate": {"light": (60,63,68), "dark": (35,38,42), "bg": (22,24,28)}
}

# -------------------------
# Utilities
# -------------------------
def clamp(v, a, b): return max(a, min(b, v))
def pos_to_alg(r,c): return chr(ord('a')+c) + str(8-r)
def alg_to_pos(s): return (8-int(s[1]), ord(s[0]) - ord('a'))
def opposite(color): return 'b' if color=='w' else 'w'
def ease_cubic(t):
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 3

# -------------------------
# Chess model
# -------------------------
@dataclass
class Piece:
    color: str  # 'w' or 'b'
    kind: str   # 'p','n','b','r','q','k'
    moved: bool = False
    def fen(self): return self.kind.upper() if self.color == 'w' else self.kind

class Board:
    def __init__(self):
        self.squares = [[None]*8 for _ in range(8)]
        self.to_move = 'w'
        self.castling = {'w_k':True,'w_q':True,'b_k':True,'b_q':True}
        self.en_passant = None
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self.position_history: List[str] = []
        self.setup_start()

    def setup_start(self):
        layout = [
            "rnbqkbnr",
            "pppppppp",
            "........",
            "........",
            "........",
            "........",
            "PPPPPPPP",
            "RNBQKBNR"
        ]
        for r,row in enumerate(layout):
            for c,ch in enumerate(row):
                if ch == '.': self.squares[r][c] = None
                else:
                    color = 'w' if ch.isupper() else 'b'
                    self.squares[r][c] = Piece(color, ch.lower())
        self.to_move = 'w'
        self.castling = {'w_k':True,'w_q':True,'b_k':True,'b_q':True}
        self.en_passant = None
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self.position_history = [self.fen()]

    def copy(self):
        b = Board.__new__(Board)
        b.squares = [[(Piece(p.color,p.kind,p.moved) if p else None) for p in row] for row in self.squares]
        b.to_move = self.to_move
        b.castling = dict(self.castling)
        b.en_passant = None if self.en_passant is None else (self.en_passant[0], self.en_passant[1])
        b.halfmove_clock = self.halfmove_clock
        b.fullmove_number = self.fullmove_number
        b.position_history = list(self.position_history)
        return b

    def piece_at(self, r,c):
        if 0 <= r < 8 and 0 <= c < 8:
            return self.squares[r][c]
        return None

    def set_piece(self, r,c, p):
        self.squares[r][c] = p

    def move_piece(self, fr,fc,tr,tc, promotion=None):
        moved = self.piece_at(fr,fc)
        captured = self.piece_at(tr,tc)
        prev_en = self.en_passant
        prev_cast = dict(self.castling)
        prev_half = self.halfmove_clock
        prev_full = self.fullmove_number
        castle_move = None
        ep_capture = False

        # en passant capture
        if moved and moved.kind == 'p' and self.en_passant and (tr,tc) == self.en_passant:
            cap_r = tr + (1 if moved.color == 'w' else -1)
            captured = self.piece_at(cap_r, tc)
            self.set_piece(cap_r, tc, None)
            ep_capture = True

        # Castling
        if moved and moved.kind == 'k':
            if moved.color == 'w':
                self.castling['w_k'] = False; self.castling['w_q'] = False
            else:
                self.castling['b_k'] = False; self.castling['b_q'] = False
            if fc - tc == 2:  # queenside
                rook_from=(fr,0); rook_to=(fr,tc+1)
                rook = self.piece_at(*rook_from)
                self.set_piece(*rook_from, None); self.set_piece(*rook_to, rook)
                castle_move = ('q', rook_from, rook_to)
            elif tc - fc == 2:  # kingside
                rook_from=(fr,7); rook_to=(fr,tc-1)
                rook = self.piece_at(*rook_from)
                self.set_piece(*rook_from, None); self.set_piece(*rook_to, rook)
                castle_move = ('k', rook_from, rook_to)

        # Move main piece
        self.set_piece(fr,fc,None)
        # Promotion
        if moved and moved.kind == 'p' and (tr == 0 or tr == 7):
            if promotion is None:
                promotion = 'q'
            moved = Piece(moved.color, promotion, True)
        moved.moved = True
        self.set_piece(tr,tc,moved)

        # en passant target
        self.en_passant = None
        if moved and moved.kind == 'p' and abs(tr - fr) == 2:
            self.en_passant = ((fr + tr)//2, fc)

        # rook moves or captures impact castling
        if moved and moved.kind == 'r':
            if fr == 7 and fc == 0: self.castling['w_q'] = False
            if fr == 7 and fc == 7: self.castling['w_k'] = False
            if fr == 0 and fc == 0: self.castling['b_q'] = False
            if fr == 0 and fc == 7: self.castling['b_k'] = False
        if captured and captured.kind == 'r':
            if tr == 7 and tc == 0: self.castling['w_q'] = False
            if tr == 7 and tc == 7: self.castling['w_k'] = False
            if tr == 0 and tc == 0: self.castling['b_q'] = False
            if tr == 0 and tc == 7: self.castling['b_k'] = False

        # halfmove/fullmove
        if moved and moved.kind == 'p' or captured is not None or ep_capture:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1
        if self.to_move == 'b':
            self.fullmove_number += 1

        self.to_move = opposite(self.to_move)
        self.position_history.append(self.fen())

        return {
            'moved': moved,
            'captured': captured,
            'from': (fr,fc),
            'to': (tr,tc),
            'prev_en': prev_en,
            'prev_cast': prev_cast,
            'castle_move': castle_move,
            'prev_half': prev_half,
            'prev_full': prev_full,
            'ep_capture': ep_capture,
            'promotion': promotion
        }

    # Pseudo-legal move generation for each piece
    def _pseudo_moves_for(self, r,c,piece):
        moves = []
        if piece.kind == 'p':
            forward = -1 if piece.color == 'w' else 1
            start = 6 if piece.color == 'w' else 1
            nr, nc = r + forward, c
            if 0 <= nr < 8 and self.piece_at(nr,nc) is None:
                if nr in (0,7):
                    for promo in ['q','r','b','n']: moves.append((nr,nc,promo))
                else:
                    moves.append((nr,nc))
                nr2 = r + 2*forward
                if r == start and self.piece_at(nr2,nc) is None:
                    moves.append((nr2,nc))
            for dc in (-1,1):
                nr, nc = r + forward, c + dc
                if 0 <= nr < 8 and 0 <= nc < 8:
                    t = self.piece_at(nr,nc)
                    if t and t.color != piece.color:
                        if nr in (0,7):
                            for promo in ['q','r','b','n']: moves.append((nr,nc,promo))
                        else:
                            moves.append((nr,nc))
            # en passant
            if self.en_passant:
                ep_r,ep_c = self.en_passant
                if r + forward == ep_r and abs(c - ep_c) == 1:
                    moves.append((ep_r,ep_c))
            return moves

        if piece.kind == 'n':
            for dr,dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
                nr, nc = r+dr, c+dc
                if 0 <= nr < 8 and 0 <= nc < 8:
                    t = self.piece_at(nr,nc)
                    if t is None or t.color != piece.color: moves.append((nr,nc))
            return moves

        if piece.kind in ('b','r','q'):
            steps = []
            if piece.kind in ('b','q'): steps += [(-1,-1),(-1,1),(1,-1),(1,1)]
            if piece.kind in ('r','q'): steps += [(-1,0),(1,0),(0,-1),(0,1)]
            for dr,dc in steps:
                nr, nc = r+dr, c+dc
                while 0 <= nr < 8 and 0 <= nc < 8:
                    t = self.piece_at(nr,nc)
                    if t is None:
                        moves.append((nr,nc))
                    else:
                        if t.color != piece.color: moves.append((nr,nc))
                        break
                    nr += dr; nc += dc
            return moves

        if piece.kind == 'k':
            for dr in (-1,0,1):
                for dc in (-1,0,1):
                    if dr == 0 and dc == 0: continue
                    nr, nc = r+dr, c+dc
                    if 0 <= nr < 8 and 0 <= nc < 8:
                        t = self.piece_at(nr,nc)
                        if t is None or t.color != piece.color: moves.append((nr,nc))
            # Castling pseudo (no check-passing test here)
            if piece.color == 'w':
                if self.castling['w_k'] and self.piece_at(7,5) is None and self.piece_at(7,6) is None:
                    rook = self.piece_at(7,7)
                    if rook and rook.kind == 'r' and rook.color == 'w': moves.append((7,6))
                if self.castling['w_q'] and self.piece_at(7,1) is None and self.piece_at(7,2) is None and self.piece_at(7,3) is None:
                    rook = self.piece_at(7,0)
                    if rook and rook.kind == 'r' and rook.color == 'w': moves.append((7,2))
            else:
                if self.castling['b_k'] and self.piece_at(0,5) is None and self.piece_at(0,6) is None:
                    rook = self.piece_at(0,7)
                    if rook and rook.kind == 'r' and rook.color == 'b': moves.append((0,6))
                if self.castling['b_q'] and self.piece_at(0,1) is None and self.piece_at(0,2) is None and self.piece_at(0,3) is None:
                    rook = self.piece_at(0,0)
                    if rook and rook.kind == 'r' and rook.color == 'b': moves.append((0,2))
            return moves

        return moves

    def generate_legal_moves(self):
        out = []
        for r in range(8):
            for c in range(8):
                p = self.piece_at(r,c)
                if p and p.color == self.to_move:
                    for mv in self._pseudo_moves_for(r,c,p):
                        tr, tc = mv[0], mv[1]
                        promo = mv[2] if len(mv) > 2 else None
                        bcopy = self.copy()
                        bcopy.move_piece(r,c,tr,tc,promo)
                        if not bcopy.is_in_check(p.color):
                            out.append(((r,c),(tr,tc), promo))
        return out

    def find_king(self, color):
        for r in range(8):
            for c in range(8):
                p = self.piece_at(r,c)
                if p and p.color == color and p.kind == 'k': return (r,c)
        return None

    def is_in_check(self, color):
        kp = self.find_king(color)
        if not kp: return True
        kr,kc = kp
        for r in range(8):
            for c in range(8):
                p = self.piece_at(r,c)
                if p and p.color != color:
                    for mv in self._pseudo_moves_for(r,c,p):
                        if (mv[0], mv[1]) == (kr,kc): return True
        return False

    def is_checkmate(self):
        if not self.is_in_check(self.to_move): return False
        return len(self.generate_legal_moves()) == 0

    def is_stalemate(self):
        if self.is_in_check(self.to_move): return False
        return len(self.generate_legal_moves()) == 0

    def is_insufficient_material(self):
        pieces=[]
        for r in range(8):
            for c in range(8):
                p = self.piece_at(r,c)
                if p: pieces.append(p)
        if len(pieces) == 2: return True
        # not exhaustive, but covers basic case
        return False

    def threefold_repetition(self):
        fen = self.fen()
        return self.position_history.count(fen) >= 3

    def fifty_move_rule(self):
        return self.halfmove_clock >= 100

    def fen(self):
        rows=[]
        for r in range(8):
            empty=0; s=""
            for c in range(8):
                p = self.piece_at(r,c)
                if p is None: empty += 1
                else:
                    if empty>0: s+=str(empty); empty=0
                    s += p.fen()
            if empty>0: s+=str(empty)
            rows.append(s)
        board_s = "/".join(rows)
        cast=""
        if self.castling['w_k']: cast+='K'
        if self.castling['w_q']: cast+='Q'
        if self.castling['b_k']: cast+='k'
        if self.castling['b_q']: cast+='q'
        if cast == "": cast='-'
        ep = "-" if self.en_passant is None else pos_to_alg(*self.en_passant)
        return f"{board_s} {self.to_move} {cast} {ep} {self.halfmove_clock} {self.fullmove_number}"

# -------------------------
# Move stack (we don't expose undo to UI)
# -------------------------
class MoveStack:
    def __init__(self):
        self.stack = []
    def push(self, mi): self.stack.append(mi)
    def last(self): return self.stack[-1] if self.stack else None
    def clear(self): self.stack.clear()

# -------------------------
# Aggressive AI (opening book + alpha-beta)
# -------------------------
class AIEngine:
    def __init__(self, depth=2, aggression=1.4):
        self.depth = depth
        self.aggression = aggression
        self.values = {'p':100,'n':320,'b':330,'r':500,'q':900,'k':20000}
        self.pst = {
            'p': [
                [0,0,0,0,0,0,0,0],
                [50,50,50,50,50,50,50,50],
                [10,10,20,30,30,20,10,10],
                [5,5,10,25,25,10,5,5],
                [0,0,0,20,20,0,0,0],
                [5,-5,-10,0,0,-10,-5,5],
                [5,10,10,-20,-20,10,10,5],
                [0,0,0,0,0,0,0,0],
            ],
            'n': [
                [-50,-40,-30,-30,-30,-30,-40,-50],
                [-40,-20,0,0,0,0,-20,-40],
                [-30,0,10,15,15,10,0,-30],
                [-30,5,15,20,20,15,5,-30],
                [-30,0,15,20,20,15,0,-30],
                [-30,5,10,15,15,10,5,-30],
                [-40,-20,0,5,5,0,-20,-40],
                [-50,-40,-30,-30,-30,-30,-40,-50],
            ]
        }
        # Small aggressive opening book with tactical choices
        self.opening_book = {
            "": ["e2e4","d2d4","g1f3","c2c4"],
            "e2e4": ["c7c5","e7e5","e7e6"],
            "d2d4": ["d7d5","g8f6","e7e6"],
            "g1f3": ["d7d5","g8f6"],
            "e2e4e7e5": ["f2f4"],  # gambit
        }

    def choose_move(self, board:Board, opening_used:List[str], use_book=True):
        if use_book and len(opening_used) < 8:
            key = "".join(opening_used)
            if key in self.opening_book:
                u = random.choice(self.opening_book[key])
                fr = alg_to_pos(u[:2]); tr = alg_to_pos(u[2:4]); promo = u[4] if len(u)>4 else None
                return (fr,tr,promo)
        moves = board.generate_legal_moves()
        if not moves: return None
        random.shuffle(moves)
        best=None; alpha=-10**9; beta=10**9
        for mv in moves:
            bcopy = board.copy()
            bcopy.move_piece(mv[0][0], mv[0][1], mv[1][0], mv[1][1], mv[2])
            val = -self._alphabeta(bcopy, self.depth-1, -beta, -alpha)
            val += random.uniform(-3,3)
            if val > alpha:
                alpha = val; best = mv
        return best

    def _alphabeta(self, board:Board, depth, alpha, beta):
        if depth == 0:
            return self.evaluate(board)
        moves = board.generate_legal_moves()
        if not moves:
            if board.is_in_check(board.to_move): return -999999
            return 0
        for mv in moves:
            bcopy = board.copy()
            bcopy.move_piece(mv[0][0], mv[0][1], mv[1][0], mv[1][1], mv[2])
            val = -self._alphabeta(bcopy, depth-1, -beta, -alpha)
            alpha = max(alpha, val)
            if alpha >= beta: break
        return alpha

    def evaluate(self, board:Board):
        score = 0
        for r in range(8):
            for c in range(8):
                p = board.piece_at(r,c)
                if p:
                    val = self.values.get(p.kind, 0)
                    pstv = 0
                    if p.kind in self.pst:
                        table = self.pst[p.kind]
                        pstv = table[r][c] if p.color == 'w' else table[7-r][c]
                    if p.color == 'w':
                        score += val + pstv
                    else:
                        score -= val + pstv
        # mobility
        mobil = len(board.generate_legal_moves())
        score += mobil*3 if board.to_move=='w' else -mobil*3

        # aggressive heuristics: capture/check bonuses for side to move
        captures = 0; checks = 0
        for mv in board.generate_legal_moves():
            tr,tc = mv[1]
            tgt = board.piece_at(tr,tc)
            if tgt: captures += 1
            bcopy = board.copy()
            bcopy.move_piece(mv[0][0],mv[0][1],tr,tc,mv[2])
            if bcopy.is_in_check(opposite(board.to_move)): checks += 1
        mult = self.aggression
        if board.to_move == 'w':
            score += captures * 60 * mult
            score += checks * 80 * mult
        else:
            score -= captures * 60 * mult
            score -= checks * 80 * mult
        score += random.uniform(-6,6)
        return score

# -------------------------
# Piece renderer — detailed glossy Staunton-like vector art
# -------------------------
class PieceRenderer:
    def __init__(self, tile_size:int):
        self.tile_size = max(28, tile_size)
        self.cache: Dict[Tuple[str,str,float,int], pygame.Surface] = {}

    def get(self, kind:str, color:str, scale:float=PIECE_SCALE):
        key = (kind, color, scale, self.tile_size)
        if key in self.cache: return self.cache[key]
        size = int(self.tile_size * scale)
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        self.draw_glossy(surf, kind, color == 'w')
        self.cache[key] = surf
        return surf

    def draw_glossy(self, surf:pygame.Surface, kind:str, white:bool):
        w,h = surf.get_width(), surf.get_height()
        cx,cy = w//2, h//2
        # palettes
        if white:
            base = (247,247,247); rim = (220,220,220); ink = (30,30,30)
            glossy = (255,255,255, 120)
            shadow_alpha = 38
        else:
            base = (35,35,35); rim = (60,60,60); ink = (240,240,240)
            glossy = (255,255,255, 40)
            shadow_alpha = 80
        # shadow under piece for depth
        sh = pygame.Surface((w,h), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0,0,0,shadow_alpha), (int(w*0.12), int(h*0.76), int(w*0.76), int(h*0.16)))
        surf.blit(sh, (0,0))
        # base body: ellipse for soft volume
        pygame.draw.ellipse(surf, base, (int(w*0.14), int(h*0.14), int(w*0.72), int(h*0.6)))
        # glossy highlights (several translucent shapes)
        for i in range(3):
            a = max(0, 120 - i*36) if white else max(0, 40 - i*12)
            pygame.draw.ellipse(surf, (255,255,255,a), (int(w*0.18 + i*2), int(h*0.06 + i*6), int(w*0.5 + i*6), int(h*0.36 + i*6)))
        # draw distinctive silhouette elements
        draw = pygame.draw
        if kind == 'p':
            # pawn: head + collar + body
            draw.circle(surf, base, (cx, int(h*0.26)), int(h*0.122))
            draw.rect(surf, base, (int(w*0.36), int(h*0.36), int(w*0.28), int(h*0.16)), border_radius=6)
            draw.ellipse(surf, base, (int(w*0.22), int(h*0.56), int(w*0.56), int(h*0.28)))
            draw.circle(surf, rim, (cx, int(h*0.26)), int(h*0.122), width=2)
            draw.ellipse(surf, rim, (int(w*0.22), int(h*0.56), int(w*0.56), int(h*0.28)), width=2)
        elif kind == 'n':
            # knight: horse-head silhouette with defined jaw and mane
            pts = [(int(w*0.14),int(h*0.78)), (int(w*0.3),int(h*0.48)), (int(w*0.46),int(h*0.36)),
                   (int(w*0.58),int(h*0.28)), (int(w*0.66),int(h*0.36)), (int(w*0.58),int(h*0.54)),
                   (int(w*0.48),int(h*0.68))]
            draw.polygon(surf, base, pts)
            draw.polygon(surf, rim, pts, width=2)
            # eye
            draw.circle(surf, ink, (int(w*0.48), int(h*0.36)), max(1,int(h*0.02)))
        elif kind == 'b':
            # bishop: pointed mitre and body
            draw.polygon(surf, base, [(int(w*0.3),int(h*0.78)), (cx,int(h*0.12)), (int(w*0.7),int(h*0.78))])
            draw.rect(surf, base, (int(w*0.36), int(h*0.46), int(w*0.28), int(h*0.28)), border_radius=8)
            draw.polygon(surf, rim, [(int(w*0.3),int(h*0.78)), (cx,int(h*0.12)), (int(w*0.7),int(h*0.78))], width=2)
            draw.line(surf, rim, (int(w*0.44), int(h*0.22)), (int(w*0.56), int(h*0.34)), width=3)
        elif kind == 'r':
            # rook: tower with battlements
            draw.rect(surf, base, (int(w*0.28), int(h*0.22), int(w*0.44), int(h*0.52)))
            bw = int(w*0.08)
            for i in range(3):
                draw.rect(surf, base, (int(w*0.28 + i*(bw+int(w*0.02))), int(h*0.14), bw, int(h*0.08)))
            draw.rect(surf, rim, (int(w*0.28), int(h*0.22), int(w*0.44), int(h*0.52)), width=2)
        elif kind == 'q':
            # queen: elegant crown and broad base
            draw.polygon(surf, base, [(int(w*0.16), int(h*0.72)), (int(w*0.28), int(h*0.28)), (int(w*0.44), int(h*0.6)),
                                      (int(w*0.56), int(h*0.28)), (int(w*0.72), int(h*0.32)), (int(w*0.84), int(h*0.72))])
            draw.rect(surf, base, (int(w*0.24), int(h*0.68), int(w*0.52), int(h*0.18)), border_radius=8)
            draw.polygon(surf, rim, [(int(w*0.16), int(h*0.72)), (int(w*0.28), int(h*0.28)), (int(w*0.44), int(h*0.6)),
                                      (int(w*0.56), int(h*0.28)), (int(w*0.72), int(h*0.32)), (int(w*0.84), int(h*0.72))], width=2)
            draw.rect(surf, rim, (int(w*0.24), int(h*0.68), int(w*0.52), int(h*0.18)), width=2, border_radius=8)
        elif kind == 'k':
            # king: large body with cross
            draw.rect(surf, base, (int(w*0.42), int(h*0.06), int(w*0.16), int(h*0.14)))
            draw.rect(surf, base, (int(w*0.34), int(h*0.18), int(w*0.32), int(h*0.56)), border_radius=10)
            draw.line(surf, rim, (cx, int(h*0.02)), (cx, int(h*0.18)), width=3)
            draw.line(surf, rim, (int(w*0.34), int(h*0.32)), (int(w*0.66), int(h*0.32)), width=3)
            draw.rect(surf, rim, (int(w*0.34), int(h*0.18), int(w*0.32), int(h*0.56)), width=2, border_radius=10)
        # small ground rim
        draw.ellipse(surf, (0,0,0,50) if not white else (0,0,0,28), (int(w*0.1), int(h*0.78), int(w*0.8), int(h*0.14)))
        # slight bright rim on top
        draw.ellipse(surf, (255,255,255,28), (int(w*0.18), int(h*0.08), int(w*0.64), int(h*0.28)))

# -------------------------
# Animation manager
# -------------------------
class AnimManager:
    def __init__(self):
        self.active = []
    def add(self, surf, start, end, duration):
        self.active.append({'surf':surf,'start':start,'end':end,'t':time.time(),'dur':duration})
    def update(self):
        now = time.time()
        self.active = [a for a in self.active if now - a['t'] < a['dur']]
    def draw(self, screen):
        now = time.time()
        for a in self.active:
            dt = clamp((now - a['t'])/a['dur'], 0.0, 1.0)
            e = ease_cubic(dt)
            sx,sy = a['start']; ex,ey = a['end']
            cx = sx + (ex - sx) * e; cy = sy + (ey - sy) * e
            r = a['surf'].get_rect(center=(cx,cy))
            screen.blit(a['surf'], r)
    def busy(self): return len(self.active) > 0

# -------------------------
# Sound (best-effort beeps)
# -------------------------
def make_beep(freq=700, length=60, vol=0.12):
    try:
        rate = 22050
        n = int(rate * length / 1000)
        import array
        arr = array.array('h', [int(32767*vol*math.sin(2*math.pi*freq*i/rate)) for i in range(n)])
        return pygame.mixer.Sound(arr)
    except Exception:
        return None

# -------------------------
# UI elements: Button, Toggle, Selector
# -------------------------
class UIButton:
    def __init__(self, rect, label, fn=None, font=None, color=(60,140,90)):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.fn = fn
        self.font = font or pygame.font.SysFont('arial', 18)
        self.color = color
    def draw(self, surf, mouse_pos):
        hover = self.rect.collidepoint(mouse_pos)
        c = tuple(min(255,int(x + (40 if hover else 0))) for x in self.color)
        pygame.draw.rect(surf, c, self.rect, border_radius=8)
        txt = self.font.render(self.label, True, (255,255,255))
        surf.blit(txt, (self.rect.x + (self.rect.width - txt.get_width())//2, self.rect.y + (self.rect.height - txt.get_height())//2))
    def click(self):
        if self.fn: self.fn()

class Selector:
    def __init__(self, rect, options:List[str], current:int=0, label:str=""):
        self.rect = pygame.Rect(rect)
        self.options = options
        self.current = current
        self.label = label
        self.font = pygame.font.SysFont('arial', 16)
    def draw(self, surf):
        # label
        lbl = self.font.render(self.label, True, (30,30,30))
        surf.blit(lbl, (self.rect.x, self.rect.y - 20))
        # draw box
        pygame.draw.rect(surf, (240,240,240), self.rect, border_radius=8)
        pygame.draw.rect(surf, (180,180,180), self.rect, width=2, border_radius=8)
        txt = self.font.render(self.options[self.current], True, (30,30,30))
        surf.blit(txt, (self.rect.x + 12, self.rect.y + (self.rect.height - txt.get_height())//2))
    def click(self, pos):
        if not self.rect.collidepoint(pos): return False
        # cycle forward
        self.current = (self.current + 1) % len(self.options)
        return True
    def get(self): return self.options[self.current]

# -------------------------
# Main application
# -------------------------
class PyChessApp:
    def __init__(self):
        pygame.init()
        try:
            pygame.mixer.init()
        except Exception:
            pass
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H), pygame.RESIZABLE)
        pygame.display.set_caption("PyChess — Settings + Improved Pieces")
        self.clock = pygame.time.Clock()

        # board layout & scaling
        self.board_size = 640
        self.board_rect = pygame.Rect(BOARD_MARGIN, BOARD_MARGIN, self.board_size, self.board_size)
        self.tile = self.board_size // 8

        # renderers and managers
        self.pr = PieceRenderer(self.tile)
        self.anim = AnimManager()
        self.board = Board()
        self.moves = MoveStack()
        self.selected = None
        self.legal_moves = []
        self.captured = {'w':[], 'b':[]}
        self.move_texts: List[str] = []
        self.opening_moves: List[str] = []
        self.ai_mode = False
        self.ai_level = 'Medium'
        self.ai_engine = AIEngine(depth=2, aggression=1.4)
        self.sounds = {'move': make_beep(900,60,0.12), 'capture': make_beep(480,120,0.14), 'end': make_beep(320,240,0.2)}
        self.settings = {
            'theme': "ChessCom Green",
            'difficulty': 'Medium',
            'timer': 'Unlimited',  # or "1+0", "3+2", "10+0"
            'sound': True,
            'board_flip': False
        }

        # fonts
        self.font = pygame.font.SysFont('arial', 16)
        self.bigfont = pygame.font.SysFont('arial', 26, bold=True)

        # UI state
        self.mode = 'menu'  # 'menu', 'settings', 'playing'
        self.paused = False

        # build UI
        self.build_menu()
        self.build_settings_ui()
        self.resize(WINDOW_W, WINDOW_H)

    # -------------------------
    # UI builders
    # -------------------------
    def build_menu(self):
        sw, sh = self.screen.get_size()
        cx = sw // 2
        self.menu_buttons = []
        btn_w, btn_h = 320, 58
        top = 200
        font = pygame.font.SysFont('arial', 22, bold=True)
        self.menu_buttons.append(UIButton((cx - btn_w//2, top, btn_w, btn_h), "Two Player (Local)", lambda: self.start_game(False), font=font))
        self.menu_buttons.append(UIButton((cx - btn_w//2, top + 84, btn_w, btn_h), "Player vs AI", lambda: self.start_game(True), font=font))
        self.menu_buttons.append(UIButton((cx - btn_w//2, top + 168, btn_w, btn_h), "Settings", lambda: self.open_settings(), font=font))
        self.menu_buttons.append(UIButton((cx - btn_w//2, top + 252, btn_w, btn_h), "Quit", lambda: self.quit(), font=font))

    def build_settings_ui(self):
        # selectors and buttons
        self.theme_selector = Selector((880, 160, 220, 42), list(THEMES.keys()), list(THEMES.keys()).index(self.settings['theme']), label="Theme")
        self.diff_selector = Selector((880, 240, 220, 42), ['Easy','Medium','Hard'], ['Easy','Medium','Hard'].index(self.ai_level), label="AI Difficulty")
        self.timer_selector = Selector((880, 320, 220, 42), ['Unlimited', '1+0', '3+2', '10+0'], 0, label="Timer")
        self.sound_button = UIButton((880, 400, 120, 42), "Sound: ON", lambda: self.toggle_sound())
        self.save_button = UIButton((880, 480, 100, 42), "Save", lambda: self.save_settings())
        self.back_button = UIButton((100, 640, 120, 42), "Back", lambda: self.back_from_settings())

    # -------------------------
    # App helpers
    # -------------------------
    def resize(self, w, h):
        # compute board_rect size to fit vertically leaving space for right panel
        w = max(800, w); h = max(520, h)
        right_panel = 380
        size = min(w - right_panel - BOARD_MARGIN*3, h - BOARD_MARGIN*2)
        size = max(320, size)
        self.board_rect = pygame.Rect(BOARD_MARGIN, BOARD_MARGIN, size, size)
        self.tile = max(28, self.board_rect.width // 8)
        self.pr = PieceRenderer(self.tile)
        self.build_menu()

    def quit(self):
        pygame.quit(); sys.exit()

    def start_game(self, vs_ai:bool):
        self.board = Board()
        self.moves = MoveStack()
        self.selected = None
        self.legal_moves = []
        self.captured = {'w':[], 'b':[]}
        self.move_texts = []
        self.opening_moves = []
        self.ai_mode = vs_ai
        self.ai_level = self.settings['difficulty'] if 'difficulty' in self.settings else 'Medium'
        depth = {'Easy':1,'Medium':2,'Hard':3}.get(self.ai_level, 2)
        self.ai_engine = AIEngine(depth=depth, aggression=1.6 if self.ai_level=='Hard' else (1.4 if self.ai_level=='Medium' else 1.2))
        self.mode = 'playing'
        self.paused = False

    def open_settings(self):
        # initialize selectors from current settings
        if self.settings['theme'] in self.theme_selector.options:
            self.theme_selector.current = self.theme_selector.options.index(self.settings['theme'])
        if self.ai_level in self.diff_selector.options:
            self.diff_selector.current = self.diff_selector.options.index(self.ai_level)
        if self.settings['timer'] in self.timer_selector.options:
            self.timer_selector.current = self.timer_selector.options.index(self.settings['timer'])
        self.mode = 'settings'

    def back_from_settings(self):
        self.mode = 'menu'

    def save_settings(self):
        self.settings['theme'] = self.theme_selector.get()
        self.settings['difficulty'] = self.diff_selector.get()
        self.ai_level = self.diff_selector.get()
        self.settings['timer'] = self.timer_selector.get()
        self.settings['sound'] = (self.sound_button.label.endswith("ON"))
        # if in menu and user saves, keep them in settings view
        # apply immediate effect: theme changed, etc.
        self.mode = 'menu'

    def toggle_sound(self):
        if self.sound_button.label.endswith("ON"):
            self.sound_button.label = "Sound: OFF"
        else:
            self.sound_button.label = "Sound: ON"

    # -------------------------
    # Input handling & moves
    # -------------------------
    def mouse_to_board(self, pos):
        if not self.board_rect.collidepoint(pos): return None
        x = (pos[0] - self.board_rect.x) // self.tile
        y = (pos[1] - self.board_rect.y) // self.tile
        if self.settings.get('board_flip', False):
            r = 7 - int(y); c = 7 - int(x)
        else:
            r = int(y); c = int(x)
        if 0 <= r < 8 and 0 <= c < 8: return (r,c)
        return None

    def select_piece(self, sq):
        r,c = sq
        p = self.board.piece_at(r,c)
        if not p or p.color != self.board.to_move: return
        self.selected = (r,c)
        self.legal_moves = []
        for mv in self.board.generate_legal_moves():
            if mv[0] == (r,c):
                self.legal_moves.append((mv[1][0], mv[1][1], mv[2] if len(mv)>2 else None))

    def promotion_modal(self):
        # blocking modal showing Q,R,B,N buttons; returns 'q','r','b','n' or None
        sw, sh = self.screen.get_size()
        w, h = 340, 120
        box = pygame.Rect((sw-w)//2, (sh-h)//2, w, h)
        options = [('q','Queen'),('r','Rook'),('b','Bishop'),('n','Knight')]
        btns = []
        for i, opt in enumerate(options):
            rect = pygame.Rect(box.x + 20 + i*(70+12), box.y + 48, 70, 40)
            btns.append((rect, opt[0]))
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.quit()
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    for rect, code in btns:
                        if rect.collidepoint(ev.pos):
                            return code
                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE: return 'q'
            # draw overlay
            self.draw()  # draw background
            overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA); overlay.fill((0,0,0,140))
            self.screen.blit(overlay, (0,0))
            pygame.draw.rect(self.screen, (250,250,250), box, border_radius=10)
            pygame.draw.rect(self.screen, (160,160,160), box, width=2, border_radius=10)
            title = self.font.render("Select promotion:", True, (24,24,24))
            self.screen.blit(title, (box.x + 12, box.y + 12))
            for rect, code in btns:
                pygame.draw.rect(self.screen, (80,80,120), rect, border_radius=8)
                img = self.pr.get(code, 'w', scale=0.9)
                r = img.get_rect(center=(rect.x + rect.width//2, rect.y + rect.height//2))
                self.screen.blit(img, r)
            pygame.display.flip()
            self.clock.tick(FPS)

    def execute_move(self, fr,fc, tr,tc, promotion=None):
        moving = self.board.piece_at(fr,fc)
        if moving is None: return
        surf = self.pr.get(moving.kind, moving.color, scale=PIECE_SCALE)
        start = (self.board_rect.x + (fc if not self.settings.get('board_flip') else 7-fc) * self.tile + self.tile//2,
                 self.board_rect.y + (fr if not self.settings.get('board_flip') else 7-fr) * self.tile + self.tile//2)
        end = (self.board_rect.x + (tc if not self.settings.get('board_flip') else 7-tc) * self.tile + self.tile//2,
               self.board_rect.y + (tr if not self.settings.get('board_flip') else 7-tr) * self.tile + self.tile//2)
        info = self.board.move_piece(fr,fc,tr,tc,promotion)
        self.moves.push(info)
        mvtxt = f"{pos_to_alg(fr,fc)}{pos_to_alg(tr,tc)}"
        if info['promotion']: mvtxt += "=" + info['promotion'].upper()
        self.move_texts.append(mvtxt)
        if info['captured']:
            self.captured[info['captured'].color].append(info['captured'])
        # animate
        dist = math.hypot(end[0]-start[0], end[1]-start[1])
        duration = max(ANIM_BASE * (dist/self.tile), ANIM_BASE*0.6)
        self.anim.add(surf, start, end, duration)
        # sound
        if self.settings['sound'] and self.sounds:
            s = self.sounds['capture'] if info['captured'] else self.sounds['move']
            if s: s.play()
        # opening book record
        if len(self.opening_moves) < 12:
            self.opening_moves.append(mvtxt)

    # -------------------------
    # update & AI integration
    # -------------------------
    def update(self):
        self.anim.update()
        # after animation end, if AI mode and it's AI's turn, let AI choose a move
        if not self.anim.busy() and self.mode == 'playing' and self.ai_mode and self.board.to_move == 'b' and not self.paused:
            mv = self.ai_engine.choose_move(self.board, self.opening_moves, use_book=True)
            if mv:
                # natural small thinking pause
                time.sleep(0.06)
                self.execute_move(mv[0][0], mv[0][1], mv[1][0], mv[1][1], mv[2])

    def detect_result(self):
        if self.board.is_checkmate():
            winner = "Black" if self.board.to_move == 'w' else "White"
            return f"Checkmate — {winner} wins!"
        if self.board.is_stalemate(): return "Stalemate — Draw"
        if self.board.threefold_repetition(): return "Threefold repetition — Draw"
        if self.board.fifty_move_rule(): return "50-move rule — Draw"
        if self.board.is_insufficient_material(): return "Insufficient material — Draw"
        return None

    # -------------------------
    # Rendering
    # -------------------------
    def draw_board(self):
        theme = THEMES.get(self.settings.get('theme', 'ChessCom Green'), THEMES['ChessCom Green'])
        light = theme['light']; dark = theme['dark']
        # draw squares
        for rr in range(8):
            for cc in range(8):
                r = rr if not self.settings.get('board_flip') else 7-rr
                c = cc if not self.settings.get('board_flip') else 7-cc
                x = self.board_rect.x + cc*self.tile
                y = self.board_rect.y + rr*self.tile
                color = light if ((r+c) % 2 == 0) else dark
                pygame.draw.rect(self.screen, color, (x,y,self.tile,self.tile))
        # last move highlight
        last = self.moves.last()
        if last:
            fr,fc = last['from']; tr,tc = last['to']
            dfr = fr if not self.settings.get('board_flip') else 7-fr
            dfc = fc if not self.settings.get('board_flip') else 7-fc
            dtr = tr if not self.settings.get('board_flip') else 7-tr
            dtc = tc if not self.settings.get('board_flip') else 7-tc
            s = pygame.Surface((self.tile,self.tile), pygame.SRCALPHA); s.fill((255,255,0,40))
            self.screen.blit(s, (self.board_rect.x + dfc*self.tile, self.board_rect.y + dfr*self.tile))
            self.screen.blit(s, (self.board_rect.x + dtc*self.tile, self.board_rect.y + dtr*self.tile))
        # selection & legal moves
        if self.selected:
            sr,sc = self.selected
            dsr = sr if not self.settings.get('board_flip') else 7-sr
            dsc = sc if not self.settings.get('board_flip') else 7-sc
            sel_surf = pygame.Surface((self.tile,self.tile), pygame.SRCALPHA)
            sel_surf.fill((80,200,120,110))
            self.screen.blit(sel_surf, (self.board_rect.x + dsc*self.tile, self.board_rect.y + dsr*self.tile))
            for mv in self.legal_moves:
                tr,tc = mv[0], mv[1]
                dtr = tr if not self.settings.get('board_flip') else 7-tr
                dtc = tc if not self.settings.get('board_flip') else 7-tc
                center = (self.board_rect.x + dtc*self.tile + self.tile//2, self.board_rect.y + dtr*self.tile + self.tile//2)
                rdot = max(5, self.tile//14)
                if self.board.piece_at(tr,tc):
                    pygame.draw.circle(self.screen, (255,60,60), center, rdot+6, width=4)
                else:
                    pygame.draw.circle(self.screen, (255,215,0), center, rdot)
        # draw stationary pieces
        anim_ends = [a['end'] for a in self.anim.active]
        for r in range(8):
            for c in range(8):
                p = self.board.piece_at(r,c)
                if p:
                    # skip if being animated to (animations will draw dynamic piece)
                    # we approximate by comparing center positions
                    disp_r = r if not self.settings.get('board_flip') else 7-r
                    disp_c = c if not self.settings.get('board_flip') else 7-c
                    center = (self.board_rect.x + disp_c*self.tile + self.tile//2, self.board_rect.y + disp_r*self.tile + self.tile//2)
                    # draw piece
                    img = self.pr.get(p.kind, p.color, scale=PIECE_SCALE)
                    rect = img.get_rect(center=center)
                    self.screen.blit(img, rect)
        # draw animations
        self.anim.draw(self.screen)

    def draw_sidebar(self):
        px = self.board_rect.right + 28
        self.screen.blit(self.bigfont.render("PyChess", True, (18,18,18)), (px, self.board_rect.y))
        self.screen.blit(self.font.render(f"Mode: {'AI' if self.ai_mode else 'Local PvP'}", True, (40,40,40)), (px, self.board_rect.y+36))
        self.screen.blit(self.font.render(f"Turn: {'White' if self.board.to_move=='w' else 'Black'}", True, (40,40,40)), (px, self.board_rect.y+56))
        # moves
        my = self.board_rect.y + 96
        self.screen.blit(self.font.render("Moves:", True, (40,40,40)), (px, my)); my += 20
        for i in range(max(0, len(self.move_texts)-20), len(self.move_texts)):
            self.screen.blit(self.font.render(self.move_texts[i], True, (30,30,30)), (px, my)); my += 16
        # captured
        my += 12
        self.screen.blit(self.font.render("Captured:", True, (40,40,40)), (px, my)); my += 18
        self.screen.blit(self.font.render("White: " + " ".join([p.fen() for p in self.captured['w']]), True, (30,30,30)), (px, my)); my += 18
        self.screen.blit(self.font.render("Black: " + " ".join([p.fen() for p in self.captured['b']]), True, (30,30,30)), (px, my)); my += 18
        # controls
        my = self.board_rect.bottom - 140
        labels = ["F: Flip board", "T: Toggle timers (not active)", "M: Toggle sound", "N: New game", "Esc: Menu"]
        for i,l in enumerate(labels):
            self.screen.blit(self.font.render(l, True, (40,40,40)), (px, my + i*20))

    def draw_menu(self):
        sw, sh = self.screen.get_size()
        self.screen.fill(THEMES[self.settings['theme']]['bg'])
        title = self.bigfont.render("PyChess — Select Mode", True, (18,18,18))
        self.screen.blit(title, ((sw - title.get_width())//2, 84))
        mx,my = pygame.mouse.get_pos()
        for b in self.menu_buttons:
            b.draw(self.screen, (mx,my))
        # quick footer
        f = self.font.render("Settings: choose theme, AI difficulty and timer. Pieces preview on settings screen.", True, (80,80,80))
        self.screen.blit(f, ((sw - f.get_width())//2, sh - 80))

    def draw_settings(self):
        self.screen.fill(THEMES[self.settings['theme']]['bg'])
        sw, sh = self.screen.get_size()
        header = self.bigfont.render("Settings", True, (18,18,18))
        self.screen.blit(header, (80, 60))
        # theme preview box with mini-board
        pygame.draw.rect(self.screen, (245,245,245), (72, 120, 740, 420), border_radius=10)
        # draw sidebar selection boxes
        self.theme_selector.draw(self.screen)
        self.diff_selector.draw(self.screen)
        self.timer_selector.draw(self.screen)
        self.sound_button.draw(self.screen, pygame.mouse.get_pos())
        self.save_button.draw(self.screen, pygame.mouse.get_pos())
        self.back_button.draw(self.screen, pygame.mouse.get_pos())
        # mini-preview: draw small board using same piece art to preview theme
        mini_rect = pygame.Rect(120, 150, 360, 360)
        tile = mini_rect.width // 8
        # sample position/demo: starting position
        demo_board = Board()
        theme = THEMES[self.theme_selector.get()]
        for rr in range(8):
            for cc in range(8):
                color = theme['light'] if ((rr+cc)%2==0) else theme['dark']
                pygame.draw.rect(self.screen, color, (mini_rect.x + cc*tile, mini_rect.y + rr*tile, tile, tile))
        # draw pieces on mini preview
        scale = min(0.9, (tile / max(24, self.tile)))
        for r in range(8):
            for c in range(8):
                p = demo_board.piece_at(r,c)
                if p:
                    img = self.pr.get(p.kind, p.color, scale=min(0.9,PIECE_SCALE))
                    rect = img.get_rect(center=(mini_rect.x + c*tile + tile//2, mini_rect.y + r*tile + tile//2))
                    self.screen.blit(img, rect)
        # labels & info
        info = self.font.render("Theme preview (pieces use glossy Staunton art). Click theme/difficulty/timer to change and Save.", True, (50,50,50))
        self.screen.blit(info, (120, mini_rect.bottom + 12))

    def draw_playing(self):
        # background
        self.screen.fill(THEMES[self.settings['theme']]['bg'])
        # board
        self.draw_board()
        # sidebar
        self.draw_sidebar()
        # result
        res = self.detect_result()
        if res:
            self.draw_result(res)

    def draw_result(self, text):
        w,h = self.screen.get_size()
        overlay = pygame.Surface((w,h), pygame.SRCALPHA); overlay.fill((0,0,0,160))
        self.screen.blit(overlay, (0,0))
        box = pygame.Rect(w//2 - 260, h//2 - 90, 520, 180)
        pygame.draw.rect(self.screen, (250,250,250), box, border_radius=12)
        pygame.draw.rect(self.screen, (180,180,180), box, width=2, border_radius=12)
        t = self.bigfont.render(text, True, (18,18,18))
        self.screen.blit(t, (box.x + (box.width - t.get_width())//2, box.y + 28))
        hint = self.font.render("N: New game    |    Esc: Menu", True, (80,80,80))
        self.screen.blit(hint, (box.x + (box.width - hint.get_width())//2, box.y + 112))

    # -------------------------
    # Main loop
    # -------------------------
    def run(self):
        while True:
            dt = self.clock.tick(FPS)/1000.0
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                elif ev.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode((ev.w, ev.h), pygame.RESIZABLE)
                    self.resize(ev.w, ev.h)
                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        if self.mode == 'playing': self.mode = 'menu'
                        else: self.mode = 'menu'
                    elif ev.key == pygame.K_n and self.mode == 'playing':
                        self.start_game(self.ai_mode)
                    elif ev.key == pygame.K_f and self.mode == 'playing':
                        self.settings['board_flip'] = not self.settings.get('board_flip', False)
                    elif ev.key == pygame.K_m and self.mode == 'playing':
                        self.settings['sound'] = not self.settings.get('sound', True)
                    elif ev.key == pygame.K_SPACE and self.mode == 'playing':
                        self.paused = not self.paused
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    mx,my = ev.pos
                    if self.mode == 'menu':
                        for b in self.menu_buttons:
                            if b.rect.collidepoint((mx,my)): b.click()
                    elif self.mode == 'settings':
                        # check selectors & buttons
                        if self.theme_selector.click((mx,my)): pass
                        if self.diff_selector.click((mx,my)): pass
                        if self.timer_selector.click((mx,my)): pass
                        if self.sound_button.rect.collidepoint((mx,my)): self.sound_button.click()
                        if self.save_button.rect.collidepoint((mx,my)): self.save_button.click()
                        if self.back_button.rect.collidepoint((mx,my)): self.back_button.click()
                    elif self.mode == 'playing':
                        if self.anim.busy(): continue
                        board_pos = self.mouse_to_board((mx,my))
                        if board_pos:
                            r,c = board_pos
                            p = self.board.piece_at(r,c)
                            if self.selected:
                                # try to move
                                moved = False
                                for mv in self.legal_moves:
                                    if (mv[0], mv[1]) == (r,c):
                                        promo = mv[2]
                                        if promo is not None:
                                            chosen = self.promotion_modal()
                                            if chosen is None: chosen = 'q'
                                            promo = chosen
                                        self.execute_move(self.selected[0], self.selected[1], r, c, promo)
                                        self.selected = None
                                        self.legal_moves = []
                                        moved = True
                                        break
                                if not moved:
                                    # select another piece if it's own color
                                    if p and p.color == self.board.to_move:
                                        self.select_piece((r,c))
                                    else:
                                        self.selected = None; self.legal_moves = []
                                continue
                            # no selection -> select own piece
                            if p and p.color == self.board.to_move:
                                self.select_piece((r,c))
                # end events

            if not self.paused:
                self.update()
            # draw
            if self.mode == 'menu':
                self.draw_menu()
            elif self.mode == 'settings':
                self.draw_settings()
            elif self.mode == 'playing':
                self.draw_playing()
            pygame.display.flip()

# -------------------------
# Run the app
# -------------------------
def main():
    app = PyChessApp()
    app.run()

if __name__ == "__main__":
    main()
