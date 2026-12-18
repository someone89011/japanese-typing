import math
import random
import sys
import time
from datetime import datetime
from html import escape

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QShortcut
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QLineEdit, QVBoxLayout, QHBoxLayout, QMessageBox,
                               QProgressBar, QFrame)
import library as db
from romaji import Engine, clean
from sound import Sounds

GREEN = '#63edbf'
RED = '#ff7389'
STYLE = """
QWidget {background:#10131b; color:#ebeff9; font-size:15px}
QFrame#panel, QFrame#panel QLabel {background:#191f2c; border-radius:18px}
QLabel#brand {font-size:21px; font-weight:700; color:#63edbf}
QLabel#title {font-size:36px; font-weight:700}
QLabel#kana {font-size:21px; color:#abb8db}
QLabel#keys {font-size:25px; font-family:Consolas,monospace; color:#929eba}
QLabel#note {font-size:17px; color:#c3cfee}
QPushButton {background:#212939; border:1px solid #303b52; padding:9px; border-radius:8px}
QPushButton:checked {color:#73f2cc; background:#143a37; border-color:#337664}
QPushButton:hover, QPushButton:focus {border-color:#73f2cc}
QPushButton:disabled {color:#747e94}
QProgressBar {background:#30384b; border:none; border-radius:3px}
QProgressBar::chunk {background:#63edbf; border-radius:3px}
QLineEdit {background:#101520; border:1px solid #435475; border-radius:9px;
 padding:10px; font-size:18px}
QLineEdit:focus {border-color:#63edbf}
"""


class TypingBox(QLineEdit):
    submitted = Signal(str)
    advance = Signal()
    ime = False
    composing = False

    def inputMethodEvent(self, event):
        if not self.ime:
            event.ignore()
            return
        self.composing = bool(event.preeditString())
        super().inputMethodEvent(event)
        if event.commitString():
            self.submitted.emit(event.commitString())
            if not self.composing:
                self.clear()

    def keyPressEvent(self, event):
        if self.composing:
            super().keyPressEvent(event)
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.advance.emit()
        elif event.text().isprintable() and event.text() and not (
                event.modifiers() & (Qt.ControlModifier | Qt.AltModifier)):
            self.submitted.emit(event.text())
        else:
            event.ignore()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('かな • 日文打字與句式練習')
        self.resize(1040, 680)
        self.deck = db.load('deck.json')
        for card in self.deck:
            db.validate(card)
        self.data = db.load('progress.json')
        self.audio = Sounds()
        self.mode = 0
        self.card = None
        self.finished = False
        self.build()
        self.flash = QTimer(self, singleShot=True, interval=170)
        self.flash.timeout.connect(self.render)
        self.clock = QTimer(self, interval=50)
        self.clock.timeout.connect(self.update_clock)
        self.reset(0)

    def build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30,24,30,22)
        layout.setSpacing(18)

        def row():
            line = QHBoxLayout()
            layout.addLayout(line)
            return line

        def label(parent, name, text=''):
            widget = QLabel(text)
            widget.setObjectName(name)
            widget.setTextFormat(Qt.PlainText)
            widget.setAlignment(Qt.AlignCenter)
            parent.addWidget(widget)
            return widget

        def button(parent, text, key, action, toggle=False):
            b = QPushButton(text+'  '+key)
            b.setCheckable(toggle)
            b.clicked.connect(lambda: action())
            QShortcut(key, self, activated=b.click)
            parent.addWidget(b)
            return b

        top = row()
        label(top, 'brand', 'かな  /  日文練習')
        top.addStretch()
        self.input_mode = button(top,'羅馬字','F6',self.switch_input,True)
        self.hide_kana = button(top,'假名','F7',self.toggle_kana,True)
        self.mute = button(top,'靜音','Ctrl+M',self.toggle_audio,True)
        menu = row()
        self.tabs = [button(menu, name, f'F{i+1}', lambda i=i: self.reset(i), True)
                     for i,name in enumerate(('單字','文法句式','錯題特訓','60 秒衝分','20 題 Sprint'))]
        stats = row()
        self.stats = label(stats,'stats')
        stats.addStretch()
        self.timer = label(stats,'timer')
        panel = QFrame()
        panel.setObjectName('panel')
        layout.addWidget(panel,1)
        body = QVBoxLayout(panel)
        body.setContentsMargins(32,22,32,22)
        self.tags = label(body,'brand')
        body.addStretch()
        self.kana = label(body,'kana')
        self.title = label(body,'title')
        self.keys = label(body,'keys')
        self.keys.setTextFormat(Qt.RichText)
        for item in (self.title,self.keys,self.kana):
            item.setWordWrap(True)
            item.setTextInteractionFlags(Qt.NoTextInteraction)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        body.addWidget(self.bar)
        body.addStretch()
        self.note = label(body,'note')
        self.note.setWordWrap(True)
        self.box = TypingBox()
        self.box.submitted.connect(self.submit)
        self.box.advance.connect(self.advance)
        self.box.setAlignment(Qt.AlignCenter)
        body.addWidget(self.box)
        bottom = row()
        self.copy_btn = button(bottom,'📋 複製進度問 AI','Ctrl+Shift+C',self.copy_progress)
        self.import_btn = button(bottom,'📥 從剪貼簿匯入新題庫','Ctrl+Shift+V',self.import_cards)
        bottom.addStretch()
        button(bottom,'回到輸入','Esc',self.focus_box)

    def focus_box(self):
        self.box.setFocus()

    def toggle_audio(self):
        self.audio.muted = self.mute.isChecked()
        self.focus_box()

    def toggle_kana(self):
        self.kana.setVisible(not self.hide_kana.isChecked())
        self.focus_box()

    def switch_input(self):
        self.box.ime = self.input_mode.isChecked()
        self.input_mode.setText(('Windows IME' if self.box.ime else '羅馬字')+'  F6')
        self.box.setAttribute(Qt.WA_InputMethodEnabled, self.box.ime)
        self.reset(self.mode)

    def reset(self, mode):
        self.clock.stop()
        if getattr(self, 'attempted', False):
            self.persist()
        self.mode = mode
        for i,b in enumerate(self.tabs):
            b.setChecked(i == mode)
        self.start = None
        self.last_tick = None
        self.finished = False
        self.correct = self.errors = self.combo = self.best = self.count = self.score = 0
        self.timer.setStyleSheet('')
        self.timer.setText(('自由練習','自由練習','加權抽題','60 秒','0 / 20')[mode])
        self.copy_btn.setEnabled(True)
        self.import_btn.setEnabled(True)
        self.next_card()

    def next_card(self):
        pool = [c for c in self.deck if self.mode >= 2 or c['type']==('word','grammar')[self.mode]]
        if self.mode == 2:
            missed = [c for c in pool if self.data['cards'].get(c['text'],{}).get('errors')]
            if missed:
                pool = missed
        pool = [c for c in pool if c != self.card] or pool
        weights = [db.weight(self.data['cards'][c['text']]) for c in pool] if (
            self.mode == 2 and missed) else None
        self.card = random.choices(pool, weights)[0]
        self.engine = Engine(self.card['kana'])
        self.accepted = ''
        self.targets = [clean(self.card[k]) for k in ('text','kana')]
        self.complete = self.attempted = False
        self.tags.setText('  ·  '.join(self.card['tags']))
        self.title.setText(self.card['text'])
        self.kana.setText(self.card['kana'])
        self.note.setText('輸入第一個字開始計時' if self.mode >= 3 and self.start is None else self.card['meaning'])
        self.box.clear()
        self.box.composing = False
        self.box.setAttribute(Qt.WA_InputMethodEnabled, self.box.ime)
        self.box.setPlaceholderText('請用日文 IME 確認漢字或假名' if self.box.ime else '直接輸入英文字母')
        self.focus_box()
        self.render()

    def render(self, wrong=False):
        if self.finished:
            return
        if self.box.ime:
            typed = self.accepted
            target = next(t for t in self.targets if t.startswith(typed))
            rest = target[len(typed):]
        else:
            typed, rest = self.engine.typed, self.engine.remaining
        color = RED if wrong else '#929eba'
        self.keys.setText(f'<span style="color:{GREEN}">{escape(typed)}</span>'
                          f'<span style="color:{color}">{escape(rest)}</span>')
        self.bar.setRange(0,len(typed+rest))
        self.bar.setValue(len(typed))
        self.box.setStyleSheet('border:2px solid '+RED+';background:#492533' if wrong else '')
        self.stats.setText(f'完成  {self.count}     •     Combo  {self.combo}     •     得分  {self.score}     •     錯誤  {self.errors}')
        if wrong:
            self.flash.start()

    def advance(self):
        if self.finished:
            self.reset(self.mode)
        elif self.complete:
            self.next_card()

    def submit(self, text):
        if self.finished or self.complete:
            return
        for char in clean(text):
            now = time.monotonic()
            if self.start is None:
                self.start = now
                self.deadline = now+60
                if self.mode >= 3:
                    self.clock.start()
                    self.copy_btn.setEnabled(False)
                    self.import_btn.setEnabled(False)
                    self.note.setText(self.card['meaning'])
            if self.mode == 3 and now >= self.deadline:
                self.finish(now)
                return
            stats = self.data['cards'].setdefault(self.card['text'], dict(
                attempts=0, errors=0, keys=0, clears=0, mastery=0))
            if not self.attempted:
                stats['attempts'] += 1
                self.attempted = True
            stats['keys'] += 1
            if self.box.ime:
                candidate = self.accepted+char
                ok = any(t.startswith(candidate) for t in self.targets)
                if ok:
                    self.accepted = candidate
                self.complete = self.accepted in self.targets
            else:
                ok = self.engine.feed(char)
                self.complete = self.engine.done
            if ok:
                self.correct += 1
                self.combo += 1
                self.best = max(self.best,self.combo)
                self.score += 10 + min(self.combo,50)
                self.audio.play('type')
                if self.combo % 5 == 0:
                    self.audio.play('combo')
                    if self.mode == 3:
                        self.deadline += 2
                        self.update_clock()
            else:
                self.combo = 0
                self.errors += 1
                stats['errors'] += 1
                for tag in self.card['tags']:
                    weak = self.data['weak_tags']
                    weak[tag] = weak.get(tag,0)+1
                self.audio.play('error')
            stats['clears'] += int(self.complete)
            stats['mastery'] = round((1-stats['errors']/stats['keys'])*min(1,stats['clears']/5),3)
            self.render(not ok)
            if self.complete:
                self.count += 1
                self.audio.play('clear')
                self.persist()
                if self.mode == 4 and self.count == 20:
                    self.finish(now)
                elif self.mode >= 3:
                    self.next_card()
                else:
                    self.render()
                    self.note.setText(self.card['meaning']+'　｜　'+self.card['note'])
                    self.box.setPlaceholderText('✓  Enter 進入下一題')
                return

    def update_clock(self):
        now = time.monotonic()
        if self.mode == 4:
            self.timer.setText(f'{self.count} / 20     {now-self.start:.1f} s')
            return
        left = math.ceil(self.deadline-now)
        if left <= 0:
            self.finish(now)
            return
        if left <= 10 and left != self.last_tick:
            self.audio.play('tick')
        self.last_tick = left
        self.timer.setText(f'{left} 秒')
        self.timer.setStyleSheet('color:white;background:#be2446;padding:5px' if
            left <= 10 and int(now*4)%2 else ('color:'+RED if left <= 10 else ''))

    def finish(self, now):
        self.clock.stop()
        self.finished = True
        elapsed = max(.001,now-self.start)
        accuracy = round(100*self.correct/max(1,self.correct+self.errors),2)
        cpm = round(60*self.correct/elapsed)
        name = ('sprint' if self.mode == 4 else '60s')+('_ime' if self.box.ime else '_romaji')
        result = dict(mode=name,date=datetime.now().isoformat(timespec='seconds'),
                      seconds=round(elapsed,3),score=self.score,questions=self.count,
                      accuracy=accuracy,cpm=cpm,max_combo=self.best)
        pb = self.data['pb'].get(name)
        record = not pb or (result['seconds'] < pb['seconds'] if self.mode == 4 else self.score > pb['score'])
        if record:
            self.data['pb'][name] = result
        self.data['history'].append(result)
        self.persist()
        self.copy_btn.setEnabled(True)
        self.import_btn.setEnabled(True)
        self.timer.setStyleSheet('')
        self.timer.setText(f'{elapsed:.2f} 秒')
        self.tags.setText('NEW PB!' if record else '挑戰完成')
        self.kana.clear()
        self.title.setText(f'{self.count} 題   ·   {self.score} 分')
        self.keys.setText(f'{accuracy}%   /   {cpm} CPM')
        self.note.setText(f'準確率 {accuracy}%　最高 Combo {self.best}')
        self.box.setStyleSheet('')
        self.box.setPlaceholderText('Enter 再玩一次')
        self.bar.setValue(self.bar.maximum())
        self.audio.play('clear')

    def persist(self):
        try:
            db.save(db.DATA/'progress.json',self.data)
        except OSError as exc:
            QMessageBox.warning(self,'進度未儲存',str(exc))

    def closeEvent(self,event):
        self.persist()
        super().closeEvent(event)

    def copy_progress(self):
        self.persist()
        QApplication.clipboard().setText(db.prompt(self.deck,self.data))
        old = self.note.text()
        self.note.setText('已複製進度與題庫清單，請貼到 AI 對話。')
        QTimer.singleShot(1800, self, lambda: self.note.setText(old)
                          if self.note.text().startswith('已複製進度') else None)
        self.focus_box()

    def import_cards(self):
        try:
            deck, skipped = db.merge(self.deck,QApplication.clipboard().text())
            db.save(db.DATA/'deck.json',deck)
            added = len(deck)-len(self.deck)
            self.deck = deck
            QMessageBox.information(self,'題庫已更新',f'新增 {added} 題，略過重複 {skipped} 題。')
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,'匯入失敗',str(exc))
        self.focus_box()


def create_app():
    app = QApplication(sys.argv)
    font = QFont()
    font.setFamilies(['Yu Gothic UI','Meiryo','Noto Sans JP','Microsoft JhengHei UI','Noto Sans CJK JP'])
    app.setFont(font)
    app.setStyleSheet(STYLE)
    return app


if __name__ == '__main__':
    app = create_app()
    try:
        window = Window()
    except (OSError,ValueError) as error:
        QMessageBox.critical(None,'無法載入資料',str(error))
        sys.exit(1)
    window.show()
    sys.exit(app.exec())
