"""Pure game logic: no Flask, no vision."""
import json
import os
import random
import threading

MOVES = ("rock", "paper", "scissors")
BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
WIN_SCORE = 5
STATS_FILE = os.path.join(os.path.dirname(__file__), "data", "stats.json")
DEFAULT_STATS = {"matches": 0, "player_matches": 0, "ai_matches": 0,
                 "rounds_won": 0, "rounds_lost": 0, "rounds_drawn": 0, "best_streak": 0}


def decide(player, ai):
    if player == ai:
        return "draw"
    return "player" if BEATS[player] == ai else "ai"


class Game:
    def __init__(self, stats_file=STATS_FILE, rng=None):
        self.stats_file, self.rng, self._lock = stats_file, rng or random.Random(), threading.Lock()
        self.stats = self._load()
        self.new_match()

    def _load(self):
        try:
            with open(self.stats_file) as f:
                return {**DEFAULT_STATS, **json.load(f)}
        except (OSError, ValueError):
            return dict(DEFAULT_STATS)

    def _save(self):
        os.makedirs(os.path.dirname(self.stats_file), exist_ok=True)
        with open(self.stats_file, "w") as f:
            json.dump(self.stats, f)

    def new_match(self):
        self.scores = {"player": 0, "ai": 0, "draws": 0}
        self.round, self.champion, self.streak = 0, None, 0

    def play(self, player_move):
        with self._lock:
            if player_move not in MOVES:
                raise ValueError("Invalid move")
            if self.champion:
                raise RuntimeError("Match is over. Start a new match.")
            ai_move = self.rng.choice(MOVES)
            winner = decide(player_move, ai_move)
            self.round += 1
            s = self.stats
            if winner == "player":
                self.scores["player"] += 1; s["rounds_won"] += 1; self.streak += 1
                s["best_streak"] = max(s["best_streak"], self.streak)
            elif winner == "ai":
                self.scores["ai"] += 1; s["rounds_lost"] += 1; self.streak = 0
            else:
                self.scores["draws"] += 1; s["rounds_drawn"] += 1
            for side in ("player", "ai"):
                if self.scores[side] >= WIN_SCORE:
                    self.champion = side
                    s["matches"] += 1; s[side + "_matches"] += 1
            self._save()
            return {"player_move": player_move, "ai_move": ai_move, "winner": winner, **self.snapshot()}

    def snapshot(self):
        return {"scores": dict(self.scores), "round": self.round, "champion": self.champion,
                "win_score": WIN_SCORE, "stats": dict(self.stats)}

    def reset_stats(self):
        with self._lock:
            self.stats = dict(DEFAULT_STATS); self._save()
