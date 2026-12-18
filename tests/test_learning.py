from copy import deepcopy
from datetime import datetime, timedelta

import pytest

import library as db
from model import adapt, validate
from practice import Answer, Question, join, options
from romaji import Engine
from schedule import due, rate, record, stats


@pytest.fixture
def card():
    return db.Bank().samples[20]


def test_demo():
    bank = db.Bank()
    assert len(bank.demo) == len(bank.samples) == 30
    assert len(bank.user) >= 15
    assert len([c for c in bank.samples if c["type"] == "word"]) == 15
    for c in bank.demo:
        validate(c)
        for lv in range(1, 7):
            choices = options(c, lv)
            assert choices
            for spans in choices:
                if lv == 5:
                    assert spans[0].end <= spans[1].start
                for local in (True, False):
                    q = Question(c, lv, local, spans)
                    if not (local and spans):
                        assert q.targets == [c["chunks"]]
                    for target in q.targets:
                        assert Answer(target, True).check(join(target, "jp"))
                        assert Answer(target, True).check(join(target, "kana"))
                        assert Answer(target, False).check(
                            Engine(join(target, "kana")).remaining
                        )


@pytest.mark.parametrize(
    "fault",
    [
        "jp",
        "kana",
        "missing",
        "reverse",
        "punctuation",
        "repeated",
        "invalid",
        "wrong_kind",
    ],
)
def test_corrupt(card, fault):
    if fault in ("jp", "kana"):
        card["chunks"][0][fault] += "あ"
    elif fault == "missing":
        del card["explanation"]["usage"]
    elif fault == "reverse":
        card["maskGroups"][0]["chunkIds"].reverse()
    elif fault == "punctuation":
        card["chunks"][-1]["maskable"] = True
    elif fault == "repeated":
        card["chunks"][1]["id"] = "c1"
    elif fault == "wrong_kind":
        card["chunks"][0]["type"] = "invalid"
    else:
        card["maskGroups"][0]["chunkIds"] = ["c200"]
    with pytest.raises(ValueError):
        validate(card)


def test_bank(tmp_path, monkeypatch):
    legacy = db.load("deck.json")[0]
    raw = db.load("demo.json")[0]
    copy = dict(
        raw,
        id="from_ai",
        jp="朝" + raw["jp"],
        kana="あさ" + raw["kana"],
        chunks=[
            {
                "id": "intro",
                "jp": "朝",
                "kana": "あさ",
                "type": "noun",
                "maskable": True,
            }
        ]
        + raw["chunks"],
    )
    monkeypatch.setattr(db, "DATA", tmp_path)
    db.save(tmp_path / "deck.json", [legacy, None])
    bank = db.Bank()
    assert len(bank.errors) == 1 and len(bank.user) == 1
    assert adapt(deepcopy(legacy))["id"] == bank.user[0]["id"]
    with pytest.raises(ValueError):
        bank.preview("[bad")
    assert db.load("deck.json") == [legacy, None]
    items, dups, errors = bank.preview(
        "這是題庫\n```json\n" + db.dump([raw, copy, copy, {}, None, legacy]) + "\n```"
    )
    assert items == [copy] and dups == 3 and len(errors) == 2
    bank.add(items, True)
    assert db.Bank().pending == items and len(db.Bank().user) == 1
    bank.approve(0)
    assert db.Bank().pending == [] and db.Bank().raw == [legacy, None, copy]
    bank.backup(tmp_path / "backup.json", {"pb": {}}, {})
    assert db.load("backup.json")["deck"] == bank.raw
    assert "from_ai" in db.dump(bank.raw)


def test_hint_sequence(card):
    q = Question(
        card,
        4,
        True,
        next(s for s in options(card, 4) if s[0].start == 4 and s[0].end == 6),
    )
    for i, word in enumerate(["動詞", "出す", "だして", "出して", "dashite"], 1):
        assert word in q.next_hint()
        assert (q.hint_count, q.highest) == (i, i)
    assert q.revealed
    assert record({}, q, 0, 1)["result"] == "revealed"


def test_schedule(card):
    data = {}
    now = datetime(2026, 1, 3, 12)

    def trial(lv, wrong=False, hint=False):
        q = Question(card, lv)
        if hint:
            q.next_hint()
        return record(data, q, int(wrong), 13, wrong, now)

    assert trial(1)["result"] == "copy"
    assert trial(2)["result"] == "copy"
    state = data["sentences"][card["id"]]
    assert state["currentLevel"] == 3 and not state["independentCorrect"]
    assert trial(3, hint=True)["result"] == "assisted"
    assert state["currentLevel"] == 3
    trial(3)
    trial(3)
    assert state["currentLevel"] == 4
    trial(4, True)
    assert state["currentLevel"] == 4
    e = trial(4, True)
    assert state["currentLevel"] == 3
    assert not due(state, now) and due(state, now + timedelta(minutes=1))
    s = stats(data, [card], now)
    assert (s["today"], s["new"], s["accuracy"], s["assisted"]) == (7, 1, "40%", "14%")
    assert s["run"] == 1 and s["seconds"] == 91
    e = trial(3)
    for i, mins in enumerate([1, 10, 1440, 5760], 1):
        rate(state, e, i)
        assert state["reviewInterval"] == mins


def test_ime_variations(card):
    assert Answer(card["chunks"], True).check(
        "図書館でおおきなこえを出してはいけません"
    )
    assert Answer(card["chunks"], False).check(
        "TOSYOKANDEOOKINAKOEWODASITEHAIKEMASENN!"
    )
    assert not Answer(card["chunks"], False).check(
        "toshokandeookinakoewodashitewaikemasenn"
    )
    assert not Answer(card["chunks"], True).check(card["jp"] + "か")
    assert not Answer(card["chunks"], False).check(
        "toshokandeookinakoewodashitehaikemasen"
    )


def test_legacy_promotion_and_speech():
    card = adapt(db.load("deck.json")[0])
    data = {}
    for level in [1, 2]:
        record(data, Question(card, level), 0, 7)
    state = data["sentences"][card["id"]]
    assert state["currentLevel"] == 6
    q = Question(card, 6)
    q.voice = True
    assert record(data, q, 0, 2)["result"] == "assisted"
    assert state["independentCorrect"] == 0


def test_bad_group_reference_and_non_japanese_mixed(card):
    import json

    bad = deepcopy(card)
    bad["maskGroups"][0]["chunkIds"] = ["c1", "c3"]
    values = [bad, {"kana": None}, dict(card, kana="wrong"), card]
    good, duplicates, failures = db.inspect(db.parse(json.dumps(values)))
    assert good == [card] and not duplicates and len(failures) == 3
