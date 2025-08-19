# Chessboard Analyzer Server (FastAPI)

This FastAPI service takes a photo of a chessboard, recognizes the position, builds a FEN, asks Stockfish for a best move and evaluation, and returns JSON including a simple win probability estimate.

## Requirements
- Python 3.10+
- System Stockfish engine installed and on PATH, or configure `STOCKFISH_PATH`
- Vendored recognizer cloned locally (see below)

## Install
```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Stockfish
- macOS: `brew install stockfish`
- Linux: use your package manager or download a binary from the Stockfish site
- If not on PATH, set `STOCKFISH_PATH` to the full path, e.g.:
  - Bash: `export STOCKFISH_PATH=/usr/local/bin/stockfish`
  - Fish: `set -x STOCKFISH_PATH /usr/local/bin/stockfish`

## Recognizer (vendor)
This project shells out to an external board recognizer. Fetch it into the vendor folder:
```
# From Documents root
cd chessAI/server
git clone https://github.com/linrock/chessboard-recognizer vendor/chessboard-recognizer

# Or, if you're already in chessAI/
cd server
git clone https://github.com/linrock/chessboard-recognizer vendor/chessboard-recognizer
```
Then follow that repository’s README to download and place the pretrained weights in the correct subfolder (often under something like `models/` or as instructed). If the script is located elsewhere, set `RECOGNIZER_SCRIPT` to its path, e.g.:
```
export RECOGNIZER_SCRIPT="/full/path/to/recognize.py"
```

## Run
```
# From Documents root
cd chessAI/server
uvicorn server:app --reload --port 8000

# Or, if you're already in chessAI/
cd server
uvicorn server:app --reload --port 8000
```

## API
- POST `/analyze?turn=white|black` (default `white`)
  - multipart form with field `file` containing a JPG/PNG/HEIC(HEIF) board photo
  - returns JSON:
```
{
  "fen": "<final_fen>",
  "bestMove": "e2e4",
  "eval": {"type":"cp","value":85},
  "winProb": {"white":0.58, "black":0.42}
}
```

## Test
```
curl -F "file=@/absolute/path/to/board.jpg" \
  "http://localhost:8000/analyze?turn=white"
```

You can also upload HEIC/HEIF from iPhones (requires `pillow-heif`, included in `requirements.txt`).

## Notes
- No castling rights are inferred (set to "-"), and no en passant square is set. This minimizes illegal FEN issues from recognition.
- Win probability is a heuristic mapping from centipawns (logistic with scale ~300). Mate scores are approximated as ~0.99 for the mating side.
- If you see recognizer errors, ensure the pretrained weights are present per the vendor’s instructions and that the image clearly shows all 64 squares.
