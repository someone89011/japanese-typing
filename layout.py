"""Widget assembly. Actions and state belong to the window controller."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from practice import NAMES
from widgets import Details, TypingBox, btn, combo, label, panel, row


def build(w):
    w.resize(1366, 768)
    w.setWindowTitle(
        "日文用法與句式深度學習   /   Japanese Deep Usage & Pattern Trainer   2.0"
    )
    w.setObjectName("root")
    root = QVBoxLayout(w)
    root.setContentsMargins(0, 0, 0, 0)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    root.addWidget(scroll)
    container = QWidget()
    container.setStyleSheet("QWidget#canvas{background:#0B0F17}")
    container.setObjectName("canvas")
    scroll.setWidget(container)
    page = QVBoxLayout(container)
    page.setContentsMargins(26, 18, 26, 16)
    page.setSpacing(11)

    def strip(layout):
        widget = QWidget()
        layout.setContentsMargins(0, 0, 0, 0)
        widget.setLayout(layout)
        page.addWidget(widget)
        return widget

    mark = label("文", "mark", True)
    mark.setFixedSize(40, 40)
    names = {
        5: "今日學習",
        0: "單字學習",
        1: "文法句式",
        2: "未熟重溫",
        3: "60 秒",
        4: "Sprint",
    }
    w.nav = {
        i: btn(name, lambda i=i: w.reset(i), "nav", True) for i, name in names.items()
    }
    w.input_mode = btn("羅馬字  F6", w.switch_input, "", True)
    w.mute = btn("靜音", lambda: w.toggle("mute"), "", True)
    w.header = strip(
        row(
            mark,
            label("日文深度學習", "brand"),
            None,
            *list(w.nav.values())[:4],
            btn("學習統計", w.statistics, "nav"),
            None,
            w.input_mode,
            w.mute,
            btn("顯示與設定", w.settings),
        )
    )
    w.stats = label("", "muted")
    w.timer = label("", "brand")
    w.focus_btn = btn("專注  F11", w.focus_mode, "", True)
    w.controls = strip(
        row(w.nav[3], w.nav[4], None, w.stats, None, w.timer, w.focus_btn)
    )
    w.level = combo(
        ["智能難度"] + [f"LV{i}  {s}" for i, s in enumerate(NAMES, 1)],
        w.config["level"],
    )
    w.scope = combo(["完整句子", "局部填空"], w.config["scope"])
    w.judge = combo(["自動判斷", "即時判斷", "完成後判斷"], w.config["judge"])
    w.level.currentIndexChanged.connect(w.set_level)
    w.scope.currentIndexChanged.connect(w.set_scope)
    w.judge.currentIndexChanged.connect(w.set_judge)
    w.copy_btn = btn("複製進度問 AI", w.copy_progress)
    w.import_btn = btn("剪貼簿匯入", w.import_cards)
    w.bank_btn = btn("題庫管理", w.manage)
    w.toolbar = strip(
        row(
            label("難度", "muted"),
            w.level,
            label("範圍", "muted"),
            w.scope,
            label("判斷", "muted"),
            w.judge,
            None,
            w.copy_btn,
            w.import_btn,
            w.bank_btn,
        )
    )
    columns = QHBoxLayout()
    columns.setSpacing(18)
    page.addLayout(columns, 1)
    w.left, left = panel(21)
    left.setSpacing(10)
    w.right, right = panel(18)
    columns.addWidget(w.left, 63)
    columns.addWidget(w.right, 37)
    w.left.setMinimumWidth(640)
    w.right.setMinimumWidth(410)
    w.left.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
    w.right.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
    w.tags = label("", "badge")
    w.subtitle = label("", "muted")
    w.mode_label = label("", "muted")
    left.addLayout(row(w.tags, w.subtitle, None, w.mode_label))
    left.addStretch(2)
    for name, style in [
        ("meaning", "heading"),
        ("kana", "kana"),
        ("title", ""),
        ("keys", "roman"),
    ]:
        item = label("", style, True)
        item.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        item.setWordWrap(True)
        if name in ("title", "keys"):
            item.setTextFormat(Qt.RichText)
        left.addWidget(item)
        setattr(w, name, item)
    left.addStretch(2)
    w.note = label("", "muted", True)
    w.note.setWordWrap(True)
    w.note.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    left.addWidget(w.note)
    w.bar = QProgressBar()
    w.bar.setTextVisible(False)
    w.bar.setFixedHeight(6)
    left.addWidget(w.bar)
    w.box = TypingBox()
    w.box.setObjectName("answer")
    w.box.setAlignment(Qt.AlignCenter)
    w.box.submitted.connect(w.submit)
    w.box.advance.connect(w.advance)
    w.box.undo_key.connect(w.undo_key)
    w.box.rating.connect(w.rate)
    left.addWidget(w.box)
    w.help_btn = btn("提示  Ctrl+H", w.hint)
    w.voice_btn = btn("朗讀  Ctrl+Space", w.speak)
    w.clear_btn = btn("重打  Esc", w.restart)
    w.reveal_btn = btn("看答案", w.reveal)
    w.next_btn = btn("提交  Enter", w.advance, "primary")
    left.addLayout(
        row(w.help_btn, w.voice_btn, w.clear_btn, w.reveal_btn, None, w.next_btn)
    )
    w.ratings = [
        btn(name, lambda i=i: w.rate(i))
        for i, name in enumerate(
            ["1  完全唔識", "2  有啲困難", "3  正常答到", "4  非常熟悉"], 1
        )
    ]
    left.addLayout(row(*w.ratings))
    w.stack = QStackedWidget()
    w.details = Details()
    w.stack.addWidget(w.details)
    locked = QWidget()
    locked_box = QVBoxLayout(locked)
    locked_box.setSpacing(22)
    locked_box.addWidget(label("回憶練習", "heading"))
    w.goal = label("", "muted")
    w.goal.setWordWrap(True)
    locked_box.addWidget(w.goal)
    w.clue = label()
    w.clue.setStyleSheet(
        "color:#FBBF24;background:#26251F;border-radius:10px;padding:16px;font-size:17px"
    )
    w.clue.setWordWrap(True)
    locked_box.addWidget(w.clue)
    locked_box.addStretch()
    info = label("完成或揭曉後，即可查看句子拆解及文法。", "muted")
    info.setWordWrap(True)
    locked_box.addWidget(info)
    w.stack.addWidget(locked)
    right.addWidget(w.stack)
    for key, action in [
        ("F1", w.nav[0]),
        ("F2", w.nav[1]),
        ("F3", w.nav[2]),
        ("F4", w.nav[3]),
        ("F5", w.nav[4]),
        ("F6", w.input_mode),
        ("F10", w.nav[5]),
        ("Ctrl+R", w.reveal_btn),
        ("Ctrl+B", w.bank_btn),
        ("Ctrl+M", w.mute),
        ("F11", w.focus_btn),
        ("Ctrl+H", w.help_btn),
        ("Ctrl+Space", w.voice_btn),
        ("Esc", w.clear_btn),
        ("Ctrl+Shift+C", w.copy_btn),
        ("Ctrl+Shift+V", w.import_btn),
    ]:
        QShortcut(
            key, w, activated=lambda b=action: None if w.box.composing else b.click()
        )
    for key, name in [("F7", "kana"), ("F8", "roman"), ("F9", "colors")]:
        QShortcut(
            key,
            w,
            activated=lambda n=name: w.toggle(n) if not w.box.composing else None,
        )

    def difficulty(index):
        if not w.box.composing and w.level.isEnabled():
            w.level.setCurrentIndex(index)
            w.box.setFocus()

    for i in range(7):
        QShortcut(f"Ctrl+{i}", w, activated=lambda i=i: difficulty(i))
