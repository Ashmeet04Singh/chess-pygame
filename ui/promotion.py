class PromotionMenu:
    def __init__(self):
        self.options = ['q','r','b','n']

    def draw(self, screen, x, y, renderer, color):
        for i, p in enumerate(self.options):
            img = renderer.get(p, color)
            screen.blit(img, (x + i*80, y))

    def pick(self, mouse_x, x):
        return self.options[(mouse_x - x)//80]
if promotion_pending:
    promo.draw(screen, 300, 300, pieces, board.to_move)
