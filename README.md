# Chessboard Photo → Best Move (MVP)

A minimal, working MVP that turns a photo of a chessboard into a best‑move suggestion with win probabilities.

```
+--------------+       +----------------------+       +-------------------+
|   Phone App  |  -->  |   FastAPI Server     |  -->  |   Stockfish       |
| (Expo RN)    |       |  (image → FEN → eval)|       |  (best move + eval)|
+--------------+       +----------------------+       +-------------------+
         ^                         |
         |                         v
         +------------------  Chessboard Recognizer  (FEN piece placement)
```

## Quickstart
1) Start the server
- Install Python deps and Stockfish, fetch recognizer (see `server/README.md`).
- From Documents root: `cd chessAI/server && uvicorn server:app --reload --port 8000`
- From inside repo root (this folder): `cd server && uvicorn server:app --reload --port 8000`

- 2) Start the app
- From Documents root: `cd chessAI/app && npm install && npx expo start`
- From inside repo root (this folder): `cd app && npm install && npx expo start`
- Update `SERVER_URL` in `app/App.tsx` to point at your server (LAN IP if testing on device).

3) Use it
- Take or pick a clear, unobstructed board photo with all 64 squares visible.
- The app uploads the photo and shows JSON including `bestMove`, `eval`, and `winProb`.

## Notes
- Side-to-move defaults to `white` in this MVP; you can pass `?turn=black` to the server or extend the app with a toggle.
- Win probabilities are a simple logistic mapping from centipawns; calibration can improve later.
- Castling/en passant are not inferred (set to `-`) to avoid illegal rights from recognition noise.
 - Server accepts JPEG, PNG, and HEIC/HEIF (iPhone) and converts to JPEG internally.

## Repo Layout
- `server/` FastAPI service: image → FEN → Stockfish → JSON
- `app/` Expo React Native app: pick photo, POST to server, display JSON
