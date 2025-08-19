# Expo App (React Native)

A minimal single-screen app to pick a board photo, upload to the server, and display the JSON response and best move.

## Setup
```
npm install
```

## Run
```
# From Documents root
cd chessAI/app
npx expo start

# Or, if you're already in chessAI/
cd app
npx expo start
```
- Use a simulator or a physical device.
- Ensure the device can reach your server’s LAN IP.
- Edit `SERVER_URL` at the top of `App.tsx`. For iOS simulator, `http://localhost:8000` works. For a real device, replace `localhost` with your computer’s LAN IP (e.g., `http://192.168.1.23:8000`).

## Troubleshooting
- iOS Simulator can access `localhost` on the host, but Android emulator may need `http://10.0.2.2:8000`.
- Real devices must be on the same Wi‑Fi as your computer, and you must use the computer’s LAN IP.
- If uploads fail, check the server logs and ensure CORS is not blocking requests in your environment (FastAPI default is permissive for simple POSTs).
