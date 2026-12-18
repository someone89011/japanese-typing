# 日文用法與句式深度學習 · v2.0
Japanese Deep Usage & Pattern Trainer — Progressive Recall & Cloze Typing

用同一句日文，由跟打、遮蔽詞組到看中文默寫。日常練習離線運作，毋須帳戶或 API。內建獨立的 30 句 N5 示範庫，同時可用原有 15 題。

![文法填空](docs/screenshots/1366-lv4.png)

## Windows 啟動與升級

Windows 10 / 11 建議安裝 Python 3.12 x64（勾選加入 PATH），解壓到可寫入的資料夾，雙擊 **run.bat**。第一次會連網安裝 PySide6 和 pytest，之後依賴齊全時直接離線啟動。若要在完全離線的電腦安裝，可先於相同 Python 版本的 Windows 電腦執行 `python -m pip download -r requirements.txt -d wheels`，複製 wheels 到專案根目錄，在命令提示字元設定 `set PIP_NO_INDEX=1` 和 `set PIP_FIND_LINKS=wheels` 後執行 run.bat。

**舊版用戶** 請先關閉 App，備份舊資料夾。把新版解壓到另一個可寫入的資料夾，將舊版的 `data/deck.json`、`data/progress.json` 複製到新版同名位置，取代新版的初始資料。保留新 `data/demo.json`。從 v2 升級也要帶走 `pending.json`、`settings.json`（如有）。不要同時開兩個實例。用 Git 更新前先備份本地修改，切勿提交私人學習紀錄。

羅馬字模式毋須安裝日文輸入法。想用假名請先啟用 Windows 日文 IME。朗讀使用 Qt 可見的本機日文語音，需安裝 Windows 日文文字轉語音套件。缺少語音時仍可打字，App 不會把題目傳到網上。

## 第一輪練習

按 F2 選文法，從 LV1 開始。打完先看右邊的接續及使用場合，按 Ctrl+3 把同一句變成詞組填空，再按 Ctrl+6 試默寫。切換難度會開新一輪。按 Enter 換題。想由系統安排難度，按 Ctrl+0。

|難度|畫面及輸入|
|---|---|
|LV1 完整跟打|中文、假名、日文與羅馬字，打全句|
|LV2 閱讀跟打|收起羅馬字，打全句|
|LV3 詞組填空|優先遮蔽名詞、形容詞或固定配搭|
|LV4 文法填空|優先遮蔽助詞、動詞、接續或文法組合|
|LV5 多重填空|兩段互不重疊的空格，保留上下文|
|LV6 完全默寫|只看中文，按原句輸入，再按 Enter 核對|

LV3–5 預設打完整句子。選「局部填空」後，依次輸入青綠色空格。即時判斷自動跳格，完成後判斷則每格按 Enter。自動判斷在 LV6 使用完成後判斷，其他難度用即時。作答時切換判斷或範圍會清空輸入，保留遮蔽及已用提示。舊題沒有分詞，支援 LV1、2、6，手動填空只會抽有適用語塊的題。

例子「図書館で大きな声を出してはいけません。」若空格是「大きな声」，局部只打 `ookinakoe`，完整則打 `toshokandeookinakoewodashitehaikemasenn`。可用 shi/si、cha/tya、kitte/kixtute 等變體。助詞按字形輸入 ha、he、wo。ん 在字尾、母音、な行和や行前打 nn，其他位置可打 n 或 nn。長音符用 -。忽略標點、空白與大小寫。假名模式可逐個語塊輸入讀音或原文。

## 快捷鍵

|按鍵|操作|
|---|---|
|F1 / F2 / F3 / F10|單字、文法、未熟重溫、今日學習|
|F4 / F5|60 秒衝分、20 題 Sprint|
|F6 / F7 / F8 / F9|切換輸入、假名顯示、跟打羅馬字、詞性顏色|
|F11|專注模式，重按退出|
|Ctrl+0 / Ctrl+1 至 6|智能難度、手動 LV1 至 6|
|Ctrl+H / Ctrl+R|逐級提示、揭曉答案|
|Ctrl+Space / Ctrl+M|朗讀、靜音。若系統佔用快捷鍵可點按鈕|
|Backspace / Esc|退一字、重打。完成後 Esc 再練，挑戰中 Esc 重開|
|Enter|提交、下一題或挑戰結算後重玩|
|1 / 2 / 3 / 4|完成後評價並換題。完全唔識、有啲困難、正常答到、非常熟悉|
|Ctrl+B / Ctrl+Shift+C / Ctrl+Shift+V|題庫管理、複製進度問 AI、剪貼簿匯入|

「今日學習」會優先抽到期及未學例句，避開最近三題，有餘力可繼續練習。「未熟重溫」參考錯誤、提示及到期紀錄。跟打不計獨立回憶。智能難度下 LV1–2 無誤跟打後進級，LV3 起同級連續兩次獨立正確才升級。提示或朗讀後完成維持難度，揭曉及答錯安排短期重溫。連續失敗才降級。預設四個評價起始間隔為 1 分鐘、10 分鐘、1 天、4 天。按 Enter 使用預估評價。

兩種挑戰固定為即時全句跟打，第一個字開始計時，完成立即換題。每個正確字元增加 1 Combo，得分為 10 加當前連擊（加分上限 50），錯誤歸零連擊。每 5 連擊在 60 秒模式加 2 秒，因此可超過一分鐘。兩種輸入分別記錄最高分或 Sprint 最短時間。挑戰不計入每日回憶統計。

## 題庫與備份

1. 在題庫管理選 N5–N1、單字或文法、數量及主題，複製提示。提示包括題目清單、弱項與錯誤統計，請確認願意分享才貼到外部 AI。
2. 複製 AI 回覆，按「剪貼簿匯入」。先核對預覽、失敗原因及重複數。可放入「待審核 AI」或核對後直接加入。
3. 在待審核清單選題，按「確認收錄」才會加入日常練習。工具只做結構及輸入可行性檢查，請自行核對日語自然度。
4. 「匯出所選題庫」輸出可重新匯入的陣列。「完整備份」輸出個人題庫、待審核、進度、設定四部分。還原時關閉 App，將四個欄位值分別存回對應 JSON，詳見資料格式。

## 畫面與文件

Qt 離屏實際操作截圖，使用隔離的練習資料。統計與題庫為獨立對話框。

|畫面|1366 × 768|1920 × 1080|
|---|---|---|
|完整跟打|[查看](docs/screenshots/1366-lv1.png)|[查看](docs/screenshots/1920-lv1.png)|
|閱讀跟打|[查看](docs/screenshots/1366-lv2.png)|[查看](docs/screenshots/1920-lv2.png)|
|詞組填空|[查看](docs/screenshots/1366-lv3.png)|[查看](docs/screenshots/1920-lv3.png)|
|文法填空|[查看](docs/screenshots/1366-lv4.png)|[查看](docs/screenshots/1920-lv4.png)|
|多重填空|[查看](docs/screenshots/1366-lv5.png)|[查看](docs/screenshots/1920-lv5.png)|
|完全默寫|[查看](docs/screenshots/1366-lv6.png)|[查看](docs/screenshots/1920-lv6.png)|
|答題完成|[查看](docs/screenshots/1366-result.png)|[查看](docs/screenshots/1920-result.png)|
|學習統計|[查看](docs/screenshots/1366-stats.png)|[查看](docs/screenshots/1920-stats.png)|
|題庫管理|[查看](docs/screenshots/1366-bank.png)|[查看](docs/screenshots/1920-bank.png)|

- [開發與測試](PROJECT_CONTEXT.md)
- [題庫與進度格式](DATA_SCHEMA.md)
- [AI 出題提示](AI_QUESTION_PROMPT.md)
- [版本紀錄](CHANGELOG.md)
- [限制及後續工作](ROADMAP.md)
