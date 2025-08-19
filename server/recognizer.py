import os
import re
import sys
import subprocess
from typing import Optional


FEN_PIECE_RE = re.compile(r"^([pnbrqkPNBRQK1-8]{1,8}/){7}[pnbrqkPNBRQK1-8]{1,8}$")


def _extract_piece_placement(text: str) -> Optional[str]:
    """Extract the FEN piece placement (first field) from recognizer output.

    The vendor may output either a full FEN or just the piece placement.
    We try the following in order:
      - Split on any whitespace and test the first token for piece placement format
      - Scan all tokens for something that matches piece placement
    """
    if not text:
        return None
    tokens = re.split(r"\s+", text.strip())
    for tok in tokens:
        if FEN_PIECE_RE.match(tok):
            return tok
    return None


def recognize_piece_placement(image_path: str) -> str:
    """Run the vendored chessboard recognizer to obtain FEN piece placement.

    Looks for a script path via RECOGNIZER_SCRIPT env var; otherwise uses
    vendor/chessboard-recognizer/recognize.py. The command executed is:

        <python> <recognizer_script> --image <image_path>

    We capture stdout and parse a FEN piece placement string from it.
    """
    script_path = os.getenv(
        "RECOGNIZER_SCRIPT",
        os.path.join(os.path.dirname(__file__), "vendor", "chessboard-recognizer", "recognize.py"),
    )

    if not os.path.isfile(script_path):
        raise RuntimeError(
            f"Recognizer script not found at '{script_path}'. Did you clone the vendor repo and download weights?"
        )

    cmd = [sys.executable, script_path, "--image", image_path]
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            text=True,
        )
    except Exception as e:
        raise RuntimeError(f"Failed to execute recognizer: {e}")

    if proc.returncode != 0:
        err = (proc.stderr or "").strip()
        out = (proc.stdout or "").strip()
        raise RuntimeError(f"Recognizer exited with code {proc.returncode}: {err or out}")

    piece = _extract_piece_placement(proc.stdout)
    if not piece:
        raise RuntimeError("Could not parse piece placement from recognizer output.")
    return piece

