import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import shutil

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QInputMethodEvent
from PySide6.QtTest import QTest

import library as db
import main


@pytest.fixture(scope="module")
def app():
    return main.create_app()


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    shutil.copy(db.DATA / "deck.json", tmp_path)
    monkeypatch.setattr(db, "DATA", tmp_path)
    db.save(
        tmp_path / "progress.json",
        {"cards": {}, "weak_tags": {}, "pb": {}, "history": []},
    )
    w = main.Window()
    w.show()
    app.processEvents()
    yield w
    w.close()


def test_sprint(window):
    w = window
    QTest.keyClick(w.box, Qt.Key_F5)
    assert w.mode == 4
    for i in range(20):
        QTest.keyClicks(w.box, w.engine.remaining)
        assert w.count == i + 1
    assert w.finished
    assert db.load("progress.json")["pb"]["sprint_romaji"]["accuracy"] == 100


def test_practice(window):
    w = window
    before = w.card
    QTest.keyClicks(w.box, w.engine.remaining)
    assert w.card == before and w.complete
    QTest.keyClick(w.box, Qt.Key_Return)
    assert w.card != before


def test_timer(window):
    w = window
    w.reset(3)
    for i in range(4):
        w.submit(w.engine.remaining[0])
    deadline = w.deadline
    w.submit(w.engine.remaining[0])
    assert w.deadline == deadline + 2
    w.submit("q")
    assert w.combo == 0 and w.errors == 1
    w.deadline -= 65
    w.update_clock()
    assert w.finished and w.data["history"][-1]["max_combo"] == 5


def test_ime(window, app):
    w = window
    w.input_mode.click()
    app.sendEvent(w.box, QInputMethodEvent("未確定", []))
    assert w.errors == w.correct == 0
    event = QInputMethodEvent()
    event.setCommitString(w.card["text"])
    app.sendEvent(w.box, event)
    assert w.complete and not w.errors


def test_clipboard(window, app, monkeypatch):
    w = window
    w.copy_btn.click()
    assert w.deck[0]["text"] in app.clipboard().text()
    new = dict(w.bank.raw[0], text="朝", kana="あさ", meaning="早上")
    app.clipboard().setText(db.dump([new, new]))
    monkeypatch.setattr(main.QMessageBox, "information", lambda *args: None)
    monkeypatch.setattr(main.dialogs, "preview", lambda *args: 2)
    w.import_btn.click()
    assert db.load("deck.json").count(new) == 1


def test_audio(window):
    import wave

    from sound import ROOT

    for sound in ("type", "error", "combo", "clear", "tick"):
        with wave.open(str(ROOT / "sounds" / (sound + ".wav"))) as wav:
            assert wav.getframerate() == 48000
            assert any(wav.readframes(wav.getnframes()))
    QTest.keyClick(window.box, Qt.Key_M, Qt.ControlModifier)
    assert window.audio.muted


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5, 6])
def test_modes(window, app, level):
    w = window
    w.level.setCurrentIndex(level)
    w.prepare(w.bank.samples[20])
    assert w.q.level == level
    assert w.q.targets == [w.card["chunks"]]
    spans = w.q.spans
    for width, height in [(1920, 1080), (1366, 768), (1152, 720)]:
        w.resize(width, height)
        app.processEvents()
        assert w.q.spans == spans
        assert w.box.isVisible()
        if level >= 3:
            assert not w.keys.text()
            assert all(not w.details.widget(i).toPlainText() for i in range(4))
            assert w.q.visible("kana") == w.kana.text()
            assert w.card["jp"] not in w.title.text()
    if level == 6:
        assert not w.kana.text() and w.box.deferred
        QTest.keyClicks(w.box, "bad")
        assert not w.errors and not w.complete
        QTest.keyClick(w.box, Qt.Key_Return)
        assert "與原句不一致" in w.note.text() and w.complete
        w.restart()
    QTest.keyClicks(w.box, w.engine.remaining)
    if w.box.deferred:
        QTest.keyClick(w.box, Qt.Key_Return)
    assert w.complete and w.keys.text() and w.details.widget(0).toPlainText()
    assert w.event["result"] == ("copy" if level < 3 else "independent")
    QTest.keyClick(w.box, Qt.Key_1)
    assert w.box.hasFocus() and not w.complete and not w.q.hint_count
    assert db.load("progress.json")["events"][-1]["rating"] == 1


def test_multiblank(window):
    w = window
    w.level.setCurrentIndex(5)
    w.scope.setCurrentIndex(1)
    assert len(w.q.targets) == 2
    before = w.q.spans
    QTest.keyClicks(w.box, w.engine.remaining[0])
    QTest.keyClick(w.box, Qt.Key_Backspace)
    assert not w.answer.typed
    QTest.keyClick(w.box, Qt.Key_H, Qt.ControlModifier)
    assert w.q.hint_count == 1
    QTest.keyClick(w.box, Qt.Key_Escape)
    assert w.q.spans == before and w.q.hint_count == 1
    QTest.keyClicks(w.box, w.engine.remaining)
    assert w.q.index == 1 and not w.complete
    QTest.keyClicks(w.box, w.engine.remaining)
    assert w.complete and w.event["result"] == "assisted"


def test_voice_focus_reveal(window, monkeypatch):
    w = window
    w.level.setCurrentIndex(6)
    monkeypatch.setattr(w.voice, "play", lambda text: bool(text))
    QTest.keyClick(w.box, Qt.Key_Space, Qt.ControlModifier)
    assert w.q.voice
    w.focus_btn.click()
    assert w.right.isHidden()
    w.reveal_btn.click()
    w.box.setText(w.engine.remaining)
    w.advance()
    assert w.event["voice"] and w.event["result"] == "revealed"
    assert not w.event["independent"]


def test_composition_deferred(window, app):
    w = window
    w.level.setCurrentIndex(6)
    w.input_mode.click()
    app.sendEvent(w.box, QInputMethodEvent("まだ", []))
    assert not w.complete and not w.errors
    e = QInputMethodEvent()
    e.setCommitString(w.card["kana"])
    app.sendEvent(w.box, e)
    assert not w.complete
    w.advance()
    assert w.complete and not w.errors


def test_restart_and_smart(window, app):
    w = window
    w.level.setCurrentIndex(0)
    w.prepare(w.bank.samples[20])
    key = w.card["id"]
    w.submit(w.engine.remaining)
    w.close()
    new = main.Window()
    assert new.data["sentences"][key]["currentLevel"] == 2
    assert new.config["level"] == 0
    new.prepare(new.bank.samples[20])
    assert new.q.level == 2
    new.close()


def test_deferred_blank_pair(window):
    w = window
    w.level.setCurrentIndex(5)
    w.scope.setCurrentIndex(1)
    w.judge.setCurrentIndex(2)
    w.box.setText(w.engine.remaining)
    w.advance()
    assert not w.complete and w.q.index == 1
    w.box.setText(w.engine.remaining)
    w.advance()
    assert w.complete and w.event["scope"] == "blank"
    w.advance()
    assert not w.box.text() and not w.answer.typed and w.q.index == 0


def test_no_leak_on_resize_and_reveal(window, app):
    w = window
    w.level.setCurrentIndex(4)
    w.prepare(w.bank.samples[20])
    w.hint()
    w.resize(1366, 768)
    app.processEvents()
    assert not w.keys.text() and w.q.locked
    w.reveal_btn.click()
    assert w.keys.text() and w.kana.text() == w.card["kana"]
    w.submit(w.engine.remaining)
    assert w.complete and not w.event["independent"]


def test_long_sentence(window, app):
    w = window
    from model import adapt

    c = adapt(
        {
            "type": "grammar",
            "text": "日本語を勉強しています。" * 6,
            "kana": "にほんごをべんきょうしています。" * 6,
            "meaning": "長句測試",
            "tags": ["測試"],
            "note": "重複測試",
        }
    )
    w.prepare(c)
    for width, height in [(1366, 768), (1920, 1080)]:
        w.resize(width, height)
        app.processEvents()
        assert w.title.width() < w.left.width() and w.title.height() > 50
        assert w.left.width() + w.right.width() < width
    w.submit(w.engine.remaining)
    assert w.complete


def test_demo_disabled(window):
    w = window
    w.config["demo"] = False
    w.refresh()
    w.level.setCurrentIndex(3)
    assert w.card is None and not w.box.isEnabled()
    w.level.setCurrentIndex(1)
    assert w.card and w.box.isEnabled()
    w.reset(0)
    assert w.card["category"] == "word"
    w.reset(1)
    assert w.card["category"] == "grammar"


def test_preview_cancel(window, app):
    from PySide6.QtCore import QTimer

    w = window
    before = db.load("deck.json")
    app.clipboard().setText(db.dump([dict(before[0], text="朝", kana="あさ")]))
    QTimer.singleShot(10, lambda: app.activeModalWidget().reject())
    w.import_btn.click()
    assert db.load("deck.json") == before and not w.bank.pending


def test_due_queue_and_shortcuts(window, app):
    w = window
    c = w.bank.samples[20]
    w.prepare(c)
    w.submit(w.engine.remaining)
    w.data["sentences"][c["id"]]["nextReviewAt"] = "2020-01-01T12:00:00"
    w.recent = []
    QTest.keyClick(w.box, Qt.Key_F10)
    assert w.card["id"] == c["id"]
    for i in range(1, 7):
        QTest.keyClick(w.box, Qt.Key_0 + i, Qt.ControlModifier)
        app.processEvents()
        assert w.q.level == i and w.box.hasFocus()
    QTest.keyClick(w.box, Qt.Key_R, Qt.ControlModifier)
    assert w.q.revealed
    w.box.setText(w.engine.remaining)
    QTest.keyClick(w.box, Qt.Key_Return)
    assert w.event["revealed"]
    assert not w.event["independent"]
