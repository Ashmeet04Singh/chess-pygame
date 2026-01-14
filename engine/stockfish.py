import subprocess
import time
import os
import threading

class StockfishEngine:
    def __init__(self, path="stockfish.exe"):
        self.process = None
        self.path = path
        self.ready = False
        self.current_eval = 0.0
        self._start_engine()

    def _start_engine(self):
        try:
            if not os.path.exists(self.path):
                # Fallback path logic could go here
                print(f"Stockfish not found at {self.path}")
                return

            self.process = subprocess.Popen(
                self.path,
                universal_newlines=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            self._write("uci")
            if self._wait_for("uciok"):
                self.ready = True
                print("Stockfish Engine Ready")
        except Exception as e:
            print(f"Failed to start Stockfish: {e}")

    def _write(self, cmd):
        if self.process and self.process.poll() is None:
            self.process.stdin.write(f"{cmd}\n")
            self.process.stdin.flush()

    def _wait_for(self, token, timeout=2.0):
        start = time.time()
        while time.time() - start < timeout:
            line = self.process.stdout.readline()
            if token in line:
                return True
        return False

    def get_best_move(self, fen, depth=10):
        if not self.ready:
            return None

        self._write(f"position fen {fen}")
        self._write(f"go depth {depth}")
        
        # Determine turn from FEN for score normalization
        turn = 'w'
        try:
            if ' b ' in fen: turn = 'b'
        except: pass

        best_move = None
        while True:
            line = self.process.stdout.readline().strip()
            
            # Parse Eval
            if line.startswith('info') and 'score' in line:
                try:
                    parts = line.split()
                    idx = parts.index('score')
                    type_ = parts[idx+1] # cp or mate
                    val = int(parts[idx+2])
                    
                    # Normalize: Stockfish gives score relative to side to move.
                    # We want Absolute (White +, Black -)
                    if turn == 'b':
                        val = -val

                    if type_ == 'mate':
                        # Mate in X. Large value.
                        self.current_eval = 2000 if val > 0 else -2000
                    else:
                        # centipawns
                        self.current_eval = val / 100.0
                except:
                    pass

            if line.startswith("bestmove"):
                try:
                    best_move = line.split()[1]
                except: pass
                break
            if not line:
                break
        return best_move

    def quit(self):
        if self.process:
            self._write("quit")
            self.process.terminate()

    def is_available(self):
        return self.ready
