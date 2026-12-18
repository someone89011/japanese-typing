"""Review intervals are in minutes. All timestamps use local time."""

from collections import Counter
from datetime import datetime, timedelta

from practice import options

INTERVALS = (1, 10, 1440, 5760)
RESULTS = {
    "copy": "跟打完成",
    "independent": "獨立答啱",
    "assisted": "使用提示",
    "revealed": "查看答案",
    "incorrect": "答錯",
}


def due(state, now):
    return bool(state and state.get("nextReviewAt", "") <= now.isoformat())


def interval(rating, previous):
    base = INTERVALS[rating - 1]
    return base if rating < 3 else min(525600, max(base, previous * (rating - 1)))


def rate(state, event, rating):
    event["rating"] = rating
    minutes = interval(rating, event["previousInterval"])
    if event["result"] in ("incorrect", "revealed"):
        minutes = min(minutes, 10)
    state["reviewInterval"] = minutes
    state["nextReviewAt"] = (
        datetime.fromisoformat(event["at"]) + timedelta(minutes=minutes)
    ).isoformat()


def record(data, q, errors, seconds, wrong=False, now=None):
    now = now or datetime.now()
    key = q.card["id"]
    state = data.setdefault("sentences", {}).setdefault(
        key,
        {
            "sentenceId": key,
            "currentLevel": 1,
            "totalAttempts": 0,
            "independentCorrect": 0,
            "assistedCorrect": 0,
            "incorrectAttempts": 0,
            "consecutiveCorrect": 0,
            "failures": 0,
            "hintCount": 0,
            "chunkProgress": {},
            "reviewInterval": 0,
        },
    )
    result = (
        "incorrect"
        if wrong
        else "revealed"
        if q.revealed
        else "assisted"
        if q.hint_count or q.voice
        else "copy"
        if q.level <= 2
        else "incorrect"
        if errors
        else "independent"
    )
    state["totalAttempts"] += 1
    state["hintCount"] += q.hint_count
    state["lastReviewedAt"] = now.isoformat()
    state["independentCorrect"] += int(result == "independent")
    state["assistedCorrect"] += int(result == "assisted")
    state["incorrectAttempts"] += int(result == "incorrect")
    state["failures"] = state["failures"] + 1 if result == "incorrect" else 0
    lv = state["currentLevel"]
    streak = (
        state["consecutiveCorrect"] + 1
        if result == "independent" and q.level == lv
        else 0
    )
    if state["failures"] >= 2 and q.level <= lv:
        lv = max(1, lv - 1)
        state["failures"] = 0
    elif (result == "copy" and q.level == lv and not errors) or streak >= 2:
        lv = min(6, lv + 1)
        streak = 0
    if lv in (3, 4, 5) and not options(q.card, lv):
        lv = 2 if q.level == 6 and lv == 5 else 6
    state.update(currentLevel=lv, consecutiveCorrect=streak)
    for n, parts in enumerate(q.blanks or [q.parts]):
        for part in parts:
            if part["type"] == "punctuation":
                continue
            cs = state["chunkProgress"].setdefault(
                part["id"], {"attempts": 0, "correct": 0, "hints": 0}
            )
            cs["attempts"] += 1
            cs["correct"] += int(result == "independent")
            cs["hints"] += q.hint_uses.get(n, 0)
    event = {
        "at": now.isoformat(),
        "sentenceId": key,
        "level": q.level,
        "scope": "blank" if q.local else "full",
        "result": result,
        "seconds": round(seconds, 2),
        "new": state["totalAttempts"] == 1,
        "errors": errors,
        "hintCount": q.hint_count,
        "highestHint": q.highest,
        "revealed": q.revealed,
        "voice": q.voice,
        "independent": result == "independent",
        "previousInterval": state["reviewInterval"],
        "hints": [
            "".join(p["jp"] for p in parts)
            for n, parts in enumerate(q.blanks or [q.parts])
            for _ in range(q.hint_uses.get(n, 0))
        ],
    }
    data.setdefault("events", []).append(event)
    rate(
        state,
        event,
        1
        if result in ("incorrect", "revealed")
        else 2
        if errors or result == "assisted"
        else 3,
    )
    return event


def stats(data, cards, now=None):
    now = now or datetime.now()
    today = now.date()
    days = Counter()
    counts = Counter()
    hints = Counter()
    streak = seconds = new = recalls = 0
    events = data.get("events", [])
    for e in events:
        day = datetime.fromisoformat(e["at"]).date()
        days[day] += 1
        streak = streak + 1 if e["independent"] else 0
        hints.update(e["hints"])
        if day == today:
            new += e["new"]
            counts[e["result"]] += 1
            seconds += e["seconds"]
            recalls += e["level"] >= 3
    run = 0
    end = today if today in days else today - timedelta(days=1)
    while end - timedelta(days=run) in days:
        run += 1
    states = [data.get("sentences", {}).get(c["id"], {}) for c in cards]
    return {
        "today": days[today],
        "new": new,
        "counts": counts,
        "seconds": int(seconds),
        "streak": streak,
        "run": run,
        "due": sum(due(s, now) for s in states),
        "hints": hints.most_common(5),
        "levels": Counter(s.get("currentLevel", 1) for s in states),
        "accuracy": f"{counts['independent'] / recalls:.0%}" if recalls else "—",
        "assisted": f"{counts['assisted'] / days[today]:.0%}" if days[today] else "—",
        "week": [
            (d.strftime("%m/%d"), days[d])
            for d in (today - timedelta(days=i) for i in reversed(range(7)))
        ],
    }
