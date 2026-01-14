DIRECTIONS = {
    'n': [(-2,-1), (-2,1), (-1,-2), (-1,2), (1,-2), (1,2), (2,-1), (2,1)],
    'b': [(-1,-1), (-1,1), (1,-1), (1,1)],
    'r': [(-1,0), (1,0), (0,-1), (0,1)],
    'q': [(-1,-1), (-1,1), (1,-1), (1,1), (-1,0), (1,0), (0,-1), (0,1)],
    'k': [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
}
def pawn_moves(board, r, c, piece):
    moves = []
    direction = -1 if piece.color == 'w' else 1
    start_row = 6 if piece.color == 'w' else 1

    # forward
    if board.empty(r + direction, c):
        moves.append((r + direction, c))
        if r == start_row and board.empty(r + 2*direction, c):
            moves.append((r + 2*direction, c))

    # captures
    for dc in (-1, 1):
        nr, nc = r + direction, c + dc
        if board.enemy(nr, nc, piece.color):
            moves.append((nr, nc))

    return moves
def sliding_moves(board, r, c, piece, directions):
    moves = []
    for dr, dc in directions:
        nr, nc = r + dr, c + dc
        while board.in_bounds(nr, nc):
            if board.empty(nr, nc):
                moves.append((nr, nc))
            elif board.enemy(nr, nc, piece.color):
                moves.append((nr, nc))
                break
            else:
                break
            nr += dr
            nc += dc
    return moves
def _pseudo_moves(board, r, c):
    piece = board.piece_at(r, c)
    if not piece:
        return []

    if piece.kind == 'p':
        return pawn_moves(board, r, c, piece)
    if piece.kind in ('b', 'r', 'q'):
        return sliding_moves(board, r, c, piece, DIRECTIONS[piece.kind])
    if piece.kind == 'n':
        return [(r+dr, c+dc) for dr,dc in DIRECTIONS['n']
                if board.valid_target(r+dr, c+dc, piece.color)]
    if piece.kind == 'k':
        moves = [(r+dr, c+dc) for dr,dc in DIRECTIONS['k']
                if board.valid_target(r+dr, c+dc, piece.color)]
        moves += castling_moves(board, r, c, piece)
        return moves

    return []


def generate_moves(board, r, c):
    piece = board.piece_at(r, c)
    if not piece:
        return []

    color = piece.color
    legal = []
    for tr, tc in _pseudo_moves(board, r, c):
        snapshot = board.clone()
        snapshot.move_raw((r, c), (tr, tc))
        if not snapshot.king_in_check(color):
            legal.append((tr, tc))
    return legal
def castling_moves(board, r, c, piece):
    moves = []
    # Implement castling check
    # Note: This requires board.castling state which we will add to Board class
    if piece.kind != 'k':
        return []

    moves = []
    color = piece.color
    back_rank = 7 if color == 'w' else 0

    # Ensure castling rights exist (will be added to Board)
    if not hasattr(board, 'castling'):
        return []

    # King-side
    if board.castling[color]['k']:
        if board.empty(back_rank, 5) and board.empty(back_rank, 6):
            if not board.square_attacked(back_rank, 4, color) and \
               not board.square_attacked(back_rank, 5, color) and \
               not board.square_attacked(back_rank, 6, color):
                moves.append((back_rank, 6))

    # Queen-side
    if board.castling[color]['q']:
        if board.empty(back_rank, 1) and board.empty(back_rank, 2) and board.empty(back_rank, 3):
             if not board.square_attacked(back_rank, 4, color) and \
                not board.square_attacked(back_rank, 3, color) and \
                not board.square_attacked(back_rank, 2, color):
                moves.append((back_rank, 2))

    return moves
