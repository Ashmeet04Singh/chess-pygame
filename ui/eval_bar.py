class EvalBar:
    def __init__(self, x, y, h):
        self.rect = pygame.Rect(x, y, 20, h)

    def draw(self, screen, score):
        score = max(-1000, min(1000, score))
        mid = self.rect.centery
        offset = int(score / 1000 * (self.rect.height // 2))

        pygame.draw.rect(screen, (0,0,0), self.rect)
        pygame.draw.rect(
            screen,
            (255,255,255),
            (self.rect.x, mid - offset, self.rect.width, offset)
        )
score = ai.evaluate(board.to_fen())
eval_bar.draw(screen, score)
