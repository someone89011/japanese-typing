# かな｜日文打字與句式練習

Windows 10 / 11 建議安裝 Python 3.12 x64（勾選加入 PATH），解壓到可寫入的資料夾，雙擊 **run.bat**。第一次會連網安裝 PySide6 和 pytest，之後依賴齊全時直接離線啟動。若要在完全離線的電腦安裝，可先於相同 Python 版本的 Windows 電腦執行 `python -m pip download -r requirements.txt -d wheels`，複製 wheels 到專案根目錄，在命令提示字元設定 `set PIP_NO_INDEX=1` 和 `set PIP_FIND_LINKS=wheels` 後執行 run.bat。

|按鍵|功能|
|---|---|
|F1 / F2 / F3|單字、句式、錯題特訓。沒有錯題時混合練習|
|F4 / F5|60 秒衝分、20 題 Sprint。第一個有效輸入開始計時|
|F6|切換羅馬字與 IME。切換模式會重開本輪|
|F7 / Ctrl+M|隱藏或顯示假名、靜音|
|Enter / Esc|解析後下一題或結算後重玩、回到輸入框|
|Ctrl+Shift+C / Ctrl+Shift+V|複製 AI 提示、匯入剪貼簿題目。挑戰進行中停用|

羅馬字依假名拼寫，は 打 ha，を 打 wo。句末、母音、な行和や行之前的 ん 打 nn，其他位置可打 n 或 nn。長音符號用 -。IME 模式請自行啟用 Windows 日文輸入法，按原文或全假名確認，避免混合兩種寫法。組字時可修改，確認後錯字不前進。

每個正確字母或 IME 確認字元增加 1 Combo，得分為 10 加當前連擊（加分上限 50）。錯誤歸零連擊，每 5 連擊在衝分模式加 2 秒，因此快速準確輸入可以持續延長挑戰。CPM 按實際經過時間計算。兩種輸入分開記錄最高分或 Sprint 最短時間。熟練度為正確率乘以完成次數係數（5 次封頂）。特訓優先抽有錯誤紀錄的題，按錯誤率和未熟練程度加權。

進度與題庫在 data 內，請備份並避免同時開啟多份。程式只寫入剪貼簿，是否把進度貼到外部服務由你決定。外部 AI 回覆須為與 deck.json 相同的物件陣列，可包 Markdown。格式錯誤整批拒絕，日文題目忽略標點、空白、平片假名差異後去重。音效於首次啟動生成在 sounds。

## 開發與測試

使用 Python 3.10–3.13，建立虛擬環境並安裝 requirements.txt。Windows 可直接使用 run.bat 建好的環境執行 `.venv\Scripts\python.exe -m pytest -q`。Linux 可執行下列命令，測試自動使用 Qt offscreen 平台。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python main.py
```
