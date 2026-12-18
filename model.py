"""Validate interchange records and adapt v1 cards without rewriting their files."""

import hashlib
import json

from romaji import Engine, clean

TYPES = {
    "noun": "名詞",
    "verb": "動詞",
    "adjective": "形容詞",
    "adverb": "副詞",
    "particle": "助詞",
    "phrase": "詞組",
    "grammar": "文法",
    "expression": "慣用語",
    "punctuation": "標點",
    "other": "其他",
}
LEVELS = ["N5", "N4", "N3", "N2", "N1"]
CATEGORIES = {"word": "單字學習", "grammar": "文法句式"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strings(obj, fields):
    require(isinstance(obj, dict), "需要 JSON 物件")
    for name in fields.split():
        s = obj.get(name)
        require(
            isinstance(s, str) and s.strip() and len(s) <= 500, f"{name} 須為 1–500 字"
        )
        require(not any(0xD800 <= ord(c) <= 0xDFFF for c in s), f"{name} 編碼錯誤")


def sequence(obj, key):
    items = obj.get(key)
    require(isinstance(items, list), f"{key} 須為陣列")
    return items


def validate(card):
    strings(card, "kana")

    try:
        json.dumps(card, ensure_ascii=False, allow_nan=False).encode()
    except (ValueError, RecursionError) as exc:
        raise ValueError("無效 JSON 文字或數值") from exc
    require(len(card["kana"]) <= 240, "kana 過長")
    Engine(card["kana"])
    tags = sequence(card, "tags")
    require(
        tags and all(isinstance(t, str) and t.strip() for t in tags),
        "tags 須為非空字串陣列",
    )
    if "schemaVersion" not in card and "jp" not in card:
        strings(card, "type text meaning note")
        require(
            card["type"] in CATEGORIES and clean(card["text"]), "舊題 type 或 text 無效"
        )
        return
    require(card.get("schemaVersion") == 2, "schemaVersion 必須為 2")
    strings(card, "id level category topic jp")
    if card.get("category") == "grammar" or "grammar" in card:
        strings(card, "grammar")
    strings(card, "zh")
    require(
        card["level"] in LEVELS and card["category"] in CATEGORIES,
        "level 或 category 無效",
    )
    strings(card.get("explanation"), "meaning connection usage notes")
    for field in ("tone", "register", "similar"):
        if field in card["explanation"]:
            strings(card["explanation"], field)
    examples = sequence(card, "examples")
    require(examples, "需要實戰例句")
    for ex in examples:
        strings(ex, "jp kana zh")
        Engine(ex["kana"])
    parts = sequence(card, "chunks")
    ids = []
    for p in parts:
        strings(p, "id jp kana type")
        for field in ("base", "zh"):
            if field in p:
                strings(p, field)
        require(
            p["type"] in TYPES and isinstance(p.get("maskable"), bool),
            "chunk 類型或 maskable 無效",
        )
        require(p["id"] not in ids, "chunk ID 重複")
        ids.append(p["id"])
        if p["type"] == "punctuation":
            require(
                not p["maskable"] and not clean(p["jp"]) and not clean(p["kana"]),
                "標點不可遮蔽",
            )
        else:
            require(clean(p["jp"]) and clean(p["kana"]), "空白或標點須單獨標記")
            Engine(p["kana"])
            if p["maskable"]:
                require(
                    p["jp"] == clean_punctuation(p["jp"])
                    and p["kana"] == clean_punctuation(p["kana"]),
                    "請分開標點",
                )
    for key in ("jp", "kana"):
        require("".join(p[key] for p in parts) == card[key], f"chunks 與 {key} 不一致")
    seen = set()
    for g in sequence(card, "maskGroups"):
        strings(g, "id type label")
        require(
            g["type"] in TYPES and g["type"] != "punctuation" and g["id"] not in seen,
            "maskGroup 類型或 ID 無效",
        )
        seen.add(g["id"])
        refs = sequence(g, "chunkIds")
        require(refs and all(x in ids for x in refs), "maskGroup 參照無效")
        start = ids.index(refs[0])
        require(
            refs == ids[start : start + len(refs)]
            and all(p["maskable"] for p in parts[start : start + len(refs)]),
            "maskGroup 必須連續且可遮蔽",
        )


def clean_punctuation(text):
    return "".join(c for c in text if c.isspace() or clean(c))


def adapt(card):
    validate(card)
    if "jp" in card:
        return dict(
            card,
            text=card["jp"],
            type=card["category"],
            meaning=card["zh"],
            note=card["explanation"]["meaning"],
            grammar=card.get("grammar", card["topic"]),
        )
    key = hashlib.sha256(clean(card["text"]).encode()).hexdigest()[:20]
    part = {
        "id": "c1",
        "jp": card["text"],
        "kana": card["kana"],
        "zh": card["meaning"],
        "type": "other",
        "maskable": False,
    }
    return dict(
        card,
        id="legacy_" + key,
        jp=card["text"],
        zh=card["meaning"],
        category=card["type"],
        level="舊題",
        topic="自訂",
        grammar="學習筆記",
        chunks=[part],
        maskGroups=[],
        explanation={"meaning": card["note"]},
        examples=[],
    )
