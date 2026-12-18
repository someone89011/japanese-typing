"""Prefix automaton. Keep ambiguous paths alive until a key disambiguates them."""

import unicodedata

TABLE = {}
for row in """
あいうえお a i u e o
かきくけこ ka ki ku ke ko
さしすせそ sa shi/si su se so
たちつてと ta chi/ti tsu/tu te to
なにぬねの na ni nu ne no
はひふへほ ha hi fu/hu he ho
まみむめも ma mi mu me mo
やゆよ ya yu yo
らりるれろ ra ri ru re ro
わをゐゑ wa wo wi we
がぎぐげご ga gi gu ge go
ざじずぜぞ za ji/zi zu ze zo
だぢづでど da di du de do
ばびぶべぼ ba bi bu be bo
ぱぴぷぺぽ pa pi pu pe po
ぁぃぅぇぉ xa/la xi/li xu/lu xe/le xo/lo
ゃゅょゎ xya/lya xyu/lyu xyo/lyo xwa/lwa
ゔー vu -
""".strip().splitlines():
    letters, *codes = row.split()
    for letter, code in zip(letters, codes, strict=True):
        TABLE[letter] = code.split("/")

for letter, stems in zip(
    "きぎしじちぢにひびぴみり",
    [
        "ky",
        "gy",
        "sh/sy",
        "j/jy/zy",
        "ch/ty/cy",
        "dy",
        "ny",
        "hy",
        "by",
        "py",
        "my",
        "ry",
    ],
):
    for small, vowel in zip("ゃゅょぇ", "auoe"):
        TABLE[letter + small] = [s + vowel for s in stems.split("/")]
for pair in [
    "ふぁfa",
    "ふぃfi",
    "ふぇfe",
    "ふぉfo",
    "てぃthi",
    "でぃdhi",
    "とぅtwu",
    "どぅdwu",
    "うぃwi",
    "うぇwe",
    "うぉwho",
    "ゔぁva",
    "ゔぃvi",
    "ゔぇve",
    "ゔぉvo",
    "つぁtsa",
    "つぃtsi",
    "つぇtse",
    "つぉtso",
]:
    TABLE[pair[:2]] = [pair[2:]]


def clean(text):
    return "".join(
        chr(ord(c) - 96) if "ァ" <= c <= "ヶ" else c
        for c in unicodedata.normalize("NFKC", text).lower()
        if not c.isspace() and (c == "-" or unicodedata.category(c)[0] != "P")
    )


class Engine:
    def __init__(self, kana):
        self.target = clean(kana)
        if not self.target:
            raise ValueError("假名不可為空")
        self.edges = {}
        self.hints = {len(self.target): ""}
        for i in reversed(range(len(self.target))):
            c = self.target[i]
            choices = []
            if c == "ん":
                if (
                    i + 1 < len(self.target)
                    and self.target[i + 1] not in "あいうえおやゆよなにぬねのん"
                ):
                    choices.append(("n", i + 1))
                choices.append(("nn", i + 1))
            elif c == "っ":
                for code, end in self.edges.get(i + 1, []):
                    if code[0] not in "aiueon-" and self.target[i + 1] != "っ":
                        choices.append((code[0] + code, end))
                        if code.startswith("ch"):
                            choices.append(("t" + code, end))
                choices.extend((s, i + 1) for s in ("xtu", "ltu", "xtsu", "ltsu"))
            else:
                for size in (2, 1):
                    if i + size <= len(self.target):
                        choices.extend(
                            (s, i + size)
                            for s in TABLE.get(self.target[i : i + size], [])
                        )
            if not choices:
                raise ValueError(f"不支援的假名：{c}")
            self.edges[i] = choices
            code, end = choices[0]
            self.hints[i] = code + self.hints[end]
        self.states = self.edges[0]
        self.typed = ""
        self.done = False

    @property
    def remaining(self):
        if self.done:
            return ""
        suffix, end = self.states[0]
        return suffix + self.hints[end]

    def feed(self, key):
        key = clean(key)
        if not key or self.done:
            return None
        paths = []
        for code, end in self.states:
            if code[0] != key:
                continue
            if len(code) > 1:
                paths.append((code[1:], end))
            elif end == len(self.target):
                self.done = True
            else:
                paths.extend(self.edges[end])
        if not paths and not self.done:
            return False
        self.states = list(dict.fromkeys(paths))
        self.typed += key
        return True
