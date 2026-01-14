class Game:
    def __init__(self):
        self.board = Board()

    def legal_moves(self, r, c):
        from core.rules import generate_moves
        legal = []
        for tr, tc in generate_moves(self.board, r, c):
            snapshot = self.board.clone()
            self.board.move_raw((r,c), (tr,tc))
            if not self.board.king_in_check(snapshot.to_move):
                legal.append((tr, tc))
            self.board = snapshot
        return legal
