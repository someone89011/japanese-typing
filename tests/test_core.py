import pytest

from library import dump, load, merge
from romaji import Engine


@pytest.mark.parametrize(
    "kana,keys",
    [
        ("きって", "kitte"),
        ("きって", "kixtute"),
        ("きって", "kiltute"),
        ("にほんご", "nihongo"),
        ("にほんご", "nihonngo"),
        ("ほん", "honn"),
        ("かんい", "kanni"),
        ("かんや", "kannya"),
        ("こんにちは", "konnnitiha"),
        ("しちつふじ", "shichitsufuji"),
        ("しちつふじ", "sitituhuzi"),
        ("しょちゃじゃしゃ", "shochajasha"),
        ("しょちゃじゃしゃ", "syotyazyasya"),
        ("じゃ", "jya"),
        ("まっちゃ", "matcha"),
        ("まっちゃ", "maccha"),
        ("キッテ。、！？", "ki tte!"),
        ("としょかん", "tosyokann"),
    ],
)
def test_typing(kana, keys):
    engine = Engine(kana)
    for key in keys:
        assert engine.feed(key) is not False
    assert engine.done and engine.remaining == ""


def test_wrong():
    e = Engine("んあ")
    assert e.feed("n")
    assert not e.feed("a")
    assert e.typed == "n" and e.remaining == "na"
    assert e.feed("n") and e.feed("a") and e.done


def test_deck():
    deck = load("deck.json")
    assert len(deck) >= 15
    for card in deck:
        e = Engine(card["kana"])
        for key in e.remaining:
            assert e.feed(key)
        assert e.done


def test_import():
    a, b = load("deck.json")[:2]
    raw = (
        "以下是題目\n```json\n"
        + dump([a, b, b, dict(a, text=a["text"] + "！")])
        + "\n```結束"
    )
    original = [a]
    assert merge(original, raw) == ([a, b], 3)
    assert original == [a]


@pytest.mark.parametrize(
    "change", [{"tags": "tag"}, {"kana": "漢"}, {"note": ""}, {"type": "other"}]
)
def test_invalid(change):
    a, b = load("deck.json")[:2]
    with pytest.raises(ValueError):
        merge([], dump([a, dict(b, **change)]))
