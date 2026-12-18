# 例句與紀錄格式 v2

所有檔案位於 data，使用 UTF-8。原始題庫採用 JSON 陣列。以下為完整有效的內建範例，直接匯入會報重複。

```json
[
  {
    "id": "n5_grammar_006",
    "schemaVersion": 2,
    "level": "N5",
    "category": "grammar",
    "topic": "公共場所",
    "jp": "図書館で大きな声を出してはいけません。",
    "kana": "としょかんでおおきなこえをだしてはいけません。",
    "zh": "在圖書館不可以大聲說話。",
    "grammar": "～てはいけません",
    "tags": [
      "～てはいけません",
      "公共場所"
    ],
    "chunks": [
      {
        "id": "c1",
        "jp": "図書館",
        "kana": "としょかん",
        "type": "noun",
        "maskable": true,
        "zh": "圖書館"
      },
      {
        "id": "c2",
        "jp": "で",
        "kana": "で",
        "type": "particle",
        "maskable": true,
        "zh": "動作地點"
      },
      {
        "id": "c3",
        "jp": "大きな声",
        "kana": "おおきなこえ",
        "type": "phrase",
        "maskable": true,
        "zh": "大聲"
      },
      {
        "id": "c4",
        "jp": "を",
        "kana": "を",
        "type": "particle",
        "maskable": true,
        "zh": "動作對象"
      },
      {
        "id": "c5",
        "jp": "出して",
        "kana": "だして",
        "type": "verb",
        "maskable": true,
        "zh": "發出",
        "base": "出す"
      },
      {
        "id": "c6",
        "jp": "はいけません",
        "kana": "はいけません",
        "type": "grammar",
        "maskable": true,
        "zh": "不可以"
      },
      {
        "id": "c7",
        "jp": "。",
        "kana": "。",
        "type": "punctuation",
        "maskable": false,
        "zh": "標點"
      }
    ],
    "maskGroups": [
      {
        "id": "g1",
        "type": "grammar",
        "label": "～てはいけません",
        "chunkIds": [
          "c5",
          "c6"
        ]
      },
      {
        "id": "g2",
        "type": "phrase",
        "label": "大きな声を出す",
        "chunkIds": [
          "c3",
          "c4",
          "c5"
        ]
      }
    ],
    "explanation": {
      "meaning": "表示禁止某項行為。",
      "connection": "動詞て形＋はいけません",
      "usage": "規則、規定及正式提醒",
      "notes": "口語可說「～ちゃだめ」。注意禁止和免除義務的差別。",
      "similar": "～てはいけません：禁止。\n～てもいいです：允許。\n～なくてもいいです：不做也可以。\n～なければなりません：必須做。",
      "tone": "正式提醒",
      "register": "日常會話及一般書面語"
    },
    "examples": [
      {
        "jp": "ここで写真を撮ってはいけません。",
        "kana": "ここでしゃしんをとってはいけません。",
        "zh": "這裡不可以拍照。"
      }
    ]
  }
]
```

## 題庫約定

- deck.json 儲存已確認的個人題目，demo.json 為獨立內建示範庫，pending.json 為待審核資料。後者首次使用時才建立。備份檔的 deck、pending、progress、settings 對應同名 JSON。還原時取各欄位的值，先另存現有檔案。
- id 為全庫穩定唯一字串。schemaVersion 為數字 2。level 取 N5、N4、N3、N2、N1，category 取 word 或 grammar。topic 是生活主題。tags 為非空字串陣列。
- jp 是原文，kana 為可直接打字的完整讀音（上限 240 字），zh 是繁中翻譯。grammar 表示文法名稱或固定配搭，單字類可省略。explanation 需要 meaning、connection、usage、notes，建議另附 tone、register、similar。examples 至少一筆，含 jp、kana、zh。
- chunks 按原文順序排列。每段包含句內唯一的 id、jp、kana、type、布林 maskable。zh 為語義，動詞可加 base。類型可用 noun、verb、adjective、adverb、particle、phrase、grammar、expression、punctuation、other。標點獨立且不可遮蔽。串接 jp 與 kana 必須逐字還原相應欄位。
- maskGroups 可為空陣列。每組有唯一 id、type、label、chunkIds。只引用同句中連續、正序、不重複、可遮蔽的語塊。不同候選組可共享語塊，同時抽中時不得重疊。建議保留三個以上可練習的語塊。
- 可混用舊格式 type、text、kana、meaning、note、tags。程式從正規化原文的 SHA-256 前 20 個十六進位字元建立 legacy_ ID，在記憶體轉換。未提供詞組邊界的舊題不猜分詞。以 ID 或正規化日文重複者略過，已確認個人題優先。

## progress.json

保留 v1 的 cards（按原文索引，含 attempts、keys、errors、clears、mastery）、weak_tags、pb、history。v2 在首次保存時新增 sentences 和 events，舊紀錄無法判定是否獨立回憶，不會推算成歷史成功。

- sentences 按 sentenceId 索引。currentLevel 是下次智能難度。totalAttempts、independentCorrect、assistedCorrect、incorrectAttempts、consecutiveCorrect、failures、hintCount 分別記總作答、獨立成功、提示完成、錯誤、同級連勝、連續失敗與提示次數。chunkProgress 按語塊 id 記 attempts、correct、hints。lastReviewedAt 和 nextReviewAt 為本機 ISO 日期時間，reviewInterval 以分鐘計。
- events 每次一般練習提交追加一項。result 取 copy、independent、assisted、revealed、incorrect。完成後評價更新最近一項及該句的排程。errors 記即時錯鍵或提交不一致，highestHint 記最高級別，voice 與 revealed 獨立記錄。seconds 是出題至完成的經過秒數，包含停頓。每日依本機日期統計，獨立率分母為今日 LV3–6 作答，提示完成率分母為今日全部作答。
- settings.json 首次更改時建立。level 0 代表智能，1–6 代表手動。scope 0 為全句、1 為局部。judge 0 自動、1 即時、2 完成後。goal 為每日目標，demo、kana、roman、colors、mute 為顯示及音效設定。
