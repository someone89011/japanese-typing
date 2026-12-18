from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QSpinBox,
    QTextBrowser,
    QVBoxLayout,
)

import library as db
from model import CATEGORIES, LEVELS, adapt
from schedule import RESULTS
from widgets import TEAL, btn, combo, label, row, section


def dialog(parent, title, w, h):
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.resize(w, h)
    layout = QVBoxLayout(dlg)
    layout.setContentsMargins(24, 22, 24, 22)
    layout.setSpacing(14)
    layout.addWidget(label(title, "heading"))
    return dlg, layout


def settings_dialog(w):
    d, l = dialog(w, "學習與顯示設定", 430, 390)
    checks = {}
    for key, name in [
        ("demo", "啟用 30 條 N5 示範題"),
        ("kana", "顯示假名　F7"),
        ("roman", "跟打時顯示羅馬字　F8"),
        ("colors", "詞性顏色拆解　F9"),
        ("mute", "靜音　Ctrl+M"),
    ]:
        checks[key] = QCheckBox(name)
        checks[key].setChecked(w.config[key])
        l.addWidget(checks[key])
    goal = QSpinBox()
    goal.setRange(1, 500)
    goal.setValue(w.config["goal"])
    l.addLayout(row(label("每日目標"), goal))
    l.addWidget(label("填空及默寫會自動隱藏答案。", "muted"))
    l.addLayout(row(None, btn("取消", d.reject), btn("儲存設定", d.accept, "primary")))
    if d.exec():
        w.config.update(
            {key: v.isChecked() for key, v in checks.items()}, goal=goal.value()
        )


def statistics(w, s):
    d, l = dialog(w, "學習統計", 780, 660)
    view = QTextBrowser()
    l.addWidget(view)

    def metric(title, value):
        return f'<td width="33%"><span style="color:#94A3B8">{title}</span><br><span style="font-size:23px;color:{TEAL}">{value}</span></td>'

    items = [
        ("今日完成", s["today"]),
        ("新學例句", s["new"]),
        ("重溫", s["today"] - s["new"]),
        ("獨立回憶正確率", s["accuracy"]),
        ("提示完成率", s["assisted"]),
        ("目前待重溫", s["due"]),
        ("今日練習時間", f"{s['seconds'] // 60} 分 {s['seconds'] % 60} 秒"),
        ("連續學習", f"{s['run']} 日"),
        ("連續獨立答啱", s["streak"]),
    ]
    html = "" if w.data["events"] else "未有學習紀錄，完成第一題後會在這裡顯示。"
    html += (
        '<table width="100%" cellpadding="7" bgcolor="#121824">'
        + "".join(
            "<tr>" + "".join(metric(*v) for v in items[i : i + 3]) + "</tr>"
            for i in range(0, 9, 3)
        )
        + "</table>"
    )
    html += section(
        "今日作答", "　".join(f"{v} {s['counts'][k]}" for k, v in RESULTS.items())
    )
    html += section(
        "智能難度分布（含未學）",
        "　".join(f"LV{i}  {s['levels'][i]}" for i in range(1, 7)),
    )
    html += section("最近七日", "　".join(f"{k} · {v}" for k, v in s["week"]))
    html += section(
        "最常提示的詞組",
        "、".join(f"{k} × {v}" for k, v in s["hints"]) or "暫無提示紀錄",
    )
    html += section(
        "統計範圍",
        "獨立率按今日 LV3–6 作答計，提示率按今日全部作答計。計時挑戰獨立記錄。",
    )
    view.setHtml(html)
    l.addWidget(btn("返回練習", d.accept))
    d.exec()


def preview(w, items, duplicates, errors):
    d, l = dialog(w, "匯入前預覽", 730, 540)
    l.addWidget(label(f"可匯入 {len(items)}　重複 {duplicates}　失敗 {len(errors)}"))
    view = QPlainTextEdit()
    view.setReadOnly(True)
    view.setPlainText("\n".join(errors) + "\n" + db.dump(items))
    l.addWidget(view)
    if items:
        l.addLayout(
            row(
                btn("取消", d.reject),
                None,
                btn("已核對，直接加入", lambda: d.done(2)),
                btn("放入待審核", d.accept, "primary"),
            )
        )
    else:
        l.addWidget(btn("關閉", d.reject))
    return d.exec()


def manage(w):
    d, l = dialog(w, "題庫管理  /  AI 出題", 920, 690)
    level = combo(LEVELS)
    category = combo(list(CATEGORIES.values()), 1)
    count = QSpinBox()
    count.setRange(1, 100)
    count.setValue(10)
    topic = QLineEdit("日常生活")

    def copy():
        w.copy_progress(
            level.currentText(),
            list(CATEGORIES)[category.currentIndex()],
            count.value(),
            topic.text(),
        )
        info.setText("已複製出題提示，請貼到 AI，複製回覆後點擊「剪貼簿匯入」。")

    l.addLayout(
        row(level, category, count, topic, btn("複製 AI 提示", copy, "primary"))
    )
    info = label("選擇題目可檢視原始資料。待審核題目不會出現在練習。", "muted")
    info.setWordWrap(True)
    l.addWidget(info)
    source = combo(["已確認", "待審核 AI", "示範題"])
    listing = QListWidget()
    detail = QPlainTextEdit()
    detail.setReadOnly(True)

    def current():
        return (w.bank.raw, w.bank.pending, w.bank.demo)[source.currentIndex()]

    def show(i):
        detail.setPlainText(db.dump(current()[i]) if 0 <= i < len(current()) else "")
        for b in (approve, reject):
            b.setEnabled(i >= 0 and source.currentIndex() == 1)

    def reload():
        listing.clear()
        for item in current():
            try:
                c = adapt(item)
                listing.addItem(f"{c['level']}   {c['jp']}")
            except ValueError as e:
                listing.addItem("無效題目 " + str(e))
        listing.setCurrentRow(0)
        show(listing.currentRow())
        total.setText(f"{len(current())} 題")

    def change(yes):
        try:
            (w.bank.approve if yes else w.bank.remove)(listing.currentRow())
            reload()
        except (ValueError, OSError) as e:
            QMessageBox.warning(d, "處理失敗", str(e))

    def bring():
        w.import_cards()
        source.setCurrentIndex(1)
        reload()

    def export(backup):
        name = "backup" if backup else "deck-export"
        path, _ = QFileDialog.getSaveFileName(
            d,
            "儲存",
            name + "-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json",
            "JSON (*.json)",
        )
        if path:
            try:
                target = Path(path)
                if target.resolve().parent == db.DATA.resolve() and target.name in (
                    "deck.json",
                    "progress.json",
                    "pending.json",
                    "demo.json",
                    "settings.json",
                ):
                    raise ValueError("請選其他檔名，以免覆蓋使用中資料。")
                if backup:
                    w.bank.backup(target, w.data, w.config)
                else:
                    db.save(target, current())
                info.setText("已儲存 " + path)
            except (ValueError, OSError) as e:
                QMessageBox.warning(d, "匯出失敗", str(e))

    total = label()
    approve = btn("確認收錄", lambda: change(True))
    reject = btn("捨棄這題", lambda: change(False))
    l.addLayout(row(source, total, None, approve, reject))
    l.addLayout(row(listing, detail), 1)
    l.addLayout(
        row(
            btn("剪貼簿匯入", bring),
            btn("匯出所選題庫", lambda: export(False)),
            btn("完整備份", lambda: export(True)),
            None,
            btn("返回練習", d.accept, "primary"),
        )
    )
    listing.currentRowChanged.connect(show)
    source.currentIndexChanged.connect(reload)
    reload()
    d.exec()
