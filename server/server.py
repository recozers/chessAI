import os
import math
import shutil
import tempfile
from typing import Literal

from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.responses import JSONResponse
from PIL import Image, ImageOps
import io
import chess
from stockfish import Stockfish

# Enable HEIC/HEIF decoding if pillow-heif is available
try:
    import pillow_heif  # type: ignore

    pillow_heif.register_heif_opener()
except Exception:
    # Optional; if not installed, HEIC uploads will fail with a clear message
    pass

from recognizer import recognize_piece_placement
from utils import build_fen, is_valid_piece_placement, cp_to_white_prob


app = FastAPI(title="Chessboard Analyzer", version="0.1.0")


def _save_upload_as_image(upload: UploadFile) -> str:
    # Accept JPEG, PNG, and HEIC/HEIF. Other types will try to decode via Pillow.
    allowed = {
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/heic",
        "image/heif",
        "image/heif-sequence",
    }

    try:
        data = upload.file.read()
    except Exception:
        raise HTTPException(status_code=422, detail="Failed to read uploaded file.")

    # Decode with Pillow (pillow-heif plugin enables HEIC/HEIF)
    try:
        im = Image.open(io.BytesIO(data))
        im = ImageOps.exif_transpose(im)
    except Exception as e:
        # Provide a specific hint if HEIC and plugin missing
        ct = upload.content_type or ""
        if ct in {"image/heic", "image/heif", "image/heif-sequence"}:
            raise HTTPException(status_code=422, detail="HEIC not supported: install pillow-heif in the server environment.")
        raise HTTPException(status_code=422, detail=f"Invalid image file: {e}")

    # Convert to RGB and save as JPEG for downstream tools
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    elif im.mode == "L":
        im = im.convert("RGB")

    tmpdir = tempfile.mkdtemp(prefix="chess-analyze-")
    path = os.path.join(tmpdir, "upload.jpg")
    try:
        im.save(path, format="JPEG", quality=85, optimize=True)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Failed to encode image: {e}")
    return path


def _init_stockfish() -> Stockfish:
    sf_path = os.getenv("STOCKFISH_PATH", "stockfish")
    params = {"Threads": 2, "Hash": 128}
    try:
        sf = Stockfish(path=sf_path, parameters=params)
    except Exception as e:
        # Wrap constructor errors with a clearer message
        raise HTTPException(status_code=500, detail=f"Failed to start Stockfish: {e}")
    return sf


@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    turn: Literal["white", "black"] = Query("white"),
):
    image_path = None
    tmpdir = None
    try:
        # 1) Save upload to temp
        image_path = _save_upload_as_image(file)
        tmpdir = os.path.dirname(image_path)

        # 2) Recognize piece placement from vendor recognizer
        try:
            piece = recognize_piece_placement(image_path)
        except Exception as e:
            raise HTTPException(status_code=422, detail=f"Recognizer failed: {e}")

        if not piece or not is_valid_piece_placement(piece):
            raise HTTPException(status_code=422, detail="Recognizer produced invalid board piece placement.")

        # 3) Build full FEN
        fen = build_fen(piece, turn)

        # Validate FEN via python-chess
        try:
            _ = chess.Board(fen)
        except Exception as e:
            raise HTTPException(status_code=422, detail=f"Invalid FEN constructed: {e}")

        # 4) Call Stockfish for best move
        sf = _init_stockfish()
        if not sf.set_fen_position(fen):
            raise HTTPException(status_code=422, detail="Stockfish rejected FEN position.")

        best_move = sf.get_best_move_time(400)  # ~400ms for deterministic latency
        if best_move is None:
            raise HTTPException(status_code=500, detail="Stockfish did not return a best move.")

        # 5) Get evaluation
        try:
            evaluation = sf.get_evaluation()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get evaluation: {e}")

        # 6) Convert to win probabilities
        win_prob = {"white": None, "black": None}
        eval_out = None
        if evaluation and evaluation.get("type") == "mate":
            mate_in = int(evaluation.get("value", 0))
            # Positive means side-to-move mates; negative means gets mated
            if mate_in == 0:
                # Unclear, fall back to 0.5
                p_white = 0.5
            else:
                white_mating = (turn == "white" and mate_in > 0) or (turn == "black" and mate_in < 0)
                p_white = 0.99 if white_mating else 0.01
            win_prob = {"white": round(p_white, 4), "black": round(1 - p_white, 4)}
            eval_out = {"type": "mate", "value": int(evaluation.get("value", 0))}
        else:
            cp = int(evaluation.get("value", 0)) if evaluation else 0
            p_white = cp_to_white_prob(cp, turn)
            win_prob = {"white": round(p_white, 4), "black": round(1 - p_white, 4)}
            eval_out = {"type": "cp", "value": cp}

        # 7) Response
        return JSONResponse(
            {
                "fen": fen,
                "bestMove": best_move,
                "eval": eval_out,
                "winProb": win_prob,
            }
        )

    finally:
        # Cleanup temp files/dir
        try:
            if tmpdir and os.path.isdir(tmpdir):
                shutil.rmtree(tmpdir, ignore_errors=True)
        except Exception:
            pass
