from dataclasses import dataclass

@dataclass
class Move:
    fr: tuple
    to: tuple
    promotion: str = None
