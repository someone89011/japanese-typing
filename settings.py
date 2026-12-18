import library as db

DEFAULTS = {
    "demo": True,
    "goal": 30,
    "level": 1,
    "judge": 0,
    "scope": 0,
    "colors": False,
    "kana": True,
    "roman": True,
    "mute": False,
}


def load():
    config = db.read("settings.json", {})
    result = DEFAULTS.copy()
    for key, v in result.items():
        value = config.get(key)
        if type(value) is type(v):
            result[key] = value
    for key, maximum in {"level": 6, "judge": 2, "scope": 1, "goal": 500}.items():
        result[key] = min(maximum, max(int(key == "goal"), result[key]))
    return result
