import re
import math


FEN_PIECE_RE = re.compile(r"^([pnbrqkPNBRQK1-8]{1,8}/){7}[pnbrqkPNBRQK1-8]{1,8}$")


def is_valid_piece_placement(piece: str) -> bool:
    """Validate FEN piece placement field.

    - Regex shape: 8 ranks separated by '/'; ranks contain pieces or 1-8 digits
    - Each rank must sum to exactly 8 squares.
    """
    if not isinstance(piece, str) or not FEN_PIECE_RE.match(piece):
        return False

    def rank_ok(rank: str) -> bool:
        total = 0
        for ch in rank:
            if ch.isdigit():
                total += int(ch)
            else:
                total += 1
        return total == 8

    ranks = piece.split("/")
    if len(ranks) != 8:
        return False
    return all(rank_ok(r) for r in ranks)


def build_fen(piece: str, side: str) -> str:
    """Build a minimal legal FEN from piece placement and side.

    We avoid inferring castling or en passant: "- - 0 1".
    """
    s = side.lower()
    if s not in ("white", "black"):
        raise ValueError("side must be 'white' or 'black'")
    turn = "w" if s == "white" else "b"
    return f"{piece} {turn} - - 0 1"


def cp_to_white_prob(cp: int, side: str) -> float:
    """Convert centipawn eval to White win probability via logistic mapping.

    The engine eval is from side-to-move perspective; adjust to White's.
    p = 1 / (1 + exp(-(cp_adj)/300))
    """
    s = side.lower()
    if s not in ("white", "black"):
        raise ValueError("side must be 'white' or 'black'")

    cp_adj = cp if s == "white" else -cp
    p = 1.0 / (1.0 + math.exp(-(cp_adj) / 300.0))
    # Clamp to [0,1]
    return max(0.0, min(1.0, float(p)))

