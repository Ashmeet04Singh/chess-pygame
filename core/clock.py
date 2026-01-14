class ChessClock:
    def __init__(self, time_seconds=600, increment=0):
        self.times = {'w': time_seconds, 'b': time_seconds}
        self.increment = increment
        self.last_update = None
        self.active_color = 'w'
        self.game_over = False

    def start(self, current_time):
        self.last_update = current_time

    def update(self, current_time):
        if self.game_over or self.last_update is None:
            return

        dt = (current_time - self.last_update) / 1000.0 # Convert ms to seconds
        self.times[self.active_color] -= dt
        self.last_update = current_time

        if self.times[self.active_color] <= 0:
            self.times[self.active_color] = 0
            self.game_over = True
            return True # Flag flag fall

        return False

    def switch_turn(self):
        self.times[self.active_color] += self.increment
        self.active_color = 'b' if self.active_color == 'w' else 'w'

    def get_time_string(self, color):
        t = int(self.times[color])
        mins = t // 60
        secs = t % 60
        return f"{mins:02}:{secs:02}"
