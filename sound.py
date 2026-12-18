import math
import struct
import wave
from itertools import cycle

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QSoundEffect

from library import ROOT


class Sounds:
    def __init__(self):
        self.muted = False
        self.pools = {}
        folder = ROOT / "sounds"
        folder.mkdir(exist_ok=True)
        for name, notes in {
            "type": [920],
            "error": [220, 160],
            "combo": [660, 990],
            "clear": [523, 659, 784, 1046],
            "tick": [560],
        }.items():
            path = folder / (name + ".wav")
            length = 1440 if name == "type" else 3600
            if not path.exists():
                with wave.open(str(path), "wb") as wav:
                    wav.setparams((1, 2, 48000, 0, "NONE", ""))
                    wav.writeframes(
                        b"".join(
                            struct.pack(
                                "<h",
                                int(
                                    9000
                                    * math.sin(math.tau * f * i / 48000)
                                    * min(1, i / 80)
                                    * (1 - i / length) ** 3
                                ),
                            )
                            for f in notes
                            for i in range(length)
                        )
                    )
            pool = []
            for _ in range(6 if name == "type" else 2):
                effect = QSoundEffect()
                effect.setSource(QUrl.fromLocalFile(str(path)))
                pool.append(effect)
            self.pools[name] = cycle(pool)

    def play(self, name):
        if not self.muted:
            next(self.pools[name]).play()


class Voice:
    def __init__(self):
        self.speaker = None

    def stop(self):
        if self.speaker:
            self.speaker.stop()

    def play(self, text):
        from PySide6.QtCore import QLocale
        from PySide6.QtTextToSpeech import QTextToSpeech

        if self.speaker is None:
            for name in QTextToSpeech.availableEngines():
                if name == "mock":
                    continue
                engine = QTextToSpeech(name)
                locale = next(
                    (
                        l
                        for l in engine.availableLocales()
                        if l.language() == QLocale.Japanese
                    ),
                    None,
                )
                if locale:
                    engine.setLocale(locale)
                    if engine.availableVoices():
                        self.speaker = engine
                        break
        if self.speaker is None:
            return False
        self.stop()
        self.speaker.say(text)
        return True
