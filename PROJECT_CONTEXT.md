# 日文用法與句式深度學習 v2.0

Japanese Deep Usage & Pattern Trainer 服務以繁體中文、廣東話學習日文的人。練習單位是同一句自然日文。先跟打看到字形、讀音及搭配，再逐步收起羅馬字、詞組、接續，最後由中文默寫。系統核對曾學的原句，不評斷自由作文。

## 啟動與測試

Windows 10/11 建議 Python 3.12 x64，雙擊 run.bat。Linux 或手動開發使用下列指令，Windows 請把 .venv/bin 換成 .venv\Scripts。requirements.txt 含 PySide6 及 pytest。日常執行不依賴 Ruff。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m compileall -q -x '/[.]venv/' .
.venv/bin/python -m pytest -q
.venv/bin/python main.py
```

開發時可另裝 `python -m pip install ruff`，執行 `ruff check .` 及 `ruff format --check .`。測試會為 Qt 設定 offscreen 並把個人資料路徑切到暫存目錄。專案從 Python 原始碼啟動，不需要額外編譯前端或啟動服務。

## 程式結構與重要決定

- main.py 的 Window 負責 Qt 事件、作答流程、切題、揭曉、差異顯示及持久化。layout.py 配置雙欄，widgets.py 提供輸入框、語塊排版及解析分頁，dialogs.py 管理設定、統計、題庫及預覽。
- model.py 驗證句子、語塊、遮蔽群組，提供舊資料的記憶體轉換。library.py 管理 JSON、重複檢查、逐筆預覽、確認入庫、備份及 AI 提示。settings.py 負責預設值和設定載入。題庫、進度各自存檔，先寫臨時檔再取代目標。
- practice.py 在出題時選定 Span，建立 Question。只按使用者選擇調整作答範圍，畫面更新、重打和縮放不重抽。作答中不提供完整羅馬字，遮蔽時清空解析頁，朗讀只由使用者主動觸發。Answer 接受羅馬字或逐個語塊確認的原文及假名。romaji.py 保留多個可能輸入路徑。
- selection.py 篩選類別、可用難度、到期項目及未熟題權重。schedule.py 管理獨立成功、輔助完成、錯誤、智能難度、間隔和事件統計。調整初始重溫時間請看 INTERVALS，單位為分鐘。手動模式可自由練高階題，智能升級只計目前排定難度的表現。
- arcade.py 管理計時、Combo、分數、CPM 及 PB。sound.py 首次本地生成 WAV，預載音效池並按需載入 Qt 系統語音。計時挑戰仍自動換題，不影響例句回憶排程。
- tests/test_core.py、tests/test_learning.py、tests/test_ui.py 分別驗證舊核心、資料及學習規則、Qt 鍵盤與操作。docs/screenshots 使用隔離資料，沒有個人紀錄。
- 請勿把 data/deck.json、data/progress.json 當成可重建的測試輸出。新示範題只修改 data/demo.json，保留既有語句及語塊 ID。詳見 [資料格式](DATA_SCHEMA.md)。
