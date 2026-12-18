"""Select an eligible sentence without changing the current question."""

import random
from datetime import datetime

import library as db
import schedule
from practice import options


class Selection:
    def choose_level(self, c):
        if self.speed:
            return 1
        lv = self.config["level"] or self.data["sentences"].get(c["id"], {}).get(
            "currentLevel", 1
        )
        if not options(c, lv):
            return 6 if not self.config["level"] else None
        return lv

    def select_card(self):
        pool = [
            c
            for c in self.deck
            if (self.mode not in (0, 1) or c["type"] == ("word", "grammar")[self.mode])
            and self.choose_level(c)
        ]
        if not pool:
            return None
        states = self.data["sentences"]
        now = datetime.now()

        def weakness(c):
            s = states.get(c["id"], {})
            old = self.data["cards"].get(c["text"])
            return (
                (db.weight(old) if old else 1)
                + 4 * s.get("incorrectAttempts", 0) / max(1, s.get("totalAttempts", 0))
                + min(3, s.get("hintCount", 0))
            )

        if self.mode == 2:
            weak = [
                c
                for c in pool
                if self.data["cards"].get(c["text"], {}).get("errors")
                or states.get(c["id"], {}).get("hintCount")
                or states.get(c["id"], {}).get("incorrectAttempts")
                or schedule.due(states.get(c["id"]), now)
            ]
            pool = weak or pool
        if not self.speed and self.config["level"] == 6:
            remembered = [
                c
                for c in pool
                if c["id"] in states
                or self.data["cards"].get(c["text"], {}).get("clears")
            ]
            if remembered:
                pool = remembered
        for key in reversed(self.recent):
            if len(pool) > 1:
                pool = [c for c in pool if c["id"] != key]
        if self.mode in (2, 5):
            due = [c for c in pool if schedule.due(states.get(c["id"]), now)]
            new = [c for c in pool if c["id"] not in states]
            pool = due or (new if self.mode == 5 else []) or pool
            if self.mode == 5 and not due and new and self.config["demo"]:
                pool = [c for c in pool if c.get("schemaVersion") == 2] or pool
        return random.choices(
            pool, [weakness(c) for c in pool] if self.mode == 2 else None
        )[0]
