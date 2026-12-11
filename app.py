from flask import Flask, jsonify, request, send_from_directory
from game import Game, MOVES
from gesture import HandDetector

app = Flask(__name__, static_folder="static", static_url_path="/static")
game = Game()
_detector = None


def detector():
    global _detector  # lazy so the page loads instantly and tests can import app
    if _detector is None:
        _detector = HandDetector()
    return _detector


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.post("/api/detect")
def detect():
    """Body: raw JPEG bytes (small frame). Returns gesture, confidence, landmarks."""
    data = request.get_data()
    if not data:
        return jsonify(error="Empty frame"), 400
    try:
        return jsonify(detector().detect_jpeg(data))
    except ValueError as e:
        return jsonify(error=str(e)), 400


@app.post("/api/round")
def play_round():
    move = (request.get_json(silent=True) or {}).get("move")
    if move not in MOVES:
        return jsonify(error="move must be rock, paper or scissors"), 400
    try:
        return jsonify(game.play(move))
    except RuntimeError as e:
        return jsonify(error=str(e)), 409


@app.get("/api/state")
def state():
    return jsonify(game.snapshot())


@app.post("/api/reset")
def reset():
    game.new_match()
    return jsonify(game.snapshot())


@app.post("/api/stats/reset")
def reset_stats():
    game.reset_stats()
    return jsonify(game.snapshot())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, threaded=True)
