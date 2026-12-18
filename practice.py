"""One immutable mask selection per question. Presentation never selects masks."""

import random
from dataclasses import dataclass
from itertools import combinations

from model import TYPES
from romaji import Engine, clean

NAMES = ["完整跟打", "閱讀跟打", "詞組填空", "文法填空", "多重填空", "完全默寫"]
VOCAB = {"noun", "phrase", "adjective", "expression", "adverb"}
GRAMMAR = {"grammar", "verb", "particle"}


@dataclass(frozen=True, order=True)
class Span:
    start: int
    end: int
    kind: str


def options(card, level):
    if level not in (3, 4, 5):
        return [()]
    parts = card["chunks"]
    ids = [p["id"] for p in parts]
    spans = [Span(i, i + 1, p["type"]) for i, p in enumerate(parts) if p["maskable"]]
    for group in card["maskGroups"]:
        refs = group["chunkIds"]
        spans.append(Span(ids.index(refs[0]), ids.index(refs[-1]) + 1, group["type"]))
    total = sum(p["type"] != "punctuation" for p in parts)
    spans = [s for s in spans if s.end - s.start < total]
    if level == 5:
        return [
            (a, b)
            for a, b in combinations(sorted(spans), 2)
            if a.end <= b.start and a.end - a.start + b.end - b.start < total
        ]
    main = [s for s in spans if s.kind in (VOCAB if level == 3 else GRAMMAR)]
    return [(s,) for s in main or spans]


def join(parts, key):
    return "".join(p[key] for p in parts)


class Question:
    def __init__(self, card, level, local=False, spans=None):
        self.card = card
        self.level = level
        self.parts = card["chunks"]
        self.spans = random.choice(options(card, level)) if spans is None else spans
        self.blanks = [self.parts[s.start : s.end] for s in self.spans]
        self.local = bool(self.spans and local)
        self.targets = self.blanks if self.local else [self.parts]
        self.index = 0
        self.hint_count = self.highest = 0
        self.revealed = self.voice = False
        self.hint = ""
        self.steps = {}
        self.hint_uses = {}

    @property
    def locked(self):
        return self.level >= 3 and not self.revealed

    def visible(self, key):
        if not self.locked:
            return self.card[key]
        if self.level == 6:
            return ""
        out = []
        i = 0
        for n, s in enumerate(self.spans):
            out.extend(
                [
                    join(self.parts[i : s.start], key),
                    join(self.blanks[n], key)
                    if self.local and n < self.index
                    else "＿＿＿＿",
                ]
            )
            i = s.end
        return "".join(out) + join(self.parts[i:], key)

    def next_hint(self):
        targets = self.blanks or [self.parts]
        indexes = [self.index] if self.local else range(len(targets))
        clues = []
        for n in indexes:
            parts = [p for p in targets[n] if p["type"] != "punctuation"]
            jp, kana = join(parts, "jp"), join(parts, "kana")
            clue = "＋".join(
                p["base"]
                if "base" in p
                else self.card["grammar"]
                if p["type"] == "grammar"
                else p.get("zh", "")
                for p in parts
            ).strip("＋")
            hints = [
                "＋".join(TYPES[p["type"]] for p in parts),
                clue,
                kana,
                jp,
                Engine(kana).remaining,
            ]
            i = self.steps.get(n, 0)
            while i < len(hints) and not hints[i]:
                i += 1
            if i < len(hints):
                self.highest = max(self.highest, i + 1)
                self.steps[n] = i + 1
                self.hint_uses[n] = self.hint_uses.get(n, 0) + 1
                clues.append(f"提示 {i + 1}　{hints[i]}")
        if clues:
            self.hint_count += 1
            self.hint = "  /  ".join(clues)
            if all(self.steps.get(n, 0) >= 4 for n in range(len(targets))):
                self.revealed = True
        return self.hint


class Answer:
    """Validate committed input, including mixed kana/kanji at chunk boundaries."""

    def __init__(self, parts, ime):
        self.ime = ime
        self.engine = Engine(join(parts, "kana"))
        self.expected = clean(join(parts, "kana")) if ime else self.engine.remaining
        self.typed = ""
        self.done = False
        self.parts = [
            (clean(p["jp"]), clean(p["kana"])) for p in parts if clean(p["kana"])
        ]
        self.states = [("", 0)]

    def feed(self, c):
        if self.done:
            return False
        if self.ime:
            paths = set()
            for pending, i in self.states:
                words = [pending] if pending else self.parts[i]
                for word in words:
                    if word.startswith(c):
                        paths.add((word[1:], i + int(len(word) == 1)))
            if not paths:
                return False
            self.states = paths
            self.done = ("", len(self.parts)) in paths
        else:
            if not self.engine.feed(c):
                return False
            self.done = self.engine.done
        self.typed += c
        return True

    def check(self, text):
        return all(self.feed(c) for c in clean(text)) and self.done
