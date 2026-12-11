# Gesture Battle

Rock Paper Scissors against an AI, played with your hand in front of a webcam.
Flask backend, MediaPipe Hands for landmarks, a landmark-based gesture classifier, vanilla JS frontend.

## Run it

Requires Python 3.9 to 3.12 and a webcam.

```bash
cd gesture-battle
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000** and allow camera access.
Use `localhost`; browsers block camera access on plain-HTTP LAN addresses.

Run the tests (gesture classifier, no-hand handling, game rules, API):

```bash
pip install pytest
python -m pytest -q
```

## Structure

```
app.py            Flask routes (thin)
gesture.py        MediaPipe wrapper + landmark classifier
game.py           Pure game rules, scoring, persistent stats (no Flask, no vision)
static/           index.html, style.css, app.js
tests/            Pipeline tests
data/stats.json   Created on first round (saved player record)
```

## API

| Endpoint | Purpose |
|---|---|
| `POST /api/detect` | Body: raw JPEG. Returns `hand`, `gesture`, `confidence`, 21 `landmarks`, per-finger `fingers` |
| `POST /api/round` | `{"move": "rock"}` returns AI move, winner, scores |
| `GET /api/state` | Current scores and lifetime stats |
| `POST /api/reset` | Start a new match |
| `POST /api/stats/reset` | Clear saved record |

## How recognition works

1. The browser downsizes each frame to 256x192 and uploads a ~6 KB JPEG, at most one request in flight, about 10 per second. Nothing is stored.
2. MediaPipe Hands (model complexity 0, CPU) returns 21 landmarks.
3. For index, middle, ring and pinky, the classifier compares the distance wrist-to-fingertip with wrist-to-middle-joint. A ratio above 1.15 means extended. Distances make it rotation invariant.
4. Finger patterns map to gestures: none extended = rock, all four = paper, index+middle only = scissors.
5. Confidence is how strongly the finger states agree with the winning pattern. Below 60% the result is "unclear".
6. On SHOOT the app takes a majority vote of the last ~700 ms of detections, so one noisy frame can't decide a round. With no clear gesture, the round is not counted.

## Notes

- Game state is a single in-memory match per server process (built for local single-player use).
- `mediapipe==0.10.14` is pinned because it bundles the hand model offline; newer releases removed the `solutions` API and need a separate model download.
- Fonts load from Google Fonts; the UI falls back to system fonts offline.
