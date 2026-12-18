import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import shutil
import pytest
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from PySide6.QtGui import QInputMethodEvent
import main
import library as db


@pytest.fixture(scope='module')
def app():
    return main.create_app()


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    shutil.copy(db.DATA/'deck.json',tmp_path)
    monkeypatch.setattr(db,'DATA',tmp_path)
    db.save(tmp_path/'progress.json',dict(cards={},weak_tags={},pb={},history=[]))
    w = main.Window()
    w.show()
    app.processEvents()
    yield w
    w.close()


def test_sprint(window):
    w = window
    QTest.keyClick(w.box,Qt.Key_F5)
    assert w.mode == 4
    for i in range(20):
        QTest.keyClicks(w.box,w.engine.remaining)
        assert w.count == i+1
    assert w.finished
    assert db.load('progress.json')['pb']['sprint_romaji']['accuracy'] == 100


def test_practice(window):
    w = window
    before = w.card
    QTest.keyClicks(w.box,w.engine.remaining)
    assert w.card == before and w.complete
    QTest.keyClick(w.box,Qt.Key_Return)
    assert w.card != before


def test_timer(window):
    w = window
    w.reset(3)
    for i in range(4):
        w.submit(w.engine.remaining[0])
    deadline = w.deadline
    w.submit(w.engine.remaining[0])
    assert w.deadline == deadline+2
    w.submit('q')
    assert w.combo == 0 and w.errors == 1
    w.deadline -= 65
    w.update_clock()
    assert w.finished and w.data['history'][-1]['max_combo'] == 5


def test_ime(window,app):
    w = window
    w.input_mode.click()
    app.sendEvent(w.box,QInputMethodEvent('未確定',[]))
    assert w.errors == w.correct == 0
    event = QInputMethodEvent()
    event.setCommitString(w.card['text'])
    app.sendEvent(w.box,event)
    assert w.complete and not w.errors


def test_clipboard(window, app, monkeypatch):
    w = window
    w.copy_btn.click()
    assert w.deck[0]['text'] in app.clipboard().text()
    new = dict(w.deck[0], text='朝', kana='あさ', meaning='早上')
    app.clipboard().setText(db.dump([new,new]))
    monkeypatch.setattr(main.QMessageBox,'information',lambda *args: None)
    w.import_btn.click()
    assert db.load('deck.json').count(new) == 1


def test_audio(window):
    import wave
    from sound import ROOT
    for sound in ('type','error','combo','clear','tick'):
        with wave.open(str(ROOT/'sounds'/(sound+'.wav'))) as wav:
            assert wav.getframerate() == 48000
            assert any(wav.readframes(wav.getnframes()))
    QTest.keyClick(window.box,Qt.Key_M,Qt.ControlModifier)
    assert window.audio.muted
