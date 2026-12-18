import sys
import time
from difflib import SequenceMatcher
from html import escape

from PySide6.QtCore import QSignalBlocker, Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

import dialogs
import layout
import library as db
import schedule
import settings
from arcade import Arcade
from model import CATEGORIES
from practice import NAMES, Answer, Question, options
from romaji import Engine, clean
from selection import Selection
from sound import Sounds, Voice
from widgets import DIM, GREEN, RED, YELLOW, jp_html


def diff(text, expected):
    out = []
    for op, i, j, a, b in SequenceMatcher(
        None, text, expected, autojunk=False
    ).get_opcodes():
        if op == "equal":
            out.append(escape(text[i:j]))
        else:
            out.append(
                f'<s style="color:{RED}">{escape(text[i:j])}</s><b style="color:{GREEN}">{escape(expected[a:b])}</b>'
            )
    return "".join(out)


class Window(QWidget, Arcade, Selection):
    def __init__(self):
        super().__init__()
        self.bank = db.Bank()
        self.config = settings.load()
        self.data = db.read("progress.json", {})
        for key in ("cards", "weak_tags", "pb", "history", "events", "sentences"):
            default = [] if key in ("history", "events") else {}
            if type(self.data.setdefault(key, default)) is not type(default):
                raise ValueError("progress.json 欄位錯誤 " + key)
        self.audio = Sounds()
        self.voice = Voice()
        self.card = None
        self.recent = []
        self.mode = 5
        self.q = None
        self.focused = False

        self.clock = QTimer(self, interval=50)
        self.clock.timeout.connect(self.update_clock)
        self.flash = QTimer(self, singleShot=True, interval=260)
        self.flash.timeout.connect(lambda: self.box.setStyleSheet(""))
        layout.build(self)
        self.refresh()
        self.reset(5)
        if self.bank.errors:
            self.notice("已略過無效題目，可在題庫管理檢查。")

    @property
    def speed(self):
        return self.mode in (3, 4)

    def refresh(self):
        self.deck = self.bank.user + (self.bank.samples if self.config["demo"] else [])
        self.audio.muted = self.config["mute"]
        self.mute.setChecked(self.audio.muted)
        if self.audio.muted:
            self.voice.stop()

    def save(self, name, obj):
        try:
            db.save(db.DATA / name, obj)
        except OSError as exc:
            QMessageBox.warning(self, "無法儲存", f"{name}：{exc}")

    def persist(self):
        self.save("progress.json", self.data)

    def closeEvent(self, event):
        self.voice.stop()
        self.persist()
        super().closeEvent(event)

    def notice(self, text, color=YELLOW):
        self.note.setTextFormat(Qt.PlainText)
        self.note.setText(text)
        self.note.setStyleSheet("color:" + color)

    def toggle(self, key):
        self.config[key] = not self.config[key]
        self.save("settings.json", self.config)
        self.refresh()
        self.render()
        self.box.setFocus()

    def focus_mode(self):
        self.focused = self.focus_btn.isChecked()
        for widget in (self.header, self.toolbar, self.right, self.nav[3], self.nav[4]):
            widget.setVisible(not self.focused)
        self.focus_btn.setText("退出專注  F11" if self.focused else "專注  F11")
        self.status()
        self.box.setFocus()

    def switch_input(self):
        self.box.ime = self.input_mode.isChecked()
        self.input_mode.setText(("假名 IME" if self.box.ime else "羅馬字") + "  F6")
        if self.speed or not self.card:
            self.reset(self.mode)
        else:
            self.restart()

    def settings(self):
        demo = self.config["demo"]
        dialogs.settings_dialog(self)
        self.save("settings.json", self.config)
        self.refresh()
        if demo != self.config["demo"]:
            self.reset(self.mode)
        else:
            self.render()
        self.box.setFocus()

    def statistics(self):
        dialogs.statistics(self, schedule.stats(self.data, self.deck))
        self.box.setFocus()

    def manage(self):
        dialogs.manage(self)
        self.refresh()
        if not self.card:
            self.reset(self.mode)
        self.box.setFocus()

    def copy_progress(self, *args):
        QApplication.clipboard().setText(
            db.prompt(self.bank.user + self.bank.samples, self.data, *args)
        )
        self.notice("已複製出題提示及弱項統計，請貼到 AI 對話。")
        self.box.setFocus()

    def import_cards(self):
        try:
            items, duplicates, errors = self.bank.preview(
                QApplication.clipboard().text()
            )
            result = dialogs.preview(self, items, duplicates, errors)
            if items and result:
                self.bank.add(items, result == 1)
                self.refresh()
                destination = "待審核" if result == 1 else "已確認"
                QMessageBox.information(
                    self,
                    "匯入完成",
                    f"{destination} {len(items)} 題，重複 {duplicates}，失敗 {len(errors)}。",
                )
                if not self.card:
                    self.reset(self.mode)
        except (ValueError, OSError, RecursionError) as e:
            QMessageBox.warning(self, "匯入失敗", str(e))
        self.box.setFocus()

    def set_level(self, index):
        self.config["level"] = index
        self.save("settings.json", self.config)
        if self.card in self.deck and options(self.card, index):
            self.prepare(self.card)
        else:
            self.next_card()

    def set_scope(self, index):
        self.config["scope"] = index
        self.save("settings.json", self.config)
        if self.q and not self.complete:
            self.q.local = bool(self.q.spans and index)
            self.q.targets = self.q.blanks if self.q.local else [self.q.parts]
            self.restart()

    def set_judge(self, index):
        self.config["judge"] = index
        self.save("settings.json", self.config)
        if self.q and not self.complete:
            self.restart()

    def reset(self, mode):
        self.clock.stop()
        self.mode = mode
        self.begin()
        for i, b in self.nav.items():
            b.setChecked(mode == i)
        self.next_card()

    def next_card(self):
        card = self.select_card()
        if card:
            self.prepare(card)
        else:
            self.empty()

    def empty(self):
        self.card = self.q = None
        self.level.setEnabled(not self.speed)
        for w in (self.import_btn, self.bank_btn, self.copy_btn):
            w.setEnabled(True)
        self.complete = False
        self.voice.stop()
        self.box.clear()
        self.box.setEnabled(False)
        for widget in (
            self.help_btn,
            self.voice_btn,
            self.clear_btn,
            self.reveal_btn,
            self.next_btn,
        ):
            widget.setEnabled(False)
        for widget in self.ratings:
            widget.hide()
        self.details.populate(None)
        self.stack.setCurrentIndex(0)
        for w in (
            self.kana,
            self.keys,
            self.tags,
            self.subtitle,
            self.mode_label,
            self.meaning,
        ):
            w.clear()
        self.title.setText("暫無適用題目")
        self.notice("請切換難度、啟用示範題或匯入題庫。")
        self.bar.setValue(0)
        self.status()

    def prepare(self, c, spans=None, level=None):
        self.voice.stop()
        self.card = c
        if not self.recent or self.recent[-1] != c["id"]:
            self.recent = (self.recent + [c["id"]])[-3:]
        self.q = Question(c, level or self.choose_level(c), self.config["scope"], spans)
        self.question_start = time.monotonic()
        self.mistakes = 0
        self.wrong_keys = []
        self.event = None
        self.complete = False
        self.start_input()

    def restart(self):
        if not self.q:
            return
        if self.speed:
            self.reset(self.mode)
        elif self.complete:
            self.prepare(self.card, self.q.spans, self.q.level)
        else:
            self.q.index = 0
            self.q.hint = ""
            self.start_input()

    def start_input(self):
        q = self.q
        for w in (self.next_btn, self.clear_btn, self.box, self.voice_btn):
            w.setEnabled(True)
        self.selector_state()
        self.box.deferred = not self.speed and (
            self.config["judge"] == 2 or self.config["judge"] == 0 and q.level == 6
        )
        self.box.review = False
        self.box.composing = False
        self.box.setReadOnly(False)
        self.box.setMaxLength(2048)
        self.box.setAttribute(Qt.WA_InputMethodEnabled, self.box.ime)
        self.responses = []
        self.new_answer()
        self.meaning.setText(self.card["zh"])
        self.meaning.setStyleSheet("font-size:30px" if q.level == 6 else "")
        self.tags.setText(f"{self.card['level']}   {CATEGORIES[self.card['category']]}")
        self.subtitle.setText(f"LV{q.level}   {NAMES[q.level - 1]}")
        self.mode_label.setText(
            ("局部填空" if q.local else "完整句子")
            + "   /   "
            + ("完成後判斷" if self.box.deferred else "即時判斷")
        )
        self.clear_btn.setText("重開  Esc" if self.speed else "重打  Esc")
        self.next_btn.setText(
            "提交  Enter"
            if self.box.deferred
            else "完成後換題"
            if self.speed
            else "下一題  Enter"
        )
        self.next_btn.setEnabled(self.box.deferred)
        for b in self.ratings:
            b.hide()
        self.guide()
        self.side()
        self.status()
        self.render()

    def selector_state(self):
        self.level.setEnabled(not self.speed)
        self.judge.setEnabled(not self.speed and not self.complete)
        self.scope.setEnabled(bool(self.q.spans and not self.complete))
        with QSignalBlocker(self.scope):
            self.scope.setCurrentIndex(self.config["scope"] if self.q.spans else 0)
        for widget in (self.bank_btn, self.copy_btn, self.import_btn):
            widget.setEnabled(not self.speed or self.finished)

    def new_answer(self):
        self.answer = Answer(self.q.targets[self.q.index], self.box.ime)
        self.engine = self.answer.engine
        self.box.clear()
        self.box.setStyleSheet("")
        self.box.setPlaceholderText(
            "請輸入假名或原文" if self.box.ime else "在此輸入羅馬字"
        )
        self.box.setFocus()

    def guide(self):
        q = self.q
        message = (
            "請默寫學過的原句"
            if q.level == 6
            else "輸入完整句子"
            if q.spans and not q.local
            else "輸入第一個字開始計時"
            if self.speed and self.start is None
            else "依照假名輸入，標點及空白可略過"
        )
        if q.local:
            message = f"依次填空   {q.index + 1} / {len(q.blanks)}"
        self.notice(message, DIM)

    def side(self):
        q = self.q
        locked = q.locked and not self.complete
        self.details.populate(None if locked else self.card)
        self.stack.setCurrentIndex(int(locked))
        self.help_btn.setVisible(not self.speed and not self.complete and q.level >= 2)
        self.help_btn.setEnabled(not self.speed and not self.complete and q.level >= 2)
        self.reveal_btn.setVisible(locked)
        self.reveal_btn.setEnabled(locked)
        self.goal.setText(
            (
                "根據中文，默寫學過的原句。其他表達不代表文法錯誤。"
                if q.level == 6
                else "依次輸入標示的空格。"
                if q.local
                else "回憶空格內容，連同看得見的部分輸入完整句子。"
            )
            + "\n\n提示、朗讀或查看答案後，這題會記為輔助練習。"
        )
        self.clue.setText(q.hint or "需要提示？按 Ctrl+H 逐步查看。")

    def hint(self):
        if self.q and not self.complete:
            self.notice(self.q.next_hint())
            self.side()
            self.render()
            self.box.setFocus()

    def reveal(self):
        self.q.revealed = True
        self.notice("已揭曉，仍可繼續打字完成。")
        self.side()
        self.render()
        self.box.setFocus()

    def speak(self):
        if self.audio.muted:
            self.notice("已靜音，按 Ctrl+M 開啟。")
        elif self.voice.play(self.card["jp"]):
            if not self.complete:
                self.q.voice = True
        else:
            self.notice("未找到日文語音，請安裝系統的日語文字轉語音套件。")
        self.box.setFocus()

    def status(self):
        if self.speed:
            self.stats.setText(
                f"完成 {self.count}　 Combo {self.combo}　 得分 {self.score}　 錯誤 {self.errors}"
            )
            return
        s = schedule.stats(self.data, self.deck)
        text = f"今日  {s['today']} / {self.config['goal']}    ·    待重溫  {s['due']}"
        if not self.focused:
            text += f"    ·    連續獨立答啱  {s['streak']}    ·    獨立正確率  {s['accuracy']}"
        self.stats.setText(text)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self, self.render)

    def render(self):
        if self.finished or not self.card:
            return
        q = self.q
        open_answer = self.complete or q.revealed
        hidden = q.level == 6 and not open_answer
        self.title.setText(
            '<span style="font-size:20px;color:#94A3B8">請默寫學過的原句</span>'
            if hidden
            else jp_html(
                q,
                self.complete,
                self.config["colors"],
                max(300, self.left.width() - 65),
            )
        )
        self.kana.setText(
            self.card["kana"]
            if open_answer
            else q.visible("kana")
            if self.config["kana"]
            else ""
        )
        self.kana.setVisible(bool(self.kana.text()))
        roman = ""
        if open_answer:
            roman = Engine(self.card["kana"]).remaining
        elif q.level == 1 and self.config["roman"]:
            if self.box.ime or self.box.deferred:
                roman = self.engine.remaining
            else:
                typed, rest = self.engine.typed, self.engine.remaining
                if len(typed + rest) > 35:
                    typed, rest = ("&#8203;".join(part) for part in (typed, rest))
                roman = f'<span style="color:{GREEN}">{typed}</span>{rest}'
        self.keys.setText(
            roman if len(roman) < 35 or "<" in roman else "&#8203;".join(roman)
        )
        self.keys.setVisible(bool(roman))
        if not self.complete and not self.box.deferred and not self.box.composing:
            self.box.setText(self.answer.typed)
        fraction = (
            0
            if self.box.deferred or hidden
            else len(self.answer.typed) / max(1, len(self.answer.expected))
        )
        self.bar.setRange(0, 100)
        self.bar.setValue(
            100
            if self.complete
            else min(99, int(100 * (q.index + fraction) / len(q.targets)))
        )

    def undo_key(self):
        if not self.speed and not self.complete and self.answer.typed:
            text = self.answer.typed[:-1]
            self.new_answer()
            self.answer.check(text)
            self.render()

    def log_key(self, ok):
        s = self.data["cards"].setdefault(
            self.card["text"],
            {"attempts": 0, "errors": 0, "keys": 0, "clears": 0, "mastery": 0},
        )
        s["keys"] += 1
        if not ok:
            self.mistakes += 1
            s["errors"] += 1
            for tag in self.card["tags"]:
                weak = self.data["weak_tags"]
                weak[tag] = weak.get(tag, 0) + 1
        self.score_key(ok, play=not self.box.deferred)

    def submit(self, text):
        if self.finished or self.complete or not self.card or self.box.deferred:
            return
        wrong = False
        for c in clean(text):
            now = time.monotonic()
            if self.speed:
                if self.start is None:
                    self.start = now
                    self.deadline = now + 60
                    self.clock.start()
                    self.guide()
                if self.mode == 3 and now >= self.deadline:
                    self.finish(now)
                    return
            ok = self.answer.feed(c)
            self.log_key(ok)
            if not ok:
                wrong = True
                self.wrong_keys.append((len(self.answer.typed), c))
            if self.answer.done and self.accept_part():
                return
        if wrong:
            self.notice(
                "與原句不一致" if self.q.level == 6 else "輸入不一致，請再試一次", RED
            )
            self.box.setStyleSheet(
                "QLineEdit#answer{border:2px solid #FB7185;color:#FB7185}"
            )
            self.flash.start()
        elif not self.q.hint:
            self.guide()
        self.render()
        if self.speed:
            self.status()

    def accept_part(self):
        self.responses.append(self.answer.typed)
        if self.q.index + 1 < len(self.q.targets):
            self.q.index += 1
            self.q.hint = ""
            self.new_answer()
            self.guide()
            self.side()
            self.render()
            return False
        self.finish_question(False)
        return True

    def advance(self):
        if self.box.composing or not self.card:
            return
        if self.finished:
            self.reset(self.mode)
        elif self.complete:
            self.next_card()
        elif self.box.deferred:
            text = clean(self.box.text())
            if not text:
                self.notice("請先輸入答案。")
                return
            if self.answer.check(text):
                for _ in text:
                    self.log_key(True)
                self.accept_part()
            else:
                self.log_key(False)
                self.audio.play("error")
                self.responses.append(text)
                self.finish_question(True)

    def finish_question(self, wrong):
        self.complete = True
        s = self.data["cards"][self.card["text"]]
        s["attempts"] += 1
        s["clears"] += int(not wrong)
        s["mastery"] = round((1 - s["errors"] / s["keys"]) * min(1, s["clears"] / 5), 3)
        self.count += 1
        if not wrong:
            self.audio.play("clear")
        if self.speed:
            self.persist()
            if self.mode == 4 and self.count == 20:
                self.finish(time.monotonic())
            else:
                self.next_card()
            return
        self.event = schedule.record(
            self.data,
            self.q,
            self.mistakes,
            time.monotonic() - self.question_start,
            wrong,
        )
        self.persist()
        self.selector_state()
        self.side()
        self.render()
        self.status()
        self.box.review = True
        self.box.setReadOnly(True)
        self.box.setText("  /  ".join(self.responses))
        self.box.setFocus()
        self.notice(
            schedule.RESULTS[self.event["result"]] + "   ·   請評價或按 Enter 繼續",
            GREEN,
        )
        if wrong:
            self.notice("與原句不一致", RED)
            self.note.setTextFormat(Qt.RichText)
            self.note.setText(
                "與原句不一致　" + diff(self.responses[-1], self.answer.expected)
            )
        elif self.wrong_keys:
            self.notice(
                "已完成　輸入差異："
                + "、".join(f"第{i + 1}位 {c}" for i, c in self.wrong_keys[:6]),
                YELLOW,
            )
        self.next_btn.setText("下一題  Enter")
        self.next_btn.setEnabled(True)
        self.clear_btn.setText("再練  Esc")
        for b in self.ratings:
            b.show()
        self.box.setFocus()

    def rate(self, n):
        if self.complete and self.event and not self.speed:
            schedule.rate(self.data["sentences"][self.card["id"]], self.event, n)
            self.persist()
            self.next_card()

    def report(self, result, record):
        self.status()
        self.selector_state()
        self.timer.setStyleSheet("")
        self.timer.setText(f"{result['seconds']:.2f} 秒")
        self.tags.setText("NEW PB!" if record else "挑戰完成")
        self.meaning.setText(f"{self.count} 題   ·   {self.score} 分")
        self.kana.clear()
        self.title.setText(f"<h1>{result['accuracy']}%   /   {result['cpm']} CPM</h1>")
        self.keys.clear()
        self.notice(f"最高 Combo {self.best}　按 Enter 再玩一次", GREEN)
        self.box.clear()
        self.box.setPlaceholderText("挑戰完成")
        self.box.review = True
        self.voice_btn.setEnabled(False)
        self.next_btn.setText("再玩  Enter")
        self.next_btn.setEnabled(True)
        self.bar.setValue(100)
        self.audio.play("clear")


def create_app():
    app = QApplication.instance() or QApplication(sys.argv)
    font = QFont()
    font.setFamilies(
        [
            "Yu Gothic UI",
            "Meiryo",
            "Noto Sans JP",
            "Microsoft JhengHei UI",
            "Noto Sans CJK JP",
        ]
    )
    app.setFont(font)
    from widgets import STYLE

    app.setStyleSheet(STYLE)
    return app


if __name__ == "__main__":
    app = create_app()
    try:
        window = Window()
    except (OSError, ValueError) as error:
        QMessageBox.critical(None, "無法載入資料", str(error))
        sys.exit(1)
    window.show()
    sys.exit(app.exec())
