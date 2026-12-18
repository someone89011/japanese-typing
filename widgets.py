from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
)

from model import TYPES

TEAL = "#2DD4BF"
RED = "#FB7185"
GREEN = "#34D399"
DIM = "#94A3B8"
PURPLE = "#A78BFA"
YELLOW = "#FBBF24"
WHITE = "#F1F5F9"
STYLE = """
QWidget {color:#F1F5F9; font-size:15px;}
QWidget#root,QDialog,QMessageBox {background:#0B0F17}
QFrame#card {background:#121824;border:1px solid #233044;border-radius:17px}
QLabel {background:transparent}
QLabel#brand {font-size:18px; font-weight:700}
QLabel#mark {background:#2DD4BF;color:#072528;font-size:22px;font-weight:800;border-radius:10px}
QLabel#muted {color:#94A3B8;font-size:14px}
QLabel#badge {background:#103333;color:#5EEAD4;border-radius:6px;padding:5px 10px;font-weight:600}
QLabel#heading {font-size:22px;font-weight:600}
QLabel#kana {font-size:19px;color:#B4C1D5}
QLabel#roman {font-family:Consolas,'DejaVu Sans Mono',monospace;font-size:18px;color:#94A3B8}
QPushButton,QComboBox,QSpinBox,QTabBar::tab {background:#192233;padding:8px 12px;border:1px solid #29374C;border-radius:8px}
QPushButton:hover,QComboBox:hover,QPushButton:focus {border-color:#2DD4BF}
QPushButton:disabled,QComboBox:disabled {color:#64748B}
QPushButton#nav,QTabBar::tab {background:transparent;color:#A7B5C8;border:0px;border-radius:0px;border-bottom:2px solid transparent;padding:10px 9px}
QPushButton#nav:checked,QTabBar::tab:selected {color:#2DD4BF;border-bottom:2px solid #2DD4BF}
QPushButton#nav:hover {color:#F1F5F9}
QPushButton:checked {background:#103333;color:#5EEAD4;border-color:#23655F}
QPushButton#primary {background:#2DD4BF;color:#082C2C;font-weight:bold;padding:9px 17px}
QPushButton#primary:hover {background:#70E6D5}
QPushButton#primary:disabled {background:#192233;color:#8191A9;border-color:#29374C}
QComboBox::drop-down {border:none;width:16px}
QComboBox {padding-right:19px}
QAbstractItemView,QMenu {background:#192233;selection-background-color:#175251;border:1px solid #27364A}
QLineEdit,QPlainTextEdit {background:#0B111C;border:1px solid #334155;border-radius:10px;padding:10px;selection-background-color:#235B61}
QLineEdit#answer {font-size:20px;padding:13px 18px}
QLineEdit:focus {border:1px solid #2DD4BF}
QProgressBar {background:#253247;border-radius:3px;border:none}
QProgressBar::chunk {background:#2DD4BF;border-radius:3px}
QTabWidget::pane,QTextBrowser,QScrollArea {border:none;background:transparent}
QScrollBar:vertical {background:transparent;width:8px}
QScrollBar::handle:vertical {background:#35455C;border-radius:4px;min-height:24px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
QToolTip {background:#192233;color:#F1F5F9}
"""


def btn(text, fn, style="", toggle=False):
    b = QPushButton(text)
    b.setObjectName(style)
    b.setCheckable(toggle)
    b.clicked.connect(lambda: fn())
    b.setCursor(Qt.PointingHandCursor)
    b.setAutoDefault(False)
    return b


def label(text="", style="", center=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(style)
    if center:
        w.setAlignment(Qt.AlignCenter)
    return w


class Selector(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        pen = QPainter(self)
        pen.setRenderHint(QPainter.Antialiasing)
        pen.setPen(QPen(QColor(DIM), 1.5))
        x, y = self.width() - 14, self.height() // 2
        pen.drawLine(x - 4, y - 2, x, y + 2)
        pen.drawLine(x, y + 2, x + 4, y - 2)
        pen.end()


def combo(items, index=0):
    w = Selector()
    w.addItems(items)
    w.setCurrentIndex(index)
    return w


def row(*items):
    box = QHBoxLayout()
    box.setSpacing(9)
    for item in items:
        if item is None:
            box.addStretch()
        else:
            box.addWidget(item)
    return box


def panel(margin=22):
    p = QFrame()
    p.setObjectName("card")
    box = QVBoxLayout(p)
    box.setContentsMargins(margin, margin, margin, margin)
    box.setSpacing(13)
    return p, box


class TypingBox(QLineEdit):
    submitted = Signal(str)
    advance = Signal()
    undo_key = Signal()
    rating = Signal(int)
    ime = composing = deferred = review = False

    def inputMethodEvent(self, event):
        if not self.ime or self.review:
            event.ignore()
            return
        self.composing = bool(event.preeditString())
        super().inputMethodEvent(event)
        if event.commitString() and not self.deferred:
            if not self.composing:
                self.clear()
            self.submitted.emit(event.commitString())

    def keyPressEvent(self, event):
        if self.composing:
            super().keyPressEvent(event)
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.advance.emit()
        elif self.review:
            if event.text() in ("1", "2", "3", "4"):
                self.rating.emit(int(event.text()))
        elif self.deferred:
            super().keyPressEvent(event)
        elif event.key() == Qt.Key_Backspace:
            self.undo_key.emit()
        elif (
            event.text()
            and event.text().isprintable()
            and not (event.modifiers() & (Qt.ControlModifier | Qt.AltModifier))
        ):
            self.submitted.emit(event.text())
        else:
            event.ignore()


def jp_html(q, done, highlight, width):
    colors = (
        {"noun": "#76B5FF", "verb": PURPLE, "particle": YELLOW, "grammar": TEAL}
        if highlight
        else {"grammar": TEAL}
    )
    blocks = []
    i = 0
    while i < len(q.parts):
        p = q.parts[i]
        n = next((j for j, s in enumerate(q.spans) if s.start == i), None)
        if n is not None and q.locked and not done and not (q.local and n < q.index):
            active = not q.local or n == q.index
            color = TEAL if active else DIM
            blocks.append((" ＿＿＿＿ ", color, True))
            i = q.spans[n].end
        else:
            color = (
                GREEN
                if done and any(s.start <= i < s.end for s in q.spans)
                else colors.get(p["type"], WHITE)
            )
            if p["type"] == "punctuation" and blocks and not blocks[-1][2]:
                text, col, _ = blocks.pop()
                blocks.append((text + p["jp"], col, False))
            else:
                blocks.append((p["jp"], color, False))
            i += 1
    units = sum(len(b[0]) for b in blocks)
    size = max(21, min(44, int(width / max(13, units / 2.2))))
    if units > width // size and width / units >= 34:
        size = int(width / units)
    # Balance lines at boundaries instead of leaving an isolated suffix.
    limit = max(8, int(width / size))
    lines = [[]]
    used = 0
    for b in blocks:
        if used and used + len(b[0]) > limit:
            used = 0
            lines.append([])
        lines[-1].append(b)
        used += len(b[0])
    if len(lines) > 1 and used <= 2 and len(lines[-2]) > 1:
        lines[-1].insert(0, lines[-2].pop())

    def token(b):
        bg = (
            (
                "background-color:#103737;"
                if b[1] == TEAL
                else "background-color:#202D41;"
            )
            if b[2]
            else ""
        )
        return f'<span style="{bg}color:{b[1]}">{escape(b[0])}</span>'

    return (
        f'<div style="font-size:{size}px;font-weight:600;line-height:110%">'
        + "<br>".join("".join(map(token, line)) for line in lines)
        + "</div>"
    )


def section(title, value, color=TEAL):
    detail = escape(value).replace("\n", "<br>")
    return f'<p style="margin-top:13px;color:{color};font-size:14px">{escape(title)}</p><p style="line-height:122%;margin-top:3px;font-size:16px">{detail}</p>'


class Details(QTabWidget):
    def __init__(self):
        super().__init__()
        for name in ("文法解析", "句子拆解", "相似用法", "實戰例句"):
            tab = QTextBrowser()
            tab.setFrameShape(QFrame.NoFrame)
            self.addTab(tab, name)

    def populate(self, c):
        for i in range(4):
            self.widget(i).clear()
        if not c:
            return
        ex = c["explanation"]
        content = f'<h2 style="color:{PURPLE}">{escape(c["grammar"])}</h2>'
        for key, name in zip(
            ("meaning", "connection", "usage", "tone", "register", "notes"),
            ("中文意思", "接續方式", "使用場合", "語氣", "語域", "注意事項"),
        ):
            if key in ex:
                content += section(name, ex[key], YELLOW if key == "notes" else TEAL)
        chunks = "".join(
            section(
                p["jp"] + "   ·   " + TYPES[p["type"]],
                p["kana"]
                + "　"
                + p.get("zh", "")
                + ("　原形 " + p["base"] if "base" in p else ""),
            )
            for p in c["chunks"]
            if p["type"] != "punctuation"
        )
        examples = "".join(
            section(e["jp"], e["kana"] + "\n" + e["zh"]) for e in c["examples"]
        )
        similar = section(
            c["grammar"],
            ex.get("similar", ex.get("notes", "舊題未附比較資料。")),
            PURPLE,
        )
        for i, text in enumerate(
            (content, chunks, similar, examples or "舊題未附延伸例句。")
        ):
            self.widget(i).setHtml(text)
            self.widget(i).verticalScrollBar().setValue(0)
