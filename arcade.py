import math
import time
from datetime import datetime

from widgets import RED


class Arcade:
    def begin(self):
        self.start = None
        self.last_tick = None
        self.finished = False
        self.correct = self.errors = self.combo = self.best = self.count = (
            self.score
        ) = 0
        self.timer.setStyleSheet("")
        self.timer.setText({3: "60 秒", 4: "0 / 20"}.get(self.mode, ""))

    def score_key(self, ok, play=True):
        if not ok:
            self.errors += 1
            self.combo = 0
            if play:
                self.audio.play("error")
            return
        self.correct += 1
        self.combo += 1
        self.best = max(self.best, self.combo)
        self.score += 10 + min(self.combo, 50)
        if play:
            self.audio.play("type")
        if play and self.combo % 5 == 0:
            self.audio.play("combo")
            if self.mode == 3:
                self.deadline += 2

    def update_clock(self):
        now = time.monotonic()
        if self.mode == 4:
            self.timer.setText(f"{self.count} / 20     {now - self.start:.1f} s")
            return
        left = math.ceil(self.deadline - now)
        if left <= 0:
            self.finish(now)
            return
        if left <= 10 and left != self.last_tick:
            self.audio.play("tick")
        self.last_tick = left
        self.timer.setText(f"{left} 秒")
        self.timer.setStyleSheet(
            "color:white;background:#be2446;padding:5px"
            if left <= 10 and int(now * 4) % 2
            else ("color:" + RED if left <= 10 else "")
        )

    def finish(self, now):
        self.clock.stop()
        self.finished = True
        elapsed = max(0.001, now - self.start)
        accuracy = round(100 * self.correct / max(1, self.correct + self.errors), 2)
        cpm = round(60 * self.correct / elapsed)
        name = ("sprint" if self.mode == 4 else "60s") + (
            "_ime" if self.box.ime else "_romaji"
        )
        result = {
            "mode": name,
            "date": datetime.now().isoformat(timespec="seconds"),
            "seconds": round(elapsed, 3),
            "score": self.score,
            "questions": self.count,
            "accuracy": accuracy,
            "cpm": cpm,
            "max_combo": self.best,
        }
        pb = self.data["pb"].get(name)
        record = not pb or (
            result["seconds"] < pb["seconds"]
            if self.mode == 4
            else self.score > pb["score"]
        )
        if record:
            self.data["pb"][name] = result
        self.data["history"].append(result)
        self.persist()
        self.report(result, record)
